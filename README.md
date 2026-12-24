<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/capa-escuro.png">
    <img src="docs/capa-claro.png" alt="Invictus Prospect Template. Uma lista de empresas da cidade pronta para ligar.">
  </picture>
</p>

Encontra empresas do ramo e da cidade que você escolher, completa os dados de cada uma e monta um CRM, a página onde você acompanha as conversas. É para quem vende serviço a negócios locais e quer saber **quem chamar agora e o que dizer**.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/licen%C3%A7a-MIT-0f7b6c?style=flat-square" alt="Licença MIT"></a>
  <img src="https://img.shields.io/badge/Windows%20%C2%B7%20Mac%20%C2%B7%20Linux-141416?style=flat-square" alt="Windows, Mac e Linux">
  <a href="https://github.com/maauricioozy/invictus-prospect-template/releases/latest"><img src="https://img.shields.io/github/v/release/maauricioozy/invictus-prospect-template?style=flat-square&label=vers%C3%A3o&color=0f7b6c" alt="Versão mais recente"></a>
  <a href="https://github.com/maauricioozy/invictus-prospect-template/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/maauricioozy/invictus-prospect-template/ci.yml?branch=main&style=flat-square&label=testes&color=0f7b6c" alt="Situação dos testes"></a>
</p>

[**Experimentar no navegador**](https://invictus-prospect-template.vercel.app/exemplo) · [Baixar](https://github.com/maauricioozy/invictus-prospect-template/releases/latest/download/invictus-prospect-template.zip) · [Instalar](#instalar) · [Como usar](#como-usar) · [English](README.en.md)

<p align="center">
  <img src="docs/demo.gif" alt="A rua de lojas da tela Hoje, uma conversa registrada, o Quadro com as etapas e a ficha de uma empresa.">
</p>

Todas as empresas das imagens são inventadas.

## O que ele faz

### O dia começa na porta aberta

Cada empresa é uma lojinha na rua, e a que está com a porta aberta é a próxima conversa. Ali mesmo você abre o WhatsApp dela, registra o que aconteceu ou adia para amanhã. Ao lado fica a agenda dos próximos dias.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/hoje-escuro.png">
  <img src="docs/telas/hoje-claro.png" alt="Tela Hoje: a próxima conversa em destaque, as seguintes na fila e a agenda da semana.">
</picture>

### A loja ganha cor conforme a conversa anda

Empresa nova é uma loja toda branca. Você chamou, a porta é pintada. Ela respondeu, o toldo abre. Marcou conversa, chega a placa. Recebeu a proposta, as paredes ganham cor. Virou cliente, a loja fica completa, com bandeirinhas. Quem parou de responder fica apagada, e quem disse não baixa a porta de aço.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/etapas-escuro.png">
  <img src="docs/telas/etapas-claro.png" alt="As oito etapas, da loja branca de Novo à loja completa de Ganhou, e as duas saídas: Sem resposta e Perdeu.">
</picture>

No **Quadro**, você arrasta a empresa de uma etapa para a outra.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/quadro-escuro.png">
  <img src="docs/telas/quadro-claro.png" alt="Tela Quadro com uma coluna por etapa e as empresas dentro de cada uma.">
</picture>

### Antes de chamar, você sabe com quem vai falar

A ficha junta dono, sócios, tempo de mercado, site, Instagram e anúncios no ar. Ela separa o que aproxima vocês, em **Rapport**, do problema que você pode resolver, em **Ganchos de dor**. As notas e a data do próximo contato ficam no mesmo lugar.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/ficha-escuro.png">
  <img src="docs/telas/ficha-claro.png" alt="Ficha de uma empresa aberta ao lado do quadro, com contatos, etapa, próximo passo e o que dizer.">
</picture>

### Qualquer recorte vira planilha

Na **Lista**, filtre por etapa, cidade, prioridade, dono ou WhatsApp e baixe só aquelas empresas em CSV, o formato que o Excel e o Google Planilhas abrem.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/lista-escuro.png">
  <img src="docs/telas/lista-claro.png" alt="Tela Lista com filtros no topo e uma linha por empresa.">
</picture>

### Dá para ver onde as conversas param

O **Funil** mostra quantas empresas passaram de cada etapa para a seguinte, em qual contato elas respondem e por que você perde.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/funil-escuro.png">
  <img src="docs/telas/funil-claro.png" alt="Tela Funil com a quantidade e a porcentagem que seguiu de cada etapa para a próxima.">
</picture>

### Cabe no celular

As mesmas quatro telas, com botões do tamanho do dedo. Para abrir no celular, veja as [perguntas comuns](#perguntas-comuns).

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/telas/celular-hoje-escuro.png">
    <img src="docs/telas/celular-hoje-claro.png" width="270" alt="Tela Hoje no celular.">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/telas/celular-quadro-escuro.png">
    <img src="docs/telas/celular-quadro-claro.png" width="270" alt="Tela Quadro no celular, com uma etapa por vez.">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/telas/celular-ficha-escuro.png">
    <img src="docs/telas/celular-ficha-claro.png" width="270" alt="Ficha de uma empresa no celular.">
  </picture>
</p>

### De onde vêm os dados

| Fonte | O que ela traz |
|---|---|
| Google Maps | Nome, endereço, telefone, site, nota e quantidade de avaliações |
| Site da empresa | CNPJ |
| BrasilAPI | Razão social, sócios, porte e data de abertura |
| Claude Code | Instagram, dono, assuntos para puxar conversa e o que dá para melhorar |
| Biblioteca de Anúncios do Meta | Quantos anúncios a empresa tem no ar |
| Evolution API (opcional) | Se o número tem WhatsApp |

## Instalar

Você vai precisar de três coisas:

- **Python 3.10 ou mais novo**, a linguagem em que o projeto foi escrito. É gratuito, em [python.org](https://www.python.org/downloads/).
- **Claude Code**, o assistente da Anthropic que executa os passos no seu computador. Pede uma [conta paga do Claude](https://code.claude.com/docs/en/setup).
- **Uma chave do Google**, o código que libera a busca de empresas. O Google exige uma conta com faturamento, e as primeiras 1.000 consultas do mês são gratuitas. O guia mostra [como criar a chave](COMO_RODAR.md#como-criar-a-chave-do-google) e [como travar o gasto](COMO_RODAR.md#quanto-custa).

> **Quer conhecer antes?** O [exemplo](https://invictus-prospect-template.vercel.app/exemplo) abre no navegador, sem instalar nada, com 24 empresas inventadas.

### Windows

1. Baixe o [invictus-prospect-template.zip](https://github.com/maauricioozy/invictus-prospect-template/releases/latest/download/invictus-prospect-template.zip). Clique nele com o botão direito, escolha **Extrair Tudo** e guarde a pasta onde quiser.
2. Abra a pasta, clique com o botão direito em um espaço vazio e escolha **Abrir no Terminal**. O terminal é a janela em que se digitam comandos. No Windows 10, segure `Shift` ao clicar e escolha **Abrir janela do PowerShell aqui**.
3. Cole este comando e aperte Enter. Ele prepara o projeto, ocupa cerca de 500 MB e cria o arquivo `.env`, onde ficam as suas configurações.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

4. Digite `notepad .env`, preencha estas quatro linhas e salve:

   ```env
   GOOGLE_PLACES_API_KEY=a chave que o Google deu
   AGENCIA="O nome da sua empresa"
   SEGMENTO="academias"
   CIDADE="Recife"
   ```

5. Digite `claude` e, quando ele abrir, escreva: **Leia o PROMPT.md e siga as fases.** Ele pergunta antes de rodar cada programa.
6. No fim, dê dois cliques no arquivo `index.html`, que aparece na pasta. É o seu CRM.

### Mac e Linux

No terminal:

```sh
git clone https://github.com/maauricioozy/invictus-prospect-template
cd invictus-prospect-template
bash setup.sh
```

Depois siga do passo 4 em diante, com o editor de texto que você preferir no lugar do `notepad`.

### Atualizar e desinstalar

- **Atualizar:** baixe a versão nova, extraia por cima da pasta antiga e rode de novo o comando do passo 3. O `.env`, as suas listas e as conversas continuam. Se você ajustou o `merge.py`, guarde a sua cópia antes. Depois refaça a página com `.venv\Scripts\python build_html_v2.py`.
- **Desinstalar:** rode `.venv\Scripts\python -m playwright uninstall`, que remove o navegador baixado, e apague a pasta. As conversas ficam guardadas no seu navegador. Para apagar também, antes use **Zerar o andamento**, no menu ⋯ do CRM, e depois **Apagar**, em **O que já foi zerado**, no mesmo menu. As conversas da versão 1, os arquivos que você baixou e o que está no Supabase não entram nisso.

> **Já usava a versão 1?** Abra a página nova com a mesma lista de empresas, no mesmo navegador, antes de fazer outra busca. Ela mostra todas as conversas antigas, cada uma ao lado da empresa, e só traz as que você deixar marcadas. A versão 1 numerava as empresas de novo a cada busca, por isso só você pode confirmar.

## Como usar

| Você quer | Faça assim |
|---|---|
| Saber quem chamar agora | Abra **Hoje**. A loja de porta aberta é a próxima |
| Guardar o que foi conversado | Na ficha, em **Atividade**, escreva a nota |
| Mudar de etapa | Arraste no **Quadro**. No celular, toque em **Mover** |
| Marcar quando voltar a falar | Na ficha, em **Sem próximo passo**, toque em **Marcar** |
| Achar uma empresa | `Ctrl` + `K` e digite o nome, o dono ou o bairro |
| Levar uma lista para a planilha | Filtre na **Lista**. No menu ⋯, **Baixar planilha** |
| Voltar atrás | **Desfazer**, no aviso que aparece embaixo, ou `Ctrl` + `Z` |
| Guardar tudo em um arquivo | No menu ⋯, **Salvar cópia de segurança** |
| Buscar mais empresas | Abra o Claude Code na mesma pasta e peça outra rodada |

O WhatsApp abre com o número pronto, e quem envia é sempre você. Na volta, o CRM pergunta se a mensagem foi e, com um toque, muda a etapa.

<details>
<summary><b>Todos os atalhos de teclado</b></summary>

| Tecla | O que faz |
|---|---|
| `Ctrl` + `K` ou `/` | Busca uma empresa |
| `1` a `4` | Hoje, Quadro, Lista e Funil |
| `J` e `K` | Próxima empresa e anterior, com a ficha aberta |
| `M` | Muda a etapa da empresa |
| `Ctrl` + `Z` | Desfaz a última mudança |
| `Esc` | Fecha a ficha ou a janela |

</details>

## Privacidade

- O CRM é um arquivo no seu computador. Ele não tem cadastro, não envia estatística e não busca nada na internet ao abrir.
- As etapas, as notas e as datas ficam no seu navegador. Se você ligar o Supabase, um banco de dados na internet, elas vão também para a sua própria conta nele.
- Durante a busca, os programas falam com o Google, os sites das empresas, a BrasilAPI e o Meta. O Claude Code lê os dados das empresas para pesquisar cada uma.
- As chaves ficam no arquivo `.env`, no seu computador. Só a chave pública do Supabase entra na página, e só se você ligar a nuvem.

> **Vai pôr o CRM na internet?** O `index.html` leva todas as empresas dentro dele. Publique só com login, como mostra o [passo 12 do guia](COMO_RODAR.md#passo-12-publicar-na-vercel-opcional).

## Limites

- A tela está só em português do Brasil, e a pesquisa de CNPJ só serve para empresas brasileiras.
- O Google cobra por consulta depois de 1.000 por mês. Doze buscas gastam no máximo 48.
- Os [termos da Google Maps Platform](https://cloud.google.com/maps-platform/terms), na seção 3.2.3, proíbem copiar e guardar nomes, endereços e avaliações de empresas, e o extrator grava esses dados no seu computador. Leia os termos antes de usar.
- Conferir se um número tem WhatsApp depende da Evolution API, um servidor que você mesmo instala. Sem ela, o CRM mostra "Ainda não verificado".
- A consulta pública de anúncios do Google é incompleta no Brasil, então "Anuncia no Google" sai "Não" para quase todas.
- Sem o Supabase, as conversas ficam em um navegador só. Com ele, quem abre a página vê e muda tudo: não há um login para cada pessoa.
- A tela pede um navegador atualizado em 2024 ou depois. Ela é testada no Chromium, no Firefox e no motor do Safari, mas ainda não em um iPhone nem em um Mac de verdade.

## Perguntas comuns

<details>
<summary><b>Preciso saber programar?</b></summary>

Não. Você cola um comando, preenche quatro linhas e conversa em português com o Claude Code. Se algo parar no meio, mostre a mensagem de erro para ele.
</details>

<details>
<summary><b>Quanto custa?</b></summary>

O projeto é gratuito. Você paga a sua conta do Claude e, se passar de 1.000 consultas no mês, o Google. A BrasilAPI e a Biblioteca de Anúncios do Meta são gratuitas, e o Supabase tem um plano gratuito.
</details>

<details>
<summary><b>Funciona sem internet?</b></summary>

O CRM funciona: abre, salva e baixa planilha sem conexão. Só a busca de empresas precisa de internet. Com o Supabase ligado, o que você mudar sem conexão é enviado quando ela voltar.
</details>

<details>
<summary><b>Fiz uma busca nova. Perco as conversas?</b></summary>

Não. O CRM reconhece cada empresa pelo endereço no Google Maps, pelo CNPJ, pelo telefone ou pelo nome, mesmo que ela mude de lugar na lista. Quem não veio na busca nova, mas já tinha conversa, continua no CRM.
</details>

<details>
<summary><b>Como levo as conversas para outro computador?</b></summary>

No menu ⋯, use **Salvar cópia de segurança**. No outro computador, abra o CRM feito com a mesma lista e use **Abrir cópia de segurança**. Para manter os dois sempre iguais, ligue o Supabase.
</details>

<details>
<summary><b>Como abro no celular?</b></summary>

A página precisa estar em um endereço na internet, com login. O [passo 12 do guia](COMO_RODAR.md#passo-12-publicar-na-vercel-opcional) mostra como fazer isso de graça. Ligue também o [Supabase](supabase/README.md), para o celular e o computador verem as mesmas conversas.
</details>

<details>
<summary><b>O Windows diz que não encontrou o Python.</b></summary>

Se você acabou de instalar, feche o terminal e abra outro. Se não resolver, instale de novo e, quando o instalador mostrar a opção **Add python.exe to PATH**, marque.
</details>

## Para quem programa

Python no processamento e JavaScript puro na tela, sem etapa de build. O CRM inteiro é o `template_crm.html`: o `build_html_v2.py` coloca as empresas dentro dele e grava o `index.html`.

```text
extrator.py              empresas no Google Maps             prospects/*.csv
merge.py                 junta, tira repetidas e filtra      leads_bh_merged.csv
fase_a_cnpj.py           CNPJ no site de cada empresa        cnpj_encontrados.json
fase_b_brasilapi.py      razão social, sócios e porte        cnpj_enriquecidos.json
gerar_lotes_v2.py        divide para cinco subagentes        lotes_v2/
fase_d_wa_validar.py     confere o WhatsApp (opcional)       wa_validado.json
fase_e_anuncia_real.py   anúncios no ar no Meta              anuncia_validado.json
consolidate_v2.py        junta tudo e calcula a prioridade   leads_final.json
fase_sync_supabase.py    envia para a nuvem (opcional)
generate_outreach.py     rascunhos de mensagem (opcional)    outreach_drafts.json
build_html_v2.py         monta a página                      index.html
```

Cada fase roda sozinha. O caminho dos dados está em [arquitetura.md](arquitetura.md), e o passo a passo, em [COMO_RODAR.md](COMO_RODAR.md). Para guardar os dados de cada rodada em uma pasta, defina `PASTA_TRABALHO` no `.env`.

`python build_html_v2.py --demo` monta o exemplo em `examples/index.html`, sem instalar pacote nenhum e sem ler o `.env`.

### Mensagens com IA

Opcional. Para cada empresa, a IA escreve três rascunhos: direta, gancho real e diagnóstica. Ela recebe só os fatos que a pesquisa encontrou e mostra de onde tirou cada um. Depois, um conferidor em código bloqueia o texto que promete resultado, leva link, usa termo proibido na sua campanha ou cita um fato que não existe. O CRM só leva ao WhatsApp o rascunho que você aprovou, e nada é enviado sozinho.

```sh
cp outreach_campaign.example.json outreach_campaign.json   # personalize a campanha
python generate_outreach.py --dry-run                      # confere os arquivos, sem chave e sem gasto
python generate_outreach.py --limit 10
python build_html_v2.py
```

| Provedor | Chave no `.env` | Modelo padrão | Linha que troca o modelo |
|---|---|---|---|
| `openai` (padrão) | `OPENAI_API_KEY` | `gpt-5.6-luna` | `OPENAI_MODEL` |
| `xai` (Grok) | `XAI_API_KEY` | `grok-4.7` | `XAI_MODEL` |

`OUTREACH_PROVIDER=xai` troca o provedor. As opções `--provider` e `--model` valem só para aquela execução. Quem não mudou desde a última vez mantém o rascunho, e `--force` refaz.

### Modo incremental com Supabase

Opcional. A partir da segunda rodada, o `fase_sync_supabase.py` compara a lista nova com a que está na sua conta. Ele acrescenta só as empresas que faltam, atualiza a nota no Maps e a contagem de anúncios das outras e não toca em etapas, notas nem histórico. Cada pessoa cria o próprio projeto, como mostra [supabase/README.md](supabase/README.md).

### Testes

```sh
python -m playwright install chromium firefox webkit   # uma vez, para testar as telas
python -m unittest discover -s tests                   # fases, página gerada e telas no Chromium
node --test tests/crm.test.js tests/nuvem.test.js      # dados e nuvem, sem navegador
```

Nenhum teste chama o Google nem gasta cota. Com `NAVEGADOR=firefox` ou `NAVEGADOR=webkit`, `python -m unittest tests.test_crm_navegador` repete as telas no Firefox e no motor do Safari.

Quer melhorar alguma coisa? Comece pelo [CONTRIBUTING.md](CONTRIBUTING.md). Achou uma falha de segurança? Veja o [SECURITY.md](SECURITY.md).

## Licença e créditos

Código aberto sob a [licença MIT](LICENSE): use, mude, distribua e cobre pelo serviço, mantendo o aviso de autoria. As letras da tela são a Gabarito e a Figtree, da SIL Open Font License ([aviso completo](docs/LICENCAS-DE-TERCEIROS.md)).

Feito por [Maurício Ribeiro](https://www.linkedin.com/in/maumarketingdigital/).

<!-- outros-projetos -->
## Outros projetos

Todos de graça, em português e com o código aberto.

<table>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/caneta-de-tela"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/caneta-de-tela/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/caneta-de-tela/main/docs/capa-claro.png" alt="Caneta de tela: Risque, explique e copie qualquer coisa da tela."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/voz-local"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/voz-local/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/voz-local/main/docs/capa-claro.png" alt="Voz Local: Fale. O texto aparece onde o cursor está."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/limites-das-ias"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/limites-das-ias/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/limites-das-ias/main/docs/capa-claro.png" alt="Limites das IAs: Quanto ainda resta no Claude, no Codex e no Antigravity."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/pagina-inteira"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/pagina-inteira/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/pagina-inteira/main/docs/capa-claro.png" alt="Página Inteira: A página toda em uma imagem só."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/dublador-ao-vivo"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/dublador-ao-vivo/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/dublador-ao-vivo/main/docs/capa-claro.png" alt="Dublador ao Vivo: O vídeo fala inglês. Você ouve em português."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/vigia-de-sites"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/vigia-de-sites/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/vigia-de-sites/main/docs/capa-claro.png" alt="Vigia de Sites: Seu site caiu? Você fica sabendo antes do cliente."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/kanban-atividades"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/kanban-atividades/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/kanban-atividades/main/docs/capa-claro.png" alt="Kanban de atividades: Tudo o que você precisa fazer, em um quadro só."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/negativacao-ia"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/negativacao-ia/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/negativacao-ia/main/docs/capa-claro.png" alt="Negativação IA: O termo que só gasta sai da campanha com o seu ok."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/agent-skills-ptbr"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/agent-skills-ptbr/main/docs/capa-escuro.png"><img src="https://raw.githubusercontent.com/maauricioozy/agent-skills-ptbr/main/docs/capa-claro.png" alt="Skills em português: Métodos prontos para o seu agente trabalhar melhor."></picture></a></td>
</tr>
</table>
<!-- fim-outros-projetos -->
