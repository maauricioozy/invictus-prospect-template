# Como rodar, passo a passo

O caminho curto está no [README](README.md#instalar): você instala, preenche o `.env`, abre o Claude Code e ele roda tudo. Este guia explica cada passo, para quem quer entender, rodar uma fase sozinha ou resolver um problema.

## O que você precisa

1. **Python 3.10 ou mais novo.** Confira com `python --version`.
2. **Chave do Google Places.** O Passo 2 mostra como criar, e o Passo 3, quanto custa.
3. **Claude Code** instalado, com uma conta paga do Claude. No Windows, instale colando `irm https://claude.ai/install.ps1 | iex` no terminal. No Mac e no Linux, `curl -fsSL https://claude.ai/install.sh | bash`. O [guia oficial](https://code.claude.com/docs/en/setup) tem outros caminhos.

São opcionais: o [Supabase](supabase/README.md), para usar o CRM em mais de um aparelho; a [Evolution API](https://doc.evolution-api.com/), para conferir quais números têm WhatsApp; e uma conta na Vercel, para pôr o CRM em um endereço com login.

## Passo 1: preparar os arquivos

Baixe o ZIP da [última versão](https://github.com/maauricioozy/invictus-prospect-template/releases/latest) e extraia, ou use `git clone https://github.com/maauricioozy/invictus-prospect-template`. Abra o terminal dentro da pasta e rode uma vez:

| Sistema | Comando |
|---|---|
| Windows | `powershell -ExecutionPolicy Bypass -File .\setup.ps1` |
| Mac e Linux | `bash setup.sh` |

Ele cria uma pasta `.venv` com o Python do projeto, instala as dependências, baixa o navegador usado no Passo 9 e cria o `.env`. Rodar de novo não apaga nada.

### Ligar o Python do projeto

Os comandos deste guia começam com `python` e contam com o Python do projeto, que tem as dependências. Em cada terminal novo, ligue primeiro:

| Sistema | Comando |
|---|---|
| Windows | `Set-ExecutionPolicy -Scope Process Bypass -Force; .\.venv\Scripts\Activate.ps1` |
| Mac e Linux | `source .venv/bin/activate` |

O começo da linha passa a mostrar `(.venv)`. No Windows, a primeira parte do comando libera o arquivo de ativação só naquela janela.

### Onde ficam os dados

Os scripts leem e gravam tudo na própria pasta do projeto. Para guardar os dados em outro lugar, ou separar uma rodada da outra, defina `PASTA_TRABALHO` no `.env`:

```env
PASTA_TRABALHO=rodadas/academias-recife
```

Um caminho relativo parte da pasta do projeto, e a pasta é criada se não existir. Ficam nela `prospects/`, `lotes_v2/`, os CSVs, os JSONs e o `index.html`. O `.env`, o `outreach_campaign.json` e o `template_crm.html` continuam na pasta do projeto.

## Passo 2: preencher o .env

Abra o arquivo `.env` em um editor de texto. No Windows, `notepad .env`.

```env
GOOGLE_PLACES_API_KEY=AIzaSy...SUA_CHAVE
AGENCIA="Sua Marca"
SEGMENTO="academias"
CIDADE="Recife"
```

A agência, o segmento e a cidade aparecem no topo do CRM. O que ficar vazio não aparece.

O nome da agência também identifica as suas conversas. Escolha um e mantenha: se você trocar depois, o CRM mostra as conversas do nome antigo e pergunta se quer trazer.

### Como criar a chave do Google

Os nomes entre parênteses são os da página em inglês, que é como o [guia do Google](https://developers.google.com/maps/documentation/places/web-service/get-api-key) escreve.

1. Entre no [Google Cloud](https://console.cloud.google.com/projectselector2/home/dashboard) com a sua conta e crie um projeto (**Create Project**).
2. Ligue o faturamento na [página de faturamento](https://console.cloud.google.com/projectselector/billing). O Google exige isso mesmo para quem fica na cota gratuita.
3. Abra a [Places API (New)](https://console.cloud.google.com/apis/library/places.googleapis.com) e clique no botão de ativar (**Enable**). Se no lugar dele aparecer o de gerenciar (**Manage**), ela já está ativa.
4. Na página de [chaves e credenciais](https://console.cloud.google.com/projectselector/google/maps-apis/credentials), crie uma chave de API (**Create credentials**, depois **API key**). Na lista de restrições (**Select API restrictions**), deixe só a **Places API (New)** e confirme em **Create**. Assim, se alguém pegar a chave, ela não abre outros serviços pagos.
5. Copie a chave para a linha `GOOGLE_PLACES_API_KEY` do `.env`. Não mande essa chave para ninguém.

Antes da primeira busca, trave o gasto, como mostra o fim da seção [Quanto custa](#quanto-custa).

## Passo 3: rodar o extrator (Fase 01)

Rode entre oito e doze buscas, combinando o segmento com sinônimos e cidades vizinhas:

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

## Passo 4: juntar e tirar repetidas (Fase 02)

Edite `merge.py`:

- `NICHE_TERMS`: termos que aparecem no nome das empresas do segmento.
- `BLACKLIST_TERMS`: termos a evitar.
- `UF` e `DDDS`: a sigla e os DDDs do estado alvo (ex: `PE`, com `81` e `87`).

O script junta os CSVs do dia mais recente. Se a extração levou mais de um dia, preencha também `DATE` com o começo da data: `2026-12` junta o mês todo.

```bash
python merge.py
```

Saída: `leads_bh_merged.csv`, com as 50 melhores.

## Passo 5: buscar o CNPJ (Fase 03)

```bash
python fase_a_cnpj.py
```

Procura o CNPJ no site de cada empresa. Costuma achar em 40 a 60 por cento. Sites institucionais têm o número no rodapé; páginas do Linktree e WordPress gratuito normalmente não.

## Passo 6: consultar a BrasilAPI (Fase 04)

```bash
python fase_b_brasilapi.py
```

Traz razão social, sócios, porte e data de abertura. Para 30 CNPJs, leva cerca de dez segundos. Salva `cnpj_enriquecidos.json`.

## Passo 7: pesquisar cada empresa com IA (Fase 05)

```bash
python gerar_lotes_v2.py
```

Cria cinco arquivos, `lotes_v2/lote_v2_[1-5].json`. No Claude Code, peça cinco subagentes `general-purpose` em paralelo, um para cada arquivo. O que cada um pesquisa está no [PROMPT.md](PROMPT.md), na Fase 05. Cada um grava o seu `enriched_v2_X.json`.

Com cinco em paralelo, leva de três a cinco minutos.

## Passo 8: conferir o WhatsApp (Fase 06, opcional)

Se você tem a Evolution API:

```bash
python fase_d_wa_validar.py
```

O script usa `EVOLUTION_API_URL`, `EVOLUTION_API_KEY` e `EVOLUTION_INSTANCE` do `.env` e confere os 50 números de uma vez. Saída: `wa_validado.json`.

Se o seu servidor não expõe a porta da Evolution API na internet, abra um túnel SSH em outro terminal e use `EVOLUTION_API_URL=http://localhost:8080`:

```bash
ssh -L 8080:localhost:8080 usuario@seu-servidor
```

Sem a Evolution API, pule este passo. O CRM mostra "Ainda não verificado" ao lado do número.

## Passo 9: contar os anúncios no Meta (Fase 07)

```bash
python fase_e_anuncia_real.py
```

Abre a Biblioteca de Anúncios pública do Meta, em um navegador sem janela, e conta os anúncios no ar de cada empresa. Para 50 empresas, leva de seis a oito minutos. Saída: `anuncia_validado.json`.

O navegador foi instalado no Passo 1. Se faltar, rode `python -m playwright install --only-shell chromium`.

## Passo 10: consolidar (Fase 08)

```bash
python consolidate_v2.py
```

Junta tudo em `leads_final.json`, calcula a prioridade de cada empresa e mostra um resumo.

| Comando | De onde tira os dados |
|---|---|
| `python consolidate_v2.py` | dos arquivos desta rodada |
| `python consolidate_v2.py --source=supabase` | da sua nuvem |
| `python consolidate_v2.py --source=hybrid` | dos arquivos, com a etapa que está na nuvem |

## Passo 10b: atualizar a nuvem (Fase 08a, opcional)

Só se você preencheu o Supabase no `.env`:

```bash
python fase_sync_supabase.py
```

É o que permite repetir a busca sem perder o trabalho. Ele:

- Compara a lista nova com a que está na sua conta, por CNPJ, depois WhatsApp, depois nome.
- Acrescenta só as empresas que faltam.
- Nas que já existem, atualiza a nota no Maps e a contagem de anúncios. **Não toca em etapa, notas, atividade nem rapport.**
- Registra a rodada, que aparece no CRM em **Buscas já feitas**, no menu ⋯.
- Marca no `leads_final.json` as empresas que são novas.

Use `--dry-run` para simular sem gravar nada, e `--input outro.json` para enviar outro arquivo.

No CRM, as empresas da rodada têm o selo **Nova**. O filtro **Da última busca** mostra só elas, e **Não contactados** esconde quem já saiu da primeira etapa.

## Passo 11: montar o CRM (Fase 09)

```bash
python build_html_v2.py
```

Gera o `index.html`. Dê dois cliques nele: abre direto no navegador, sem servidor e sem internet.

As etapas e as notas ficam no navegador em que você trabalha. Use sempre o mesmo navegador e o mesmo arquivo, e guarde de vez em quando uma cópia: menu ⋯, **Salvar cópia de segurança**.

Quando fizer outra busca, rode este passo de novo. O CRM reconhece as empresas que já tinham conversa, mesmo que tenham mudado de lugar na lista.

### Já usava a versão 1?

A versão 1 guardava as conversas pelo número da empresa na lista, e esse número muda a cada busca. Por isso, abra a página nova **com a mesma lista, antes de fazer outra busca**. O CRM mostra todas as conversas, cada uma com o nome da empresa e o que estava anotado. Desmarque as que não combinam e clique em **Trazer**. Se nenhuma combinar, escolha **Não são essas**. O que não vier continua guardado, e dá para ver de novo pelo menu ⋯.

## Passo 12: publicar na Vercel (opcional)

Para usar o CRM em um computador só, basta o `index.html` do Passo 11. Este passo serve para abrir também no celular ou em outro computador.

**O `index.html` leva todas as empresas dentro dele.** Com o Supabase ligado, leva também a chave que lê e altera a tabela de leads. Na Vercel, qualquer pessoa que tenha o endereço vê tudo, a não ser que você exija login. Por isso, crie o projeto vazio e ligue a proteção antes de publicar:

```bash
mkdir crm-academias-recife
cp index.html crm-academias-recife/
cd crm-academias-recife
vercel link --yes
vercel project protection enable --vercel-authentication --deployment-type all
```

Se o último comando der erro, não publique ainda. Atualize o programa da Vercel com `npm i -g vercel@latest` ou ligue a proteção no painel: abra o projeto, entre em Deployment Protection, ligue Vercel Authentication, escolha All Deployments e salve. O plano gratuito já inclui essa proteção.

Com a proteção ligada, publique:

```bash
vercel --prod --yes
```

Abra o endereço em uma janela anônima. Ele deve pedir o login da Vercel, sem mostrar o CRM.

Use sempre uma pasta à parte, só com o `index.html`. A Vercel recebe os arquivos da pasta em que o comando roda, e a do projeto guarda também o `.env` com as suas chaves. Se você definiu `PASTA_TRABALHO`, copie o `index.html` que está nela. O projeto na Vercel recebe o nome da pasta. Nas próximas vezes, copie o `index.html` novo para a mesma pasta e repita só o comando de publicar.

## Trocar de segmento ou de cidade

- **`.env`**: `SEGMENTO` e `CIDADE`, que aparecem no topo do CRM. Mantenha a `AGENCIA`: é ela que identifica as suas conversas.
- **`merge.py`**: `NICHE_TERMS`, com termos do novo segmento (ex: `['odontolog', 'dentista', 'ortodontia']`), `BLACKLIST_TERMS`, `UF` e `DDDS`.
- **Pesquisa da Fase 05**: conte aos subagentes como é o mercado. "Certificadoras competem com Certisign e Valid" vira "dentistas competem com OdontoCompany e Orthodontic Center".

Para trabalhar em mais de uma cidade ou segmento sem misturar os arquivos, use uma `PASTA_TRABALHO` para cada um. No CRM, quem já tinha conversa continua aparecendo.

## Dicas

- Comece com três a cinco buscas no extrator. Se vierem menos de 100 empresas, faça mais três a cinco.
- Cidades com menos de 500 mil habitantes podem ter menos de 30 empresas de um ramo. Some as cidades vizinhas.
- O extrator só encontra quem está no Google Maps. Para e-commerce e empresas de software, use outra fonte.
- Se a BrasilAPI responder HTTP 400 para vários CNPJs, a Fase 03 deve ter pegado números errados nos sites. Revise o `cnpj_encontrados.json`.

## Problemas comuns

- **O extrator traz poucas empresas**: cada consulta traz no máximo 20. Rode mais buscas, com sinônimos, bairros e cidades vizinhas. Se o problema for a chave, o faturamento ou a cota, ele mostra a mensagem do Google.
- **O merge.py diz que nenhuma empresa passou no filtro**: os termos ou o estado ainda são os do exemplo. Ajuste `NICHE_TERMS`, `BLACKLIST_TERMS`, `UF` e `DDDS`, como no Passo 4.
- **Falta um módulo, como `requests` ou `dotenv`**: o terminal está com outro Python. Ligue o do projeto, como no Passo 1.
- **A maioria dos sites não tem CNPJ**: são páginas do Linktree ou redes sociais. De 30 a 40 por cento sem CNPJ é normal.
- **BrasilAPI HTTP 429**: muitas consultas em pouco tempo. Aumente a pausa de `0.3` para `0.5` em `fase_b_brasilapi.py`.
- **Um subagente grava JSON quebrado**: peça de novo, com o formato exato que está na Fase 05 do PROMPT.md.
- **A contagem de anúncios do Meta trava**: confira se o navegador foi instalado, como no Passo 9. No Linux, ele pode pedir bibliotecas do sistema: `sudo .venv/bin/python -m playwright install-deps chromium`. Se persistir, aumente a pausa entre as consultas.
- **O CRM abriu sem as minhas conversas**: confira se é o mesmo navegador, o mesmo arquivo e o mesmo nome em `AGENCIA`. Se você tem uma cópia de segurança, abra pelo menu ⋯.

## Quanto tempo leva

Estimativa para 50 empresas de uma cidade:

| Fase | Tempo |
|---|---|
| 01, extração, com várias buscas | cinco a dez minutos |
| 02, juntar | dez segundos |
| 03, CNPJ | dois a três minutos |
| 04, BrasilAPI | dez segundos |
| 05, cinco subagentes | três a cinco minutos |
| 06, WhatsApp (opcional) | 30 segundos |
| 07, anúncios no Meta | seis a oito minutos |
| 08 e 09, consolidar e montar | dois segundos |

**Total: entre 18 e 28 minutos.**
