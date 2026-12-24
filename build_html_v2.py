#!/usr/bin/env python3
"""
build_html_v2.py
================

Gera o `index.html` final substituindo placeholders no `template_crm.html`:

    __LEADS_DATA__       -> JSON com leads_final.json embutido (sempre)
    __SUPABASE_URL__     -> SUPABASE_URL (do .env, vazio se ausente)
    __SUPABASE_ANON_KEY__-> SUPABASE_ANON_KEY (do .env, vazio se ausente)
    __AGENCIA__          -> AGENCIA (do .env, vazio se ausente)
    __SEGMENTO__         -> SEGMENTO (do .env, vazio se ausente)
    __CIDADE__           -> CIDADE (do .env, vazio se ausente)
    __DESCRICAO__        -> resumo com o segmento e a cidade, para a prévia do link

Sem SUPABASE_URL, SUPABASE_ANON_KEY e AGENCIA, os três juntos, o CRM guarda
o andamento só no navegador (localStorage) e a página não leva endereço nem
chave. Com os três, ele também sincroniza com a nuvem e ganha dois filtros
(Não contactados, Da última busca) e a lista das buscas já feitas.
"""

from __future__ import annotations

import argparse
import io
import json
import os
import re
import sys
from html import escape
from pathlib import Path

from pasta_trabalho import carregar_env, pasta_trabalho

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE = Path(__file__).parent
TRABALHO = pasta_trabalho()
TEMPLATE = BASE / "template_crm.html"
LEADS_JSON = TRABALHO / "leads_final.json"
OUTREACH_JSON = TRABALHO / "outreach_drafts.json"
OUT = TRABALHO / "index.html"


def merge_outreach(data: dict, outreach: dict | None) -> int:
    """Anexa rascunhos aos leads sem alterar os arquivos de origem.

    Os números recomeçam do 1 a cada busca. Por isso o nome precisa vir e bater:
    um rascunho antigo não pode parar na empresa que hoje tem o número dele.
    """
    if not outreach:
        return 0
    by_id = {item.get("lead_id"): item for item in outreach.get("leads", [])}
    merged = 0
    for lead in data.get("leads", []):
        item = by_id.get(lead.get("id"))
        if not item or not item.get("lead_name") or item["lead_name"] != lead.get("nome"):
            continue
        lead["outreach_drafts"] = item.get("drafts", [])
        lead["outreach_context_hash"] = item.get("context_hash", "")
        lead["outreach_generated_at"] = item.get("generated_at", "")
        merged += 1
    return merged


def dados_da_nuvem(env: dict[str, str]) -> tuple[str, str]:
    """Endereço e chave do Supabase. Se faltar um dos três dados, a página não leva nenhum."""
    url, chave, agencia = (env.get(nome, "").strip() for nome in ("SUPABASE_URL", "SUPABASE_ANON_KEY", "AGENCIA"))
    completo = re.match(r"https?://[^\s/]", url) and len(chave) > 20 and agencia
    return (url, chave) if completo else ("", "")


def dados_js(data: dict) -> str:
    """Prepara os dados para dentro do <script>: sem o sinal de menor, nenhum texto fecha a tag."""
    return json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("<", "\\u003c")


def texto_js(valor: str) -> str:
    """Prepara um texto do .env para ficar entre aspas simples no JavaScript."""
    trocas = {"\\": "\\\\", "'": "\\'", "<": "\\u003c", "\n": "\\n", "\r": ""}
    return "".join(trocas.get(letra, letra) for letra in valor)


def preencher(modelo: str, valores: dict[str, str]) -> str:
    """Troca os campos numa passada só, para um texto de empresa nunca ser lido como campo."""
    return re.sub("|".join(map(re.escape, valores)), lambda campo: valores[campo.group()], modelo)


def main() -> int:
    parser = argparse.ArgumentParser(description="Gera o CRM estático.")
    parser.add_argument("--demo", action="store_true", help="Usa apenas os dados fictícios em examples")
    demo = parser.parse_args().demo
    leads_path = BASE / "examples/leads_demo.json" if demo else LEADS_JSON
    output = BASE / "examples/index.html" if demo else OUT
    if not TEMPLATE.exists():
        print(f"[erro] template não encontrado: {TEMPLATE}")
        return 1
    if not leads_path.exists():
        print(f"[erro] arquivo de leads não encontrado: {leads_path}")
        return 1

    tpl = TEMPLATE.read_text(encoding="utf-8")
    with leads_path.open("r", encoding="utf-8") as fh:
        data = json.load(fh)

    env = {} if demo else carregar_env()
    outreach_path = Path(env.get("OUTREACH_DRAFTS") or os.getenv("OUTREACH_DRAFTS") or OUTREACH_JSON)
    if not outreach_path.is_absolute():
        outreach_path = TRABALHO / outreach_path
    outreach = None
    if not demo and outreach_path.exists():
        with outreach_path.open("r", encoding="utf-8") as fh:
            outreach = json.load(fh)
    outreach_qtd = merge_outreach(data, outreach)

    supabase_url, supabase_key = dados_da_nuvem(env)
    agencia = env.get("AGENCIA", "").strip()
    segmento = env.get("SEGMENTO", "").strip()
    cidade = env.get("CIDADE", "").strip()
    recorte = " em ".join(filter(None, (segmento, cidade)))
    descricao = "CRM interno de prospecção" + (f": {recorte}" if recorte else "")

    html = preencher(tpl, {
        "__LEADS_DATA__": dados_js(data),
        "__SUPABASE_URL__": texto_js(supabase_url),
        "__SUPABASE_ANON_KEY__": texto_js(supabase_key),
        "__AGENCIA__": texto_js(agencia),
        "__SEGMENTO__": texto_js(segmento),
        "__CIDADE__": texto_js(cidade),
        "__DESCRICAO__": escape(descricao),
    })

    output.write_text(html, encoding="utf-8")
    kb = output.stat().st_size / 1024
    leads_qtd = len(data.get("leads", []))

    print(f"HTML gerado: {output}")
    print(f"Tamanho: {kb:.1f} KB")
    print(f"Leads embebidos: {leads_qtd}")
    print(f"Leads com rascunhos: {outreach_qtd}")
    fora = len(outreach.get("leads", [])) - outreach_qtd if outreach else 0
    if fora > 0:
        print(f"  Rascunhos de fora: {fora}. A lista mudou depois deles. Para gerar de novo: python generate_outreach.py")
    print(f"Cloud mode: {'ativo (Supabase)' if supabase_url else 'desativado (localStorage)'}")
    if not supabase_url and env.get("SUPABASE_URL", "").strip():
        print("  Para ligar, o .env precisa de SUPABASE_URL, SUPABASE_ANON_KEY e AGENCIA.")
    if supabase_url:
        print(f"  Agência: {agencia}")
        print(f"  Segmento: {segmento or 'geral'}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
