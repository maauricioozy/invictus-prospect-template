#!/usr/bin/env bash
# Prepara o projeto no Mac e no Linux: ambiente do Python, dependências, navegador sem janela e o arquivo .env.
# Rode uma vez, no terminal aberto dentro da pasta do projeto:
#
#     bash setup.sh
#
set -euo pipefail
cd "$(dirname "$0")"

parar() { printf '\n[erro] %s\n' "$1" >&2; exit 1; }
passo() { echo "[...] $1"; shift; "$@" || parar "Este passo não terminou. Veja a mensagem acima, resolva e rode de novo."; }

command -v python3 >/dev/null 2>&1 || parar "Não encontrei o Python. Baixe em https://www.python.org/downloads/"
versao=$(python3 -c 'import sys; print("%d.%d" % sys.version_info[:2])')
python3 -c 'import sys; sys.exit(sys.version_info < (3, 10))' ||
  parar "Este projeto pede o Python 3.10 ou mais novo, e aqui está o $versao. Baixe em https://www.python.org/downloads/"
echo "[ok] Python $versao"

do_projeto=.venv/bin/python
if ! "$do_projeto" -m pip --version >/dev/null 2>&1; then
  passo "Criando o ambiente do Python na pasta .venv" python3 -m venv --clear .venv
fi
passo "Atualizando o pip" "$do_projeto" -m pip install --quiet --disable-pip-version-check --upgrade pip
passo "Instalando as dependências" "$do_projeto" -m pip install --quiet -r requirements.txt
passo "Baixando o navegador sem janela que confere os anúncios" "$do_projeto" -m playwright install --only-shell chromium

if [ -f .env ]; then
  echo "[ok] O seu .env continua como estava"
else
  cp .env.example .env
  echo "[ok] Arquivo .env criado"
fi

cat <<'FIM'

Tudo pronto. Agora:

  1. Abra o .env em um editor de texto
     e preencha GOOGLE_PLACES_API_KEY, AGENCIA, SEGMENTO e CIDADE.
  2. Nesta mesma pasta, abra o Claude Code com  claude
  3. Escreva para ele: Leia o PROMPT.md e siga as fases.

Para ver antes o CRM de exemplo, com empresas inventadas:
  .venv/bin/python build_html_v2.py --demo
  e abra o arquivo examples/index.html

FIM
