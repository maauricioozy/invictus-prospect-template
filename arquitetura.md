# Arquitetura

## Visão geral

Nove fases transformam "segmento e cidade" em um CRM com 50 empresas pesquisadas. As oito primeiras são programas em Python que passam arquivos um para o outro. A nona monta a página.

```
             INPUT: "certificado digital Belo Horizonte"
                            │
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 01                         │
 │  extrator.py → Google Places API                      │
 │  Roda N queries combinando segmento com sinônimos e   │
 │  cidades vizinhas. Captura: nome, endereço, telefone, │
 │  site, URL no Maps, rating, reviews, fotos, horário.  │
 │  SAÍDA: prospects/[DATA]_[QUERY].csv por query        │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 02                         │
 │  merge.py                                             │
 │  Lê os CSVs do dia. Dedup por E.164 e nome. Filtro    │
 │  regional (DDD + endereço). Blacklist de termos fora  │
 │  do nicho. Ranqueia por score + NRL.                  │
 │  SAÍDA: leads_bh_merged.csv (top 50)                  │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 03                         │
 │  fase_a_cnpj.py                                       │
 │  GET em cada site nas páginas /contato, /sobre,       │
 │  /politica-privacidade, rodapé da home. Regex         │
 │  captura CNPJ. Validação mínima (sem dígitos          │
 │  repetidos, sem sequência zero).                      │
 │  SAÍDA: cnpj_encontrados.json                         │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 04                         │
 │  fase_b_brasilapi.py                                  │
 │  Para cada CNPJ, consulta brasilapi.com.br. Extrai:   │
 │  razão social, data abertura, capital social, porte,  │
 │  CNAE, situação cadastral, QSA (quadro de sócios).    │
 │  SAÍDA: cnpj_enriquecidos.json                        │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 05                         │
 │  gerar_lotes_v2.py + cinco subagentes em paralelo     │
 │  Divide 50 leads em cinco lotes de dez.               │
 │  Cada subagente (general-purpose) lê o seu lote +     │
 │  dados das fases anteriores. Pesquisa:                │
 │  - Instagram (handle, bio, posts recentes)            │
 │  - Dono (se não veio do CNPJ: LinkedIn, Maps, site)   │
 │  - Contexto: tempo de mercado, nicho de cliente,      │
 │    bairro, equipe visível, tom de respostas no Maps   │
 │  - Separa rapport humano (conexão) de gancho de dor   │
 │    (observação comercial)                             │
 │  SAÍDA: lotes_v2/enriched_v2_[1-5].json               │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                   FASE 06 (opcional)                  │
 │  fase_d_wa_validar.py                                 │
 │  Chama a sua Evolution API (URL e chave no .env).     │
 │  Batch: verifica os 50 números E.164 de uma vez.      │
 │  API retorna {exists: true|false} por número.         │
 │  SAÍDA: wa_validado.json                              │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 07                         │
 │  fase_e_anuncia_real.py                               │
 │  Chromium headless via Playwright consulta a Meta     │
 │  Ad Library pública. Para cada lead, filtra por nome  │
 │  e conta quantos anúncios ativos estão rodando.       │
 │  Anti-detect: user-agent Chrome, webdriver undefined. │
 │  SAÍDA: anuncia_validado.json                         │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 08                         │
 │  consolidate_v2.py                                    │
 │  Merge FINAL: CSV + CNPJ + BrasilAPI + IA + WA +      │
 │  Meta. Normaliza campos. Calcula priority score       │
 │  ponderado (score GMN + qualidade pesquisa + bonus    │
 │  por WA ativo + bonus por dono + bonus por IG).       │
 │  Ordena por prioridade descendente.                   │
 │  SAÍDA: leads_final.json                              │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │               FASE OPCIONAL: OUTREACH                │
 │  generate_outreach.py                                 │
 │  Converte fatos do lead em evidências enumeradas.     │
 │  Gera três rascunhos estruturados, aplica guardrails   │
 │  determinísticos e salva outreach_drafts.json.         │
 │  Não abre canal, conduz conversa ou envia mensagem.    │
 └──────────────────────────┬──────────────────────────┘
                            ▼
 ┌──────────────────────────┴──────────────────────────┐
 │                       FASE 09                         │
 │  build_html_v2.py                                     │
 │  Lê template_crm.html + leads_final.json e, quando     │
 │  existir, outreach_drafts.json.                        │
 │  Coloca as empresas dentro da página.                 │
 │  SAÍDA: index.html (autocontido)                      │
 │                                                        │
 │  Publicar na Vercel, com login, é opcional.           │
 └───────────────────────────────────────────────────────┘
```

## Stack por fase

| Fase | Tecnologia | Custo | Rate limit |
|------|------------|-------|------------|
| 01, extrator | Python + requests + Google Places Text Search v1 | 1.000 consultas gratuitas por mês, depois US$ 35 por 1.000 | Cota do Google Cloud |
| 02, merge | Python puro (csv, json) | Zero | N/A |
| 03, CNPJ no site | Python + requests + regex | Zero | Oito threads em paralelo |
| 04, BrasilAPI | Python + requests + brasilapi.com.br | Zero | Três req/seg |
| 05, pesquisa com IA | Claude Code (cinco subagentes paralelos) | Plano Claude Code atual | N/A |
| 06, WhatsApp | Python + requests + Evolution API self-hosted | VPS (R$ 20 a R$ 30/mês) | N/A |
| 07, anúncios no Meta | Playwright + Chromium headless | Zero | Delay de três a cinco segundos |
| 08, consolidação | Python puro | Zero | N/A |
| Mensagens (opcional) | OpenAI ou xAI, pela Responses API, e Pydantic | Conforme modelo e volume | Conforme modelo |
| 09, montar a página | Python puro (substituição de template) | Zero | N/A |
| Publicar (opcional) | Vercel no plano gratuito | Zero | N/A |

## Dados consumidos e produzidos por fase

```
FASE 01 consome: query (string), chave da Google Places API
FASE 01 produz:  um CSV por busca, com até 80 linhas

FASE 02 consome: CSVs da Fase 01, do dia mais recente
FASE 02 produz:  um CSV consolidado com 50 linhas

FASE 03 consome: CSV da Fase 02 (campo `site`)
FASE 03 produz:  JSON com {id, nome, site, cnpj, pagina_origem}

FASE 04 consome: JSON da Fase 03 (campo `cnpj`)
FASE 04 produz:  JSON com dados completos da BrasilAPI

FASE 05 consome: JSONs das Fases 03 e 04 + CSV da Fase 02
FASE 05 produz:  cinco JSONs com rapport_humano, gancho_dor, Instagram
                 detalhado, anuncia_meta, etc

FASE 06 consome: CSV da Fase 02 (campo `whatsapp` E.164)
FASE 06 produz:  JSON com {id, numero, wa_ativo: bool, wa_name}

FASE 07 consome: CSV da Fase 02 (campo `nome`)
FASE 07 produz:  JSON com {id, anuncia_meta: sim|nao, meta_ads_count}

FASE 08 consome: TUDO acima
FASE 08 produz:  um JSON com 50 leads totalmente consolidados

OUTREACH consome: leads_final.json + outreach_campaign.json
OUTREACH produz:  outreach_drafts.json com texto, evidências, validações,
                  modelo, versão do prompt e hash do contexto

FASE 09 consome: JSON da Fase 08 + template HTML + outreach opcional
FASE 09 produz:  um index.html autocontido

Deploy  consome: index.html
Deploy  produz:  URL na Vercel, com login (opcional)
```

## Como o CRM é feito

O CRM inteiro é o `template_crm.html`: HTML, CSS, fontes e JavaScript puro, sem framework, sem biblioteca e sem etapa de build. O `build_html_v2.py` troca sete marcas por dados e grava o `index.html`.

| Marca | O que entra |
|---|---|
| `__LEADS_DATA__` | as empresas do `leads_final.json`, com os rascunhos de mensagem |
| `__AGENCIA__`, `__SEGMENTO__`, `__CIDADE__` | os valores do `.env` |
| `__DESCRICAO__` | o texto que aparece ao compartilhar o link |
| `__SUPABASE_URL__`, `__SUPABASE_ANON_KEY__` | endereço e chave pública da nuvem, ou vazio se ela estiver desligada |

Com 24 empresas, a página tem cerca de 450 KB, e dois terços disso são fixos: visual, fontes e código.

### As partes do arquivo

O JavaScript está em sete blocos, na ordem em que um usa o outro:

| Bloco | O que faz |
|---|---|
| 1. Base | HTML seguro contra texto malicioso, datas, busca sem acento, ícones e o desenho das lojas e da rua |
| 2. Estado | o que você anotou: ler, gravar, desfazer, juntar abas e reconhecer empresas |
| 3. Telas | Hoje, Quadro, Lista e Funil |
| 4. Ficha | a ficha da empresa e as cinco guias |
| 5. Nuvem | a sincronização com o Supabase, quando está ligada |
| 6. Avisos, menus e janelas | avisos, busca rápida, filtros, cópia de segurança |
| 7. Ações | cliques, teclado, arrastar e o endereço de cada tela (`#quadro`, `#lista/12/dor`) |

Toda mudança segue o mesmo caminho: a ação chama `mexer()`, que relê o que está gravado, muda uma empresa e grava. Depois, `desenhar()` monta a tela e troca só o que ficou diferente, para não perder o foco nem o texto em digitação.

A página tem uma política de segurança de conteúdo (CSP) que só libera conexão com o endereço do Supabase configurado. Sem ele, o navegador bloqueia qualquer pedido à internet.

## Onde as conversas ficam

No `localStorage` do navegador, na chave `invictus_crm:<nome da agência>`. O exemplo usa a chave `invictus_crm_demonstracao`, para não se misturar com as suas.

```json
{
  "contados": ["0my0544g0-ojxx0o", "0my0544g1-o5421q"],
  "theme": "dark",
  "leads": {
    "2": {
      "id": "2",
      "nome": "Clínica Veterinária Bichoalto",
      "quem": {
        "maps": "1234567890",
        "fone": "00900000002",
        "nome": "clinica veterinaria bichoalto",
        "cidade": "vila inventada",
        "rua": "rua das amostras 20 jardim aurora vila inventada"
      },
      "status": "respondeu",
      "notes": [{ "t": 1798029060000, "type": "note", "text": "Pediu para ligar depois das 14h" }],
      "activity": [
        { "t": 1798028760000, "type": "status", "msg": "Movido de Abordado para Respondeu", "de": "abordado", "para": "respondeu" }
      ],
      "followup_num": 0,
      "proximo_passo_em": "2026-12-26",
      "proximo_passo_tipo": "Ligação",
      "proximo_passo_nota": "",
      "motivo_perda": "",
      "outreach_state": {},
      "empresa": { "nome": "Clínica Veterinária Bichoalto", "cidade": "Vila Inventada" }
    }
  },
  "guardados": []
}
```

- **`leads`** guarda só quem tem andamento. O resto vem do `leads_final.json`.
- **`quem`** é a identidade da empresa. O número dela na lista muda a cada busca, então a página procura cada registro pelo endereço no Google Maps, depois pelo CNPJ, pelo telefone e por nome com cidade e rua. 
- **`empresa`** é uma cópia dos dados públicos. Com ela, quem não veio na busca nova continua no CRM. O exemplo acima mostra só dois campos.
- **`guardados`** leva os registros que ainda não têm empresa correspondente.
- **`contados`** diz quais mudanças já entraram neste retrato. A próxima seção explica por quê.

A versão 1 usava a chave `invictus_crm`, só com o número da empresa. A versão 2 nunca altera essa chave: ela mostra todas as conversas, cada uma ao lado da empresa que hoje tem aquele número, e só traz as que a pessoa deixar marcadas.

### Por que cada mudança é gravada duas vezes

Duas abas abertas não se enxergam na hora. Uma pode gravar o retrato inteiro sem saber da nota que a outra acabou de salvar, e a última que grava passa por cima.

Por isso, toda mudança vai primeiro para uma chave só dela, `invictus_lance:<chave do CRM>:<ordem>-<hora>-<sorteio>`, com a empresa, como estava e como ficou. A ordem segue a hora do computador, mas não volta com ela: se alguém atrasar o relógio, o que é novo continua depois do que é velho. Só depois a mudança entra no retrato. Ao abrir, e antes de cada mudança, a página procura os lances que não estão em `contados` e aplica os que faltam, do mais antigo para o mais novo. A nota aparece mesmo que a aba que a escreveu já tenha sido fechada.

Ficam guardados os 100 lances mais recentes e todos os da última hora, e nenhum sai antes de entrar no retrato. Essa hora é contada por um relógio da própria página, porque o do computador pode ser acertado no meio do caminho. Lance que não abre fica guardado e não conta como aplicado.

Se faltar espaço para um lance, a mudança entra no retrato sem os dados repetidos das empresas, e o lance espera na memória da aba e é tentado de novo a cada mudança e ao sair da página. Enquanto isso, o aviso não diz que salvou, e uma faixa pede para salvar uma cópia de segurança.

## Como a nuvem funciona

O navegador é sempre o primeiro lugar onde tudo é gravado. Com o Supabase ligado, cada registro guarda também a versão da linha que leu (`updated_at`) e como ele estava antes da mudança.

1. Ao enviar, a página pede para gravar só se a linha ainda estiver na versão lida.
2. Se outro aparelho mexeu nela, a página lê de novo, junta os três retratos (antes, aqui e lá) e tenta outra vez. Notas e atividades dos dois lados se somam.
3. Se só um lado mudou a etapa, vale a mudança. Se os dois mudaram, fica a mais avançada, e uma faixa pede para a pessoa conferir. A hora não decide a etapa, porque o relógio de um dos aparelhos pode estar errado. Se os dois editaram a mesma mensagem, vale a mais nova, e a outra continua à vista na ficha.
4. Uma mudança só conta como salva quando a nuvem responde com o número da linha gravada. Resposta incompleta ou linha fora do formato para a sincronização, e nada muda no navegador.
5. Sem conexão, o que mudou espera e sobe depois. O topo mostra quantas mudanças faltam.
6. Com a página aberta, ela procura novidades a cada minuto.

**Zerar o andamento** confere a nuvem antes, guarda uma cópia no próprio navegador, em `invictus_zerado:<chave do CRM>:<hora>-<sorteio>`, e lê essa cópia de volta. Sem espaço para ela, nada é apagado. Apagar essa cópia pelo menu limpa também os lances: o texto que já não está no CRM sai de dentro deles, para a conversa não continuar guardada em outro lugar. O resto de cada lance fica, porque outra aba pode ainda não ter visto o que ele conta.

## O caminho de uma conversa

1. A tela **Hoje** monta a fila: primeiro os retornos vencidos e os de hoje, começando por quem está mais perto de fechar. Depois, as empresas novas, pela prioridade.
2. A pessoa abre o WhatsApp. O CRM registra que abriu e pergunta se a mensagem foi. Só a resposta muda a etapa.
3. Ao marcar **Abordado**, o primeiro follow-up entra na agenda do dia seguinte. São até três, e depois do terceiro a empresa vai para **Sem resposta**.
4. **Ganhou** e **Perdeu** saem da fila. Quem perdeu leva o motivo, que alimenta o Funil.
5. Toda mudança dá para desfazer, e cada uma entra na atividade da empresa.

## Metas de qualidade por fase

| Fase | Métrica | Meta |
|------|---------|------|
| 01 | Empresas brutas | 80 a 120 |
| 02 | Empresas depois do filtro | 50 ou mais |
| 03 | CNPJ encontrado | 40 a 60 por cento |
| 04 | Respostas da BrasilAPI | 80 a 95 por cento |
| 05 | Empresas com três ou mais pontos de rapport | 90 por cento ou mais |
| 05 | Empresas com dono identificado | 50 por cento ou mais |
| 06 | WhatsApp confirmado | 70 por cento ou mais |
| 07 | Consultas concluídas no Meta | 90 por cento ou mais |
| 08 | Tamanho do `leads_final.json` | 100 a 300 KB |
| 09 | Tamanho do `index.html` | 450 a 700 KB |

## Ideias para depois

Estão no [CONTRIBUTING.md](CONTRIBUTING.md#ideias-abertas).
