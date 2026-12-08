#!/usr/bin/env python3
"""
build_html_v2.py
================

Gera o `index.html` final substituindo placeholders no `template_crm.html`:

    __LEADS_DATA__       -> JSON com leads_final.json embutido (sempre)
    __SUPABASE_URL__     -> SUPABASE_URL (do .env, vazio se ausente)
    __SUPABASE_ANON_KEY__-> SUPABASE_ANON_KEY (do .env, vazio se ausente)
    __AGENCIA__          -> AGENCIA (do .env, vazio se ausente)
    __SEGMENTO__         -> SEGMENTO (do .env, "geral" se ausente)

Quando todos os placeholders Supabase estão vazios, o CRM gerado opera
100% local via localStorage (modo standalone). Quando estão preenchidos,
o CRM sincroniza estado com a nuvem e habilita filtros incrementais
(Apenas não contactados, Novos nesta rodada, histórico de execuções).
"""

from __future__ import annotations

import argparse
import io
import json
import os
import sys
from pathlib import Path

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE = Path(__file__).parent
TEMPLATE = BASE / "template_crm.html"
LEADS_JSON = BASE / "leads_final.json"
OUTREACH_JSON = BASE / "outreach_drafts.json"
OUT = BASE / "index.html"


def merge_outreach(data: dict, outreach: dict | None) -> int:
    """Anexa rascunhos aos leads sem alterar os arquivos de origem."""
    if not outreach:
        return 0
    by_id = {item.get("lead_id"): item for item in outreach.get("leads", [])}
    merged = 0
    for lead in data.get("leads", []):
        item = by_id.get(lead.get("id"))
        if not item:
            continue
        lead["outreach_drafts"] = item.get("drafts", [])
        lead["outreach_context_hash"] = item.get("context_hash", "")
        lead["outreach_generated_at"] = item.get("generated_at", "")
        merged += 1
    return merged


def carregar_env() -> dict:
    """Carrega .env se existir; retorna dict vazio se ausente."""
    env_path = BASE / ".env"
    if not env_path.exists():
        return {}
    try:
        from dotenv import dotenv_values
        return {k: (v or "") for k, v in dotenv_values(env_path).items()}
    except ImportError:
        # fallback: parse manual rápido
        out = {}
        for line in env_path.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if not line or line.startswith("#") or "=" not in line:
                continue
            k, _, v = line.partition("=")
            out[k.strip()] = v.strip().strip('"').strip("'")
        return out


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
        outreach_path = BASE / outreach_path
    outreach = None
    if not demo and outreach_path.exists():
        with outreach_path.open("r", encoding="utf-8") as fh:
            outreach = json.load(fh)
    outreach_qtd = merge_outreach(data, outreach)

    supabase_url = env.get("SUPABASE_URL", "").strip()
    supabase_key = env.get("SUPABASE_ANON_KEY", "").strip()
    agencia = env.get("AGENCIA", "").strip()
    segmento = env.get("SEGMENTO", "geral").strip() or "geral"

    cloud_on = bool(supabase_url and supabase_key and agencia)

    leads_json = json.dumps(data, ensure_ascii=False, separators=(",", ":"))

    html = tpl
    html = html.replace("__LEADS_DATA__", leads_json)
    html = html.replace("__SUPABASE_URL__", supabase_url)
    html = html.replace("__SUPABASE_ANON_KEY__", supabase_key)
    html = html.replace("__AGENCIA__", agencia.replace("'", "\\'"))
    html = html.replace("__SEGMENTO__", segmento.replace("'", "\\'"))

    output.write_text(html, encoding="utf-8")
    kb = output.stat().st_size / 1024
    leads_qtd = len(data.get("leads", []))

    print(f"HTML gerado: {output}")
    print(f"Tamanho: {kb:.1f} KB")
    print(f"Leads embebidos: {leads_qtd}")
    print(f"Leads com rascunhos: {outreach_qtd}")
    print(f"Cloud mode: {'ativo (Supabase)' if cloud_on else 'desativado (localStorage)'}")
    if cloud_on:
        print(f"  Agência: {agencia}")
        print(f"  Segmento: {segmento}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
