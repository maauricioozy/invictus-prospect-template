# O pedido que o Claude Code segue

Este arquivo é a receita das nove fases. Você não precisa copiar nada daqui:

1. Preencha `GOOGLE_PLACES_API_KEY`, `AGENCIA`, `SEGMENTO` e `CIDADE` no arquivo `.env`.
2. Abra o Claude Code na pasta do projeto, com o comando `claude`.
3. Escreva: **Leia o PROMPT.md e siga as fases.**

Quer algo diferente do padrão? Diga na mesma frase. Por exemplo: "deixe de fora as empresas da Vila Inventada", "pare depois de juntar as listas para eu ver" ou "no fim, publique na Vercel com login".

Daqui para baixo, o texto é para o Claude Code.

---

## Contexto

Você é um engenheiro de dados sênior. Execute um pipeline de prospecção B2B em nove fases, em Python, com cinco subagentes `general-purpose` em paralelo na parte de pesquisa.

- Agência, segmento e cidade: `AGENCIA`, `SEGMENTO` e `CIDADE` do `.env`. Se algum estiver vazio ou com o valor do exemplo, pergunte.
- Região a evitar: nenhuma, a não ser que o usuário diga.
- Meta: 50 empresas pesquisadas e organizadas no CRM, um `index.html` que abre direto no navegador.

Regras para todas as fases:

- Execute na ordem. Entre uma e outra, apresente um resumo curto do que saiu. Se algo falhar, investigue antes de prosseguir.
- Use o Python do projeto em todos os comandos. Onde este arquivo diz `python`, rode `.venv\Scripts\python` no Windows ou `.venv/bin/python` no Mac e no Linux. Se a pasta `.venv` não existir, peça para o usuário rodar o instalador do README.
- O `.env` guarda chaves. Leia só as linhas de que precisar e nunca mostre o valor de uma chave.
- Os dados da rodada (`prospects/`, `lotes_v2/`, CSVs, JSONs e `index.html`) ficam na pasta do projeto. Se o `.env` definir `PASTA_TRABALHO`, leia e grave todos eles nessa pasta.
- Fale com o usuário em linguagem simples. Ele pode nunca ter aberto um terminal.

Antes da Fase 01, veja se já existe um `index.html` de uma rodada anterior com o texto `cdn.tailwindcss.com`. Ele foi feito pela versão 1, que guardava as conversas pelo número da empresa na lista, e esse número muda a cada busca. Nesse caso, rode primeiro só a Fase 09, com a lista que já existe, e peça para o usuário abrir o `index.html` no navegador de sempre e responder à janela sobre as conversas antigas. Só depois comece a busca nova.

### Fase 01: extração no Google Places

Use o `extrator.py`, que consulta o Google Places Text Search (New).

Rode entre oito e doze buscas para ampliar a base. Combine o segmento com sinônimos e cidades vizinhas, por exemplo:

```bash
python extrator.py "[SEGMENTO] [CIDADE]"
python extrator.py "[SINÔNIMO_1] [CIDADE]"
python extrator.py "[SINÔNIMO_2] [CIDADE]"
python extrator.py "[SEGMENTO] [CIDADE_VIZINHA_1]"
python extrator.py "[SEGMENTO] [CIDADE_VIZINHA_2]"
```

Objetivo: entre 80 e 120 empresas brutas. Os CSVs ficam em `prospects/`.

O Google cobra por consulta, e cada busca faz de uma a quatro. As primeiras 1.000 do mês são gratuitas. Só use `--avaliacoes`, que é mais caro, se o usuário pedir. Se o extrator mostrar um erro do Google, pare e explique o erro ao usuário.

### Fase 02: juntar, tirar repetidas e filtrar

Ajuste em `merge.py`:

- `NICHE_TERMS` com termos que aparecem no nome de empresas do segmento.
- `BLACKLIST_TERMS` com termos a evitar.
- `UF` e `DDDS` com a sigla e os DDDs do estado alvo.
- `DATE` só se a extração levou mais de um dia. Aceita o começo da data: `2026-12` junta o mês todo.

Rode `merge.py`. Ele lê os CSVs do dia mais recente, tira as repetidas por telefone e por nome, mantém só as do estado alvo, descarta as que têm termo da lista de exclusão e ordena pelo score do extrator, que é maior quando o perfil da empresa no Google é mais fraco.

Saída: as 50 melhores, em `leads_bh_merged.csv`.

### Fase 03: CNPJ no site

Rode `fase_a_cnpj.py`. Para cada empresa com site, ele procura o CNPJ na página inicial e em endereços como `/contato`, `/sobre`, `/politica-privacidade` e `/termos`.

Saída: `cnpj_encontrados.json`. Costuma achar em 40 a 60 por cento.

### Fase 04: dados da Receita pela BrasilAPI

Rode `fase_b_brasilapi.py`. Para cada CNPJ, ele consulta `https://brasilapi.com.br/api/cnpj/v1/{CNPJ}` e guarda razão social, nome fantasia, data de abertura, capital social, porte, CNAE principal, situação cadastral e sócios.

Saída: `cnpj_enriquecidos.json`.

### Fase 05: pesquisa com IA

Rode `gerar_lotes_v2.py`. Ele divide as 50 empresas em cinco lotes de dez, em `lotes_v2/lote_v2_[1-5].json`.

Dispare cinco subagentes `general-purpose` em paralelo, um para cada lote. Cada um pesquisa:

1. **Instagram**: endereço do perfil, bio, três a cinco posts recentes com data, tema e tipo (humano, comercial ou institucional), e frequência.
2. **Dono**: se `socios_cnpj` veio preenchido, use o primeiro. Senão, procure na bio do Instagram, nas respostas às avaliações do Google Maps, na página "sobre" do site e no LinkedIn.
3. **Contexto**: tempo de mercado, quem são os clientes, bairro, equipe visível e tom das respostas no Google Maps.
4. **Presença**: o que a empresa entrega, em uma frase, e o que falta no site dela.
5. **Rapport e gancho de dor, sem misturar os dois**: em `rapport_humano`, três a quatro fatos que aproximam. Em `gancho_dor`, duas a três observações sobre o negócio.

Só vale o que o subagente viu em uma página. O que ele não achar fica vazio, nunca inventado. Nesta fase, ninguém escreve mensagem para a empresa.

Cada subagente grava uma lista em `lotes_v2/enriched_v2_[1-5].json`, com o mesmo `id` que veio no lote:

```json
[
  {
    "id": 1,
    "dono_identificado": "Elisa Prado",
    "dono_fonte": "bio do Instagram",
    "tempo_mercado": "12 anos",
    "nicho_cliente_principal": "famílias do bairro",
    "bairro_atuacao": "Centro",
    "equipe_visivel": "quatro pessoas nas fotos",
    "tom_respostas_maps": "responde com o nome do cliente",
    "proposta_valor": "Pão de fermentação natural, assado duas vezes por dia",
    "site_gap": "o site não mostra o telefone",
    "instagram": {
      "handle": "@perfil_da_empresa",
      "url": "https://www.instagram.com/perfil_da_empresa/",
      "bio": "Encomendas até as 17h",
      "frequencia": "três posts por semana",
      "posts_recentes": [
        { "data": "2026-12-18", "tema": "aniversário da equipe", "tipo": "humano" }
      ]
    },
    "rapport_humano": ["Responde as avaliações pelo nome do cliente", "Faz aniversário em maio", "Apoia a escola do bairro"],
    "gancho_dor": ["O cardápio em PDF não abre bem no celular", "Três avaliações recentes estão sem resposta"],
    "score_qualidade_pesquisa": 8
  }
]
```

Se não achar o dono, grave `"nao_identificado"`. Nos outros campos, texto vazio ou lista vazia. `score_qualidade_pesquisa` vai de 0 a 10: quanto do que está aí foi confirmado em uma página. Os anúncios não entram aqui, porque a Fase 07 conta de verdade.

Quando os cinco terminarem, confira se os arquivos abrem como JSON e se nenhum `id` ficou de fora. Se um lote falhar, peça só esse de novo.

### Fase 06: WhatsApp (opcional)

Se o `.env` tiver `EVOLUTION_API_URL`, `EVOLUTION_API_KEY` e `EVOLUTION_INSTANCE`, rode `fase_d_wa_validar.py`. Ele pergunta à Evolution API quais números têm WhatsApp e o nome do perfil.

Saída: `wa_validado.json`. Sem a Evolution API, pule esta fase. O CRM mostra "Ainda não verificado" ao lado do número.

### Fase 07: anúncios no Meta

Rode `fase_e_anuncia_real.py`. Ele abre a Biblioteca de Anúncios pública do Meta em um navegador sem janela e conta os anúncios no ar de cada empresa.

Saída: `anuncia_validado.json`. Se o Meta bloquear, repita uma vez com pausas maiores. Se persistir, siga em frente: o CRM só mostra o que foi contado.

### Fase 08: consolidação

Rode `consolidate_v2.py`. Ele junta as fases anteriores em `leads_final.json`, calcula a prioridade de cada empresa (score do Google Maps, qualidade da pesquisa, WhatsApp ativo, dono e Instagram encontrados) e ordena da maior para a menor.

### Fase 08a: nuvem (opcional)

Se o `.env` tiver `SUPABASE_URL`, `SUPABASE_ANON_KEY` e `AGENCIA`, rode `fase_sync_supabase.py`. Ele:

- Reconhece as empresas que já estão na conta, por CNPJ, depois telefone, depois nome.
- Insere só as que faltam.
- Nas que já existem, atualiza os sinais do Google Maps e a contagem de anúncios. Nunca mexe em etapa, notas, atividade nem rapport.
- Registra a rodada, que o CRM mostra em **Buscas já feitas**, no menu ⋯.
- Marca as empresas novas no `leads_final.json`. O CRM usa isso no selo **Nova** e no filtro **Da última busca**.

Se o usuário ainda não criou as tabelas, rode antes `setup_supabase.py`, que aplica o `supabase/schema.sql`. Sem o Supabase, pule esta fase: as conversas ficam no navegador.

### Fase 09: montar o CRM

Rode `build_html_v2.py`. Ele coloca as empresas dentro do `template_crm.html` e gera o `index.html`. Não edite o `index.html`: ele é refeito a cada vez.

Conte ao usuário onde está o arquivo e diga para abrir com dois cliques. Lembre que as conversas ficam no navegador em que ele trabalhar, e que o menu ⋯ tem **Salvar cópia de segurança**.

Publicar na Vercel é opcional. O `index.html` leva todas as empresas dentro dele e, com o Supabase ligado, também a chave que lê e altera a tabela de leads. Sem proteção, qualquer pessoa que tenha o endereço vê tudo. Explique isso ao usuário e só publique se ele confirmar.

Publique só o `index.html`, em uma pasta à parte: a Vercel recebe os arquivos da pasta em que o comando roda, e a do projeto guarda também o `.env` com as chaves. Crie o projeto vazio e exija login antes de publicar:

```bash
mkdir [NOME_DO_PROJETO]
cp index.html [NOME_DO_PROJETO]/
cd [NOME_DO_PROJETO]
vercel link --yes
vercel project protection enable --vercel-authentication --deployment-type all
```

Se o comando de proteção falhar, pare. Peça ao usuário para abrir o projeto no painel da Vercel, entrar em Deployment Protection, ligar Vercel Authentication, escolher All Deployments e salvar. Só depois publique:

```bash
vercel --prod --yes
```

Abra o endereço sem login e confirme que o CRM não aparece. O projeto na Vercel recebe o nome da pasta. Nas próximas vezes, copie o `index.html` novo para a mesma pasta e repita só o comando de publicar.

---

## O que o CRM entrega

- **Hoje**: a próxima conversa, a fila do dia e a agenda dos próximos sete dias.
- **Quadro**: oito etapas, de Novo a Ganhou, mais Sem resposta e Perdeu. Arrasta com o mouse, e no celular há o botão Mover.
- **Lista**: tabela com ordem, etapa, cidade e filtros, que baixa em CSV só o que está na tela.
- **Funil**: quantas empresas seguem de uma etapa para a outra, em qual contato respondem e por que se perde.
- **Ficha** de cada empresa: visão geral, rapport, ganchos de dor, mensagens e atividade, com notas e próximo passo.
- **Tudo no navegador**: funciona sem internet, com cópia de segurança em arquivo. Com o Supabase, em mais de um aparelho.

---

## Metas de qualidade por execução

- 50 empresas consolidadas, todas da região pedida.
- 40 por cento ou mais com CNPJ.
- 25 por cento ou mais com dono identificado.
- 60 por cento ou mais com Instagram localizado.
- 70 por cento ou mais com WhatsApp confirmado, se a Fase 06 rodou.
- Todas com três ou mais pontos de rapport humano.
- Todas com duas ou mais observações de gancho de dor.

Se ficar abaixo disso, conte ao usuário o que faltou e sugira mais buscas.

---

## Observações finais

- Mensagens só saem da fase opcional `generate_outreach.py`, em modo rascunho, com evidências explícitas, conferência em código e aprovação de uma pessoa antes de abrir o WhatsApp.
- Nunca envie mensagem. Quem revisa, edita e envia é sempre o usuário.
- Rapport é ponto de conexão: bairro, tempo de mercado, cultura da empresa, quem ela atende. Gancho de dor é observação concreta: site sem cadeado de segurança, avaliação sem resposta há 18 meses, Instagram parado.
- Se as empresas saírem com DDD de outro estado, confira `UF` e `DDDS` na Fase 02.

---

Método aberto por Maurício Ribeiro. Licença MIT.
