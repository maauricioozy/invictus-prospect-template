<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/cover-dark.png">
    <img src="docs/cover-light.png" alt="Invictus Prospect Template. A list of local businesses, ready to call.">
  </picture>
</p>

Finds businesses by trade and city, fills in what is public about each one and builds a CRM, the page where you keep track of every conversation. It is for people who sell services to local businesses and want to know **who to call now and what to say**.

<p>
  <a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-0f7b6c?style=flat-square" alt="MIT license"></a>
  <img src="https://img.shields.io/badge/Windows%20%C2%B7%20Mac%20%C2%B7%20Linux-141416?style=flat-square" alt="Windows, Mac and Linux">
  <a href="https://github.com/maauricioozy/invictus-prospect-template/releases/latest"><img src="https://img.shields.io/github/v/release/maauricioozy/invictus-prospect-template?style=flat-square&label=version&color=0f7b6c" alt="Latest version"></a>
  <a href="https://github.com/maauricioozy/invictus-prospect-template/actions/workflows/ci.yml"><img src="https://img.shields.io/github/actions/workflow/status/maauricioozy/invictus-prospect-template/ci.yml?branch=main&style=flat-square&label=tests&color=0f7b6c" alt="Test status"></a>
</p>

[**Try it in your browser**](https://invictus-prospect-template.vercel.app/exemplo) · [Download](https://github.com/maauricioozy/invictus-prospect-template/releases/latest/download/invictus-prospect-template.zip) · [Install](#install) · [How to use it](#how-to-use-it) · [Português](README.md)

<p align="center">
  <img src="docs/demo.gif" alt="The street of shops on the Today screen, a conversation being logged, the board with its stages and one business record.">
</p>

Every business in these pictures is made up.

> **Before you start:** the screens are in Brazilian Portuguese, and the company registry lookup only covers businesses in Brazil.

## What it does

### Your day starts at the open door

Each business is a small shop on a street, and the one with its door open is your next conversation. Right there you open its WhatsApp chat, log what happened or push it to tomorrow. The agenda for the coming days sits beside it.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/hoje-escuro.png">
  <img src="docs/telas/hoje-claro.png" alt="Today screen: the next conversation highlighted, the ones after it in line and the week's agenda.">
</picture>

### The shop gains color as the conversation moves

A new business is an all white shop. You reach out and the door gets painted. They reply and the awning opens. You book a call and the sign goes up. They receive a proposal and the walls take on color. They become a customer and the shop is complete, bunting included. Those who stop replying fade, and those who say no pull the shutter down.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/etapas-escuro.png">
  <img src="docs/telas/etapas-claro.png" alt="The eight stages, from the white shop of a new business to the complete shop of a customer, plus no reply and lost.">
</picture>

On the **board** (Quadro), you drag a business from one stage to another.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/quadro-escuro.png">
  <img src="docs/telas/quadro-claro.png" alt="Board screen with one column per stage and the businesses inside each one.">
</picture>

### You know who you are calling

The record brings together the owner, partners, years in business, website, Instagram and live ads. It keeps what helps you connect (**Rapport**) apart from the problem you can solve (**Ganchos de dor**). Your notes and the date of the next contact live in the same place.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/ficha-escuro.png">
  <img src="docs/telas/ficha-claro.png" alt="A business record open beside the board, with contacts, stage, next step and what to say.">
</picture>

### Any selection becomes a spreadsheet

On the **list** (Lista), filter by stage, city, priority, owner or WhatsApp and download just those businesses as CSV, the format Excel and Google Sheets open.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/lista-escuro.png">
  <img src="docs/telas/lista-claro.png" alt="List screen with filters on top and one row per business.">
</picture>

### You see where conversations stall

The **funnel** (Funil) shows how many businesses moved from each stage to the next, on which contact they reply and why you lose them.

<picture>
  <source media="(prefers-color-scheme: dark)" srcset="docs/telas/funil-escuro.png">
  <img src="docs/telas/funil-claro.png" alt="Funnel screen with the number and percentage that moved from each stage to the next.">
</picture>

### It fits your phone

The same four screens, with buttons sized for a finger. The [questions](#questions) below explain how to open it on your phone.

<p align="center">
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/telas/celular-hoje-escuro.png">
    <img src="docs/telas/celular-hoje-claro.png" width="270" alt="Today screen on a phone.">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/telas/celular-quadro-escuro.png">
    <img src="docs/telas/celular-quadro-claro.png" width="270" alt="Board on a phone, one stage at a time.">
  </picture>
  <picture>
    <source media="(prefers-color-scheme: dark)" srcset="docs/telas/celular-ficha-escuro.png">
    <img src="docs/telas/celular-ficha-claro.png" width="270" alt="A business record on a phone.">
  </picture>
</p>

### Where the data comes from

| Source | What it brings |
|---|---|
| Google Maps | Name, address, phone, website, rating and number of reviews |
| The business website | CNPJ, the Brazilian company number |
| BrasilAPI | Legal name, partners, size and opening date |
| Claude Code | Instagram, owner, conversation starters and what could be better |
| Meta Ad Library | How many ads the business is running |
| Evolution API (optional) | Whether the number is on WhatsApp |

## Install

You will need three things:

- **Python 3.10 or newer**, the language the project is written in. It is free, at [python.org](https://www.python.org/downloads/).
- **Claude Code**, Anthropic's assistant that runs the steps on your computer. It requires a [paid Claude account](https://code.claude.com/docs/en/setup).
- **A Google key**, the code that unlocks the business search. Google requires an account with billing enabled, and the first 1,000 queries each month are free. The guide, in Portuguese, shows [how to create the key](COMO_RODAR.md#como-criar-a-chave-do-google) and [how to cap spending](COMO_RODAR.md#quanto-custa).

> **Want a look first?** The [example](https://invictus-prospect-template.vercel.app/exemplo) opens in your browser, with nothing to install and 24 made-up businesses.

### Windows

1. Download [invictus-prospect-template.zip](https://github.com/maauricioozy/invictus-prospect-template/releases/latest/download/invictus-prospect-template.zip). Right-click it, choose **Extract All** and keep the folder wherever you like.
2. Open the folder, right-click an empty area and choose **Open in Terminal**. The terminal is the window where you type commands. On Windows 10, hold `Shift` while you click and choose **Open PowerShell window here**.
3. Paste this command and press Enter. It prepares the project, takes about 500 MB and creates the `.env` file, where your settings live.

   ```powershell
   powershell -ExecutionPolicy Bypass -File .\setup.ps1
   ```

4. Type `notepad .env`, fill in these four lines and save:

   ```env
   GOOGLE_PLACES_API_KEY=the key Google gave you
   AGENCIA="Your company name"
   SEGMENTO="academias"
   CIDADE="Recife"
   ```

   `SEGMENTO` is the trade (here, gyms) and `CIDADE` is the city.

5. Type `claude` and, once it opens, write: **Leia o PROMPT.md e siga as fases.** It means "read PROMPT.md and follow the phases". It asks before running each program.
6. At the end, double-click `index.html`, which appears in the folder. That is your CRM.

### Mac and Linux

In the terminal:

```sh
git clone https://github.com/maauricioozy/invictus-prospect-template
cd invictus-prospect-template
bash setup.sh
```

Then follow from step 4 on, with the text editor of your choice instead of `notepad`.

### Update and uninstall

- **Update:** download the new version, extract it over the old folder and run the command from step 3 again. Your `.env`, your lists and your conversations stay. If you edited `merge.py`, keep a copy first. Then rebuild the page with `.venv\Scripts\python build_html_v2.py`.
- **Uninstall:** run `.venv\Scripts\python -m playwright uninstall`, which removes the downloaded browser, and delete the folder. Conversations are kept in your web browser. To erase them too, first use **Zerar o andamento** in the CRM's ⋯ menu, then **Apagar** under **O que já foi zerado**, in the same menu. Version 1 conversations, files you downloaded and what is in Supabase are not included.

> **Coming from version 1?** Open the new page with the same list of businesses, in the same browser, before running another search. It shows every old conversation next to its business and only brings the ones you leave checked. Version 1 renumbered every business on each search, so only you can confirm.

## How to use it

| You want to | Do this |
|---|---|
| Know who to call now | Open **Hoje**. The shop with the open door is next |
| Keep what was said | In the record, under **Atividade**, write a note |
| Change the stage | Drag it on **Quadro**. On a phone, tap **Mover** |
| Set the next contact | In the record, under **Sem próximo passo**, tap **Marcar** |
| Find a business | `Ctrl` + `K`, then type a name, an owner or a neighborhood |
| Take a list to a spreadsheet | Filter on **Lista**. In the ⋯ menu, **Baixar planilha** |
| Undo | **Desfazer**, in the message at the bottom, or `Ctrl` + `Z` |
| Save everything to a file | In the ⋯ menu, **Salvar cópia de segurança** |
| Find more businesses | Open Claude Code in the same folder and ask for another round |

WhatsApp opens with the number filled in, and you are always the one who sends. When you come back, the CRM asks whether the message went out and, with one tap, changes the stage.

<details>
<summary><b>All keyboard shortcuts</b></summary>

| Key | What it does |
|---|---|
| `Ctrl` + `K` or `/` | Finds a business |
| `1` to `4` | Today, board, list and funnel |
| `J` and `K` | Next and previous business, with a record open |
| `M` | Changes the stage |
| `Ctrl` + `Z` | Undoes the last change |
| `Esc` | Closes the record or the window |

</details>

## Privacy

- The CRM is a file on your computer. It has no sign-up, sends no analytics and fetches nothing from the internet when it opens.
- Stages, notes and dates stay in your web browser. If you turn on Supabase, an online database, they also go to your own account there.
- During a search, the programs talk to Google, the business websites, BrasilAPI and Meta. Claude Code reads the business data to research each one.
- Keys stay in the `.env` file, on your computer. Only the public Supabase key goes into the page, and only if you turn the cloud on.

> **Putting the CRM online?** `index.html` carries every business inside it. Only publish it behind a login, as [step 12 of the guide](COMO_RODAR.md#passo-12-publicar-na-vercel-opcional) shows.

## Limits

- The screens are only in Brazilian Portuguese, and the CNPJ lookup only covers businesses in Brazil.
- Google charges per query after 1,000 a month. Twelve searches use 48 at most.
- The [Google Maps Platform terms](https://cloud.google.com/maps-platform/terms), section 3.2.3, forbid copying and storing business names, addresses and reviews, and the extractor saves that data on your computer. Read the terms before you use it.
- Checking whether a number is on WhatsApp depends on Evolution API, a server you install yourself. Without it, the CRM says "Ainda não verificado", not checked yet.
- Google's public ad lookup is incomplete in Brazil, so "Anuncia no Google" says "Não" for almost everyone.
- Without Supabase, conversations live in a single browser. With it, anyone who opens the page sees and changes everything: there is no login per person.
- The screens need a browser updated in 2024 or later. They are tested on Chromium, Firefox and Safari's engine, but not yet on an actual iPhone or Mac.

## Questions

<details>
<summary><b>Do I need to know how to code?</b></summary>

No. You paste one command, fill in four lines and talk to Claude Code. If something stops halfway, show it the error message.
</details>

<details>
<summary><b>How much does it cost?</b></summary>

The project is free. You pay for your Claude account and, past 1,000 queries a month, for Google. BrasilAPI and the Meta Ad Library are free, and Supabase has a free plan.
</details>

<details>
<summary><b>Does it work offline?</b></summary>

The CRM does: it opens, saves and downloads spreadsheets with no connection. Only the business search needs the internet. With Supabase on, whatever you change offline is sent once the connection is back.
</details>

<details>
<summary><b>I ran a new search. Do I lose my conversations?</b></summary>

No. The CRM recognizes each business by its Google Maps address, CNPJ, phone or name, even if its position in the list changes. A business that did not come up in the new search but already had a conversation stays in the CRM.
</details>

<details>
<summary><b>How do I move my conversations to another computer?</b></summary>

In the ⋯ menu, use **Salvar cópia de segurança**. On the other computer, open a CRM built from the same list and use **Abrir cópia de segurança**. To keep both in step all the time, turn on Supabase.
</details>

<details>
<summary><b>How do I open it on my phone?</b></summary>

The page needs an internet address, behind a login. [Step 12 of the guide](COMO_RODAR.md#passo-12-publicar-na-vercel-opcional) shows how to do it for free. Turn on [Supabase](supabase/README.md) as well, so the phone and the computer see the same conversations.
</details>

<details>
<summary><b>Windows says it cannot find Python.</b></summary>

If you have just installed it, close the terminal and open another one. If that does not help, install it again and, when the installer shows **Add python.exe to PATH**, tick it.
</details>

## For developers

Python for the processing and plain JavaScript on the screen, with no build step. The whole CRM is `template_crm.html`: `build_html_v2.py` puts the businesses inside it and writes `index.html`.

```text
extrator.py              businesses from Google Maps         prospects/*.csv
merge.py                 joins, removes repeats and filters  leads_bh_merged.csv
fase_a_cnpj.py           CNPJ from each website              cnpj_encontrados.json
fase_b_brasilapi.py      legal name, partners and size       cnpj_enriquecidos.json
gerar_lotes_v2.py        splits the work for five subagents  lotes_v2/
fase_d_wa_validar.py     checks WhatsApp (optional)          wa_validado.json
fase_e_anuncia_real.py   live ads on Meta                    anuncia_validado.json
consolidate_v2.py        joins everything and scores it      leads_final.json
fase_sync_supabase.py    sends it to the cloud (optional)
generate_outreach.py     message drafts (optional)           outreach_drafts.json
build_html_v2.py         builds the page                     index.html
```

Each phase runs on its own. The data path is in [arquitetura.md](arquitetura.md) and the step by step in [COMO_RODAR.md](COMO_RODAR.md), both in Portuguese. To keep each round in its own folder, set `PASTA_TRABALHO` in `.env`.

`python build_html_v2.py --demo` builds the example at `examples/index.html`, with no package to install and without reading `.env`.

### AI messages

Optional. For each business, the AI writes three drafts: direct, real hook and diagnostic. It only receives facts the research found and shows where each one came from. A checker written in code then blocks any text that promises results, carries a link, uses a term your campaign bans or cites a fact that does not exist. The CRM only takes to WhatsApp the draft you approved, and nothing is sent on its own.

```sh
cp outreach_campaign.example.json outreach_campaign.json   # make the campaign yours
python generate_outreach.py --dry-run                      # checks the files, no key and no cost
python generate_outreach.py --limit 10
python build_html_v2.py
```

| Provider | Key in `.env` | Default model | Line that changes the model |
|---|---|---|---|
| `openai` (default) | `OPENAI_API_KEY` | `gpt-5.6-luna` | `OPENAI_MODEL` |
| `xai` (Grok) | `XAI_API_KEY` | `grok-4.7` | `XAI_MODEL` |

`OUTREACH_PROVIDER=xai` switches the provider. The `--provider` and `--model` options apply to that run only. Businesses that have not changed since last time keep their draft, and `--force` redoes them.

### Incremental mode with Supabase

Optional. From the second round on, `fase_sync_supabase.py` compares the new list with the one in your account. It adds only the missing businesses, refreshes the Maps rating and ad count of the others, and never touches stages, notes or history. Everyone creates their own project, as [supabase/README.md](supabase/README.md) shows.

### Tests

```sh
python -m playwright install chromium firefox webkit   # once, to test the screens
python -m unittest discover -s tests                   # phases, generated page and screens on Chromium
node --test tests/crm.test.js tests/nuvem.test.js      # data and cloud, no browser
```

No test calls Google or uses any quota. With `NAVEGADOR=firefox` or `NAVEGADOR=webkit`, `python -m unittest tests.test_crm_navegador` repeats the screens on Firefox and on Safari's engine.

Want to improve something? Start with [CONTRIBUTING.md](CONTRIBUTING.md). Found a security problem? See [SECURITY.md](SECURITY.md).

## License and credits

Open source under the [MIT license](LICENSE): use it, change it, share it and charge for your service, keeping the copyright notice. The typefaces are Gabarito and Figtree, under the SIL Open Font License ([full notice](docs/LICENCAS-DE-TERCEIROS.md)).

Made by [Maurício Ribeiro](https://www.linkedin.com/in/maumarketingdigital/).

<!-- outros-projetos -->
## Other projects

All free and open source. The apps speak Portuguese.

<table>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/caneta-de-tela"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/caneta-de-tela/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/caneta-de-tela/main/docs/cover-light.png" alt="Caneta de tela: Draw, explain and copy anything on your screen."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/voz-local"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/voz-local/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/voz-local/main/docs/cover-light.png" alt="Voz Local: Speak. The text shows up where your cursor is."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/limites-das-ias"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/limites-das-ias/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/limites-das-ias/main/docs/cover-light.png" alt="Limites das IAs: How much is left on Claude, Codex and Antigravity."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/pagina-inteira"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/pagina-inteira/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/pagina-inteira/main/docs/cover-light.png" alt="Página Inteira: The whole page in one single image."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/dublador-ao-vivo"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/dublador-ao-vivo/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/dublador-ao-vivo/main/docs/cover-light.png" alt="Dublador ao Vivo: The video speaks English. You hear Portuguese."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/vigia-de-sites"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/vigia-de-sites/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/vigia-de-sites/main/docs/cover-light.png" alt="Vigia de Sites: Site down? You find out before your customers."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/kanban-atividades"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/kanban-atividades/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/kanban-atividades/main/docs/cover-light.png" alt="Kanban de atividades: Everything you need to do, on one single board."></picture></a></td>
<td width="50%"><a href="https://github.com/maauricioozy/negativacao-ia"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/negativacao-ia/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/negativacao-ia/main/docs/cover-light.png" alt="Negativação IA: Wasteful search terms leave your ads with your ok."></picture></a></td>
</tr>
<tr>
<td width="50%"><a href="https://github.com/maauricioozy/agent-skills-ptbr"><picture><source media="(prefers-color-scheme: dark)" srcset="https://raw.githubusercontent.com/maauricioozy/agent-skills-ptbr/main/docs/cover-dark.png"><img src="https://raw.githubusercontent.com/maauricioozy/agent-skills-ptbr/main/docs/cover-light.png" alt="Skills em português: Ready-made methods that help your agent work better."></picture></a></td>
</tr>
</table>
<!-- fim-outros-projetos -->
