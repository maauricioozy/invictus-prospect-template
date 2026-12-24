# Como rodar — Guia passo a passo

Guia para replicar o Invictus Prospect Template no seu recorte (segmento e cidade).

## Quickstart (3 comandos)

```bash
git clone https://github.com/maauricioozy/invictus-prospect-template
cd invictus-prospect-template
./setup.sh   # Windows: powershell -ExecutionPolicy Bypass -File .\setup.ps1
```

O `setup.sh` cria a venv, instala dependências, baixa Chromium do
Playwright e prepara o `.env`. Depois disso, edite o `.env` (no mínimo
`GOOGLE_PLACES_API_KEY`, `AGENCIA`, `SEGMENTO` e `CIDADE`) e rode:

```bash
claude < PROMPT.md
```

O Claude Code orquestra o pipeline inteiro. Se quiser entender ou
debugar fase por fase, siga o guia detalhado abaixo.

## Pré-requisitos

1. **Python 3.10 ou superior** instalado. Verifique com `python --version`.
2. **Chave Google Places API**. Obtenha em https://console.cloud.google.com/apis/credentials. Ative "Places API (New)" e o faturamento da conta. O Google inclui 1.000 consultas gratuitas por mês. O Passo 3 mostra os preços e como limitar o gasto.
3. **Conta Vercel** (ou qualquer host estático equivalente).
4. **Claude Code** instalado e autenticado.
5. **Opcional**: Evolution API self-hosted para validar WhatsApp real. Guia oficial: https://doc.evolution-api.com/. Sem ela, pule a Fase 06.

## Estrutura de pastas sugerida

```
meu-crm-leads/
  .env                          # GOOGLE_PLACES_API_KEY=...
  extrator.py                   # Busca as empresas no Google Maps
  merge.py                      # Parte do template
  pasta_trabalho.py             # Define onde ficam os dados da rodada
  fase_a_cnpj.py
  fase_b_brasilapi.py
  gerar_lotes_v2.py
  fase_d_wa_validar.py
  fase_e_anuncia_real.py
  consolidate_v2.py
  template_crm.html
  build_html_v2.py
  prospects/                    # Saída do extrator
  lotes_v2/                     # Saída do gerar_lotes
```

## Passo 1 — Preparar os arquivos

Descompacte o ZIP do template na pasta escolhida. Não é preciso editar caminhos: os scripts leem e gravam os dados na própria pasta do projeto.

Para guardar os dados em outro lugar, ou separar uma rodada da outra, defina `PASTA_TRABALHO` no `.env` do Passo 2:

```env
PASTA_TRABALHO=rodadas/academias-recife
```

Um caminho relativo parte da pasta do projeto, e a pasta é criada se não existir. Ficam nela `prospects/`, `lotes_v2/`, os CSVs, os JSONs e o `index.html`. O `.env`, o `outreach_campaign.json` e o `template_crm.html` continuam na pasta do projeto.

## Passo 2 — Configurar o arquivo .env

```env
GOOGLE_PLACES_API_KEY=AIzaSy...SUA_CHAVE
AGENCIA="Sua Marca"
SEGMENTO="academias"
CIDADE="Recife"
```

A agência, o segmento e a cidade aparecem no topo do CRM. O que ficar vazio não aparece.

## Passo 3 — Rodar o extrator (Fase 01)

Rode entre oito e doze buscas combinando o segmento com sinônimos e cidades vizinhas:

```bash
python extrator.py "[SEGMENTO] [CIDADE]"
python extrator.py "[SINÔNIMO_SEGMENTO] [CIDADE]"
python extrator.py "[SEGMENTO] [CIDADE_VIZINHA]"
```

Cada busca grava um CSV em `prospects/DATA_SEGMENTO_CIDADE.csv`, na pasta do projeto ou na `PASTA_TRABALHO`.

O extrator também procura por até três sinônimos do segmento, quando os conhece. Por isso, cada busca faz de uma a quatro consultas ao Google, e cada consulta traz no máximo 20 empresas. Para fazer só a sua busca, acrescente `--sem-variacoes`.

### Quanto custa

O Google cobra por consulta respondida, e não por empresa encontrada. Preços da [tabela oficial](https://developers.google.com/maps/billing-and-pricing/pricing) em 23/12/2026:

| Modo | Gratuitas por mês | Depois |
|------|-------------------|--------|
| Padrão | 1.000 consultas | US$ 35 por 1.000 |
| Com `--avaliacoes` | 1.000 consultas | US$ 40 por 1.000 |

Doze buscas gastam no máximo 48 consultas. A cota gratuita é da conta de faturamento, soma todos os projetos dela e recomeça no dia 1º de cada mês. Depois dela, o Google passa a cobrar.

Para ficar dentro da cota gratuita, abra a [página de cotas](https://console.cloud.google.com/project/_/google/maps-apis/quotas) do Google Cloud e limite a 32 por dia as consultas de Text Search da Places API (New). Assim o mês não passa de 1.000, e cabem pelo menos oito buscas por dia. O alerta de orçamento do Google Cloud só avisa: ele não impede a cobrança.

Com `--avaliacoes`, o score considera também a descrição da empresa e a data e o tamanho das avaliações. O Google devolve no máximo cinco por empresa, por relevância, então a data pode não ser a da última. Use o mesmo modo em todas as buscas da rodada, porque os scores dos dois modos não são comparáveis.

### Antes de usar, leia os termos do Google

Os [termos da Google Maps Platform](https://cloud.google.com/maps-platform/terms), na seção 3.2.3, proíbem copiar e guardar nomes, endereços e avaliações de empresas. O extrator grava esses dados no seu computador. Leia os termos e decida se o seu uso cabe neles.

## Passo 4 — Merge e dedup (Fase 02)

Edite `merge.py`:

- `NICHE_TERMS` para os termos que aparecem no nome das empresas do segmento.
- `BLACKLIST_TERMS` para termos a evitar.
- `UF` e `DDDS` para a sigla e os DDDs do estado alvo (ex: `PE`, com `81` e `87`).

O script junta os CSVs do dia mais recente. Se a extração levou mais de um dia, preencha também `DATE` com o começo da data: `2026-12` junta o mês todo.

Rode:

```bash
python merge.py
```

Saída: CSV consolidado com o top 50.

## Passo 5 — Scrape de CNPJ (Fase 03)

```bash
python fase_a_cnpj.py
```

Taxa de acerto típica: 40 a 60 por cento. Sites institucionais costumam ter CNPJ no rodapé. Sites em Linktree ou WordPress gratuito normalmente não.

## Passo 6 — BrasilAPI (Fase 04)

```bash
python fase_b_brasilapi.py
```

Rate limit: três threads em paralelo. Para 30 CNPJs, leva cerca de dez segundos. Salva `cnpj_enriquecidos.json`.

## Passo 7 — Gerar lotes e disparar cinco subagentes de IA (Fase 05)

```bash
python gerar_lotes_v2.py
```

Cria cinco arquivos `lotes_v2/lote_v2_[1-5].json`.

No Claude Code, dispare cinco subagentes `general-purpose` em paralelo. O prompt de cada subagente está documentado no PROMPT.md (seção Fase 05). Cada um lê o seu lote e salva `enriched_v2_X.json`.

Tempo típico com cinco em paralelo: três a cinco minutos.

## Passo 8 — Validar WhatsApp (Fase 06, opcional)

Se você tem Evolution API:

```bash
python fase_d_wa_validar.py
```

O script usa `EVOLUTION_API_URL`, `EVOLUTION_API_KEY` e `EVOLUTION_INSTANCE` do `.env`. Valida todos os 50 números de uma vez. Saída: `wa_validado.json`.

Se o seu servidor não expõe a porta da Evolution API na internet, abra um túnel SSH em outro terminal e use `EVOLUTION_API_URL=http://localhost:8080`:

```bash
ssh -L 8080:localhost:8080 usuario@seu-servidor
```

Sem Evolution API, pule este passo. O CRM mostra "não verificado" no campo de WhatsApp ativo.

## Passo 9 — Validar anúncios no Meta via Playwright (Fase 07)

Instale o Playwright e o Chromium uma vez:

```bash
pip install playwright
python -m playwright install chromium
```

Rode a validação:

```bash
python fase_e_anuncia_real.py
```

Consulta a Meta Ad Library pública para cada lead. Tempo típico para 50 leads: entre seis e oito minutos. Saída: `anuncia_validado.json`.

## Passo 10 — Consolidar (Fase 08)

```bash
python consolidate_v2.py
```

Merge final em `leads_final.json`. Imprime as estatísticas finais no stdout.

Modos disponíveis:

```bash
python consolidate_v2.py                  # default: merge dos JSONs locais
python consolidate_v2.py --source=supabase   # pull do estado da nuvem
python consolidate_v2.py --source=hybrid     # local + complementa status do cloud
```

## Passo 10b — Sync incremental no Supabase (Fase 08a, opcional)

Apenas se você configurou Supabase no `.env`:

```bash
python fase_sync_supabase.py
```

Este passo é o que torna o pipeline incremental real. Ele:

- Busca leads existentes da sua agência no Supabase
- Identifica quais leads do `leads_final.json` são novos versus já
  conhecidos (match por CNPJ, depois WhatsApp, depois nome normalizado)
- Insere os novos com `first_seen_at = agora`
- Atualiza apenas campos voláteis dos existentes (sinais Maps, contagem
  Meta Ads). **Nunca toca em status, notas, atividade ou rapport.**
- Registra a rodada na tabela `execucoes`
- Atualiza o `leads_final.json` local com a flag `novo_nesta_rodada`

Use `--dry-run` para simular sem escrever no Supabase. Use `--input
outro.json` para sincronizar um JSON alternativo.

Para ver no CRM apenas os leads adicionados nesta rodada, use o filtro
"Novos nesta rodada". Para ignorar quem já saiu do status "novo", use
"Apenas não contactados".

## Passo 11 — Build do HTML (Fase 09)

```bash
python build_html_v2.py
```

Gera `index.html`. Pode abrir direto no navegador, sem servidor.

## Passo 12 — Deploy na Vercel

Este passo é opcional. Para usar o CRM sozinho, basta abrir o `index.html` do Passo 11 no navegador.

**O `index.html` leva todos os leads dentro dele.** Com o Supabase ligado, leva também a chave que lê e altera a tabela de leads. No Vercel, qualquer pessoa que tenha o endereço vê tudo, a não ser que você exija login. Por isso, crie o projeto vazio e ligue a proteção antes de publicar:

```bash
mkdir crm-academias-recife
cp index.html crm-academias-recife/
cd crm-academias-recife
vercel link --yes
vercel project protection enable --vercel-authentication --deployment-type all
```

Se o último comando der erro, não publique ainda. Atualize o programa do Vercel com `npm i -g vercel@latest` ou ligue a proteção no painel: abra o projeto, entre em Deployment Protection, ligue Vercel Authentication, escolha All Deployments e salve. O plano gratuito já inclui essa proteção.

Com a proteção ligada, publique:

```bash
vercel --prod --yes
```

Abra o endereço em uma janela anônima. Ele deve pedir o login do Vercel, sem mostrar o CRM.

Use sempre uma pasta à parte, só com o `index.html`. O Vercel envia os arquivos da pasta em que o comando roda, e a do projeto guarda também o `.env` com as suas chaves. Se você definiu `PASTA_TRABALHO`, copie o `index.html` que está nela. O projeto no Vercel recebe o nome da pasta. Nas próximas vezes, copie o `index.html` novo para a mesma pasta e repita só o comando de publicar.

## Adaptando para outro segmento ou cidade

O que ajustar em cada arquivo:

**`.env`**: `SEGMENTO` e `CIDADE`, que aparecem no topo do CRM.

**`merge.py`**:
- `NICHE_TERMS` — termos que aparecem no nome de empresas do novo segmento (ex: `['odontolog', 'dentista', 'ortodontia']`).
- `BLACKLIST_TERMS` — termos a evitar.
- `UF` e `DDDS`: sigla e DDDs do novo estado.

**`gerar_lotes_v2.py`**: nada a mudar, é genérico.

**PROMPT do subagente (Fase 05)**: ajuste a descrição de contexto do nicho (ex: "certificadoras competem com Certisign e Valid" vira "dentistas competem com OdontoCompany e Orthodontic Center").

**`template_crm.html`**: pode ajustar `title`, `meta description` e, opcionalmente, a paleta no `tailwind.config` se quiser outra identidade visual.

## Dicas

- Comece com três a cinco queries no extrator. Se vier menos de 100 empresas brutas, adicione mais três a cinco.
- Cidades pequenas (menos de 500 mil habitantes) podem ter menos de 30 leads de um nicho. Combine cidade com região metropolitana.
- O extrator Google Places não acha leads que não estão no Maps. Para nichos não-locais (e-commerce, SaaS), use outras fontes.
- Se a BrasilAPI começar a retornar HTTP 400 para vários CNPJs, o regex do scraping provavelmente está pegando números errados. Revise a Fase 03.

## Problemas comuns

- **extrator.py traz poucas empresas**: cada consulta traz no máximo 20. Rode mais buscas, com sinônimos, bairros e cidades vizinhas. Se o problema for a chave, o faturamento ou a cota, ele mostra a mensagem do Google.
- **merge.py diz que nenhuma empresa passou no filtro**: os termos ou o estado ainda são os do exemplo. Ajuste `NICHE_TERMS`, `BLACKLIST_TERMS`, `UF` e `DDDS`, como no Passo 4.
- **CNPJs não encontrados na maioria dos sites**: os sites são Linktree ou redes sociais. Taxa de 30 a 40 por cento sem CNPJ é normal.
- **BrasilAPI HTTP 429**: está rodando rápido demais. Aumente o delay de `0.3` para `0.5` em `fase_b_brasilapi.py`.
- **Subagente retorna JSON malformado**: o prompt da Fase 05 precisa ser seguido à risca. Se falhar, cole o prompt novamente reforçando o formato JSON exato.
- **Playwright Meta Ad Library trava**: verifique se o Chromium foi instalado (`python -m playwright install chromium`). Se persistir, aumente o delay entre requests.

## Tempo total estimado (50 leads, uma cidade)

- Fase 01 (extração): cinco a dez minutos para várias queries.
- Fase 02 (merge): dez segundos.
- Fase 03 (CNPJ): dois a três minutos.
- Fase 04 (BrasilAPI): dez segundos.
- Fase 05 (cinco subagentes): três a cinco minutos.
- Fase 06 (WhatsApp): 30 segundos (opcional).
- Fase 07 (Meta Ads): seis a oito minutos.
- Fase 08 (consolidar): um segundo.
- Fase 09 (build HTML): um segundo.
- Deploy Vercel: 15 segundos.

**Total: entre 18 e 28 minutos por execução completa.**
