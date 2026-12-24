# Como contribuir

Obrigado por querer melhorar o projeto. Vale relato de defeito, ideia, correção de texto e código.

## Antes de abrir um pull request

1. Para mudança grande, abra uma issue antes, para combinarmos o caminho. Correção pequena pode ir direto.
2. Escreva em português com todos os acentos, em frases curtas, sem travessão e sem emoji. Os guias são lidos por quem nunca abriu um terminal: explique o termo técnico na primeira vez que ele aparecer.
3. Nenhum dado de empresa real entra no projeto. O `.gitignore` cobre `.env`, `leads_final.json`, `prospects/`, `lotes/` e `index.html`, mas confira antes de enviar. Exemplos e testes usam empresas inventadas.
4. Se a mudança aparece para quem usa, conte em uma linha no `CHANGELOG.md`.

## Preparar o computador

No Windows:

```powershell
git clone https://github.com/maauricioozy/invictus-prospect-template
cd invictus-prospect-template
powershell -ExecutionPolicy Bypass -File .\setup.ps1
Set-ExecutionPolicy -Scope Process Bypass -Force; .\.venv\Scripts\Activate.ps1
```

No Mac e no Linux:

```bash
git clone https://github.com/maauricioozy/invictus-prospect-template
cd invictus-prospect-template
bash setup.sh
source .venv/bin/activate
```

O instalador cria o `.env`. Para mexer só no CRM, não precisa preencher nada: `python build_html_v2.py --demo` monta o exemplo em `examples/index.html`.

## Testes

```bash
python -m playwright install chromium firefox webkit
python -m unittest discover -s tests
node scripts/check_template_js.js
node --test tests/crm.test.js tests/nuvem.test.js
```

| Arquivo | O que prova |
|---|---|
| `tests/test_extrator.py`, `test_pipeline_local.py`, `test_build.py` | as fases em Python, com Google, Meta e WhatsApp simulados |
| `tests/test_instalacao.py` | os instaladores abrem no Windows, no Mac e no Linux |
| `tests/crm.test.js`, `tests/nuvem.test.js` | os dados do CRM: gravar, desfazer, reconhecer empresas, juntar abas e nuvem |
| `tests/test_crm_navegador.py` | as telas de verdade, de 375 a 1.600 pixels, sem internet e com a nuvem simulada |

Consertou um defeito? Inclua um teste que falhe sem o conserto. Nenhum teste chama o Google nem gasta cota. Para uma rodada real, use poucas buscas com `--sem-variacoes`: cada uma gasta uma consulta só.

## Python

- Python 3.10 ou mais novo. O GitHub roda o `flake8` em cada pull request.
- Rodar de novo não pode estragar o que já existe. O que altera algo fora do computador, como o Supabase, precisa de `--dry-run`.
- Mensagem de erro diz o que faltou e como resolver.

## CRM

- Mude o `template_crm.html`, nunca o `index.html`, que é gerado.
- JavaScript puro, sem framework, sem biblioteca e sem nada buscado na internet. A página precisa abrir com dois cliques e sem conexão.
- As cores e as medidas ficam em variáveis no começo do CSS, uma vez para o tema claro e outra para o escuro. A tela é neutra, e a cor vem das lojas.
- Texto de empresa sempre passa pelo `html` do primeiro bloco, que impede que um nome vire código.
- Toda mudança nos dados passa por `mexer()`. É o que garante a gravação, o desfazer e a junção entre abas e aparelhos.
- Confira em 375, 768, 1.024 e 1.600 pixels, nos dois temas e com o CRM vazio.

O funcionamento por dentro está em [arquitetura.md](arquitetura.md).

## Banco de dados

O `supabase/schema.sql` serve para quem começa agora e para quem já tem o banco. Coluna nova entra nos dois lugares: na criação da tabela e em um `ALTER TABLE ... ADD COLUMN IF NOT EXISTS`.

## Ideias abertas

- Conferir os anúncios no Google pelo navegador, já que a consulta pública é incompleta no Brasil.
- Mudar a etapa de várias empresas de uma vez, na Lista.
- Incluir empresas à mão ou por planilha, além das que vêm do Google Maps.
- Entrada direta em outros CRMs, além da planilha.
- Telas em inglês e em espanhol.

## Filosofia

Este projeto não vai virar serviço pago. Cada pessoa usa as próprias contas, porque o objetivo é ensinar o método e dar autonomia, sem criar dependência. Mantenha esse espírito nas contribuições.
