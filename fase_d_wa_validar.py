#!/usr/bin/env python3
"""
Fase D (opcional): valida quais números dos 50 leads têm WhatsApp, via Evolution API.
Usa EVOLUTION_API_URL, EVOLUTION_API_KEY e EVOLUTION_INSTANCE do .env.
Output: wa_validado.json
"""
import csv, json, os, sys, io, re
import requests

from pasta_trabalho import configuracao, pasta_trabalho

if sys.platform == "win32":
    sys.stdout = io.TextIOWrapper(sys.stdout.buffer, encoding="utf-8", errors="replace")

BASE = pasta_trabalho()
CSV_IN = os.path.join(BASE, "leads_bh_merged.csv")
OUT = os.path.join(BASE, "wa_validado.json")

API_URL = configuracao("EVOLUTION_API_URL").rstrip("/")
API_KEY = configuracao("EVOLUTION_API_KEY")
INSTANCIA = configuracao("EVOLUTION_INSTANCE")

if not (API_URL and API_KEY and INSTANCIA):
    print("Evolution API não configurada. Esta fase é opcional: nenhum número foi validado.")
    print("Para usar, preencha EVOLUTION_API_URL, EVOLUTION_API_KEY e EVOLUTION_INSTANCE no .env.")
    sys.exit(0)

# Extrai numeros E.164 unicos dos 50 leads
numeros = []
seen = set()
with open(CSV_IN, "r", encoding="utf-8-sig") as fh:
    for i, row in enumerate(csv.DictReader(fh), 1):
        if i > 50: break
        wa = re.sub(r"\D", "", row.get("whatsapp") or "")
        if wa and wa not in seen:
            seen.add(wa)
            numeros.append({"id": i, "nome": row["nome"], "numero": wa})

print(f"Validando {len(numeros)} números via Evolution API...")

try:
    r = requests.post(
        f"{API_URL}/chat/whatsappNumbers/{INSTANCIA}",
        headers={"apikey": API_KEY},
        json={"numbers": [n["numero"] for n in numeros]},
        timeout=60,
    )
    if not r.ok:
        raise ValueError(f"HTTP {r.status_code}: {r.text[:300]}")
    resp = r.json()
except (requests.RequestException, ValueError) as e:
    print(f"ERRO na Evolution API: {e}")
    sys.exit(1)

# Map resposta por numero
resp_by_num = {item["number"]: item for item in resp}

# Cruza com leads
resultado = []
for n in numeros:
    r = resp_by_num.get(n["numero"], {})
    exists = r.get("exists", False)
    resultado.append({
        "id": n["id"],
        "nome": n["nome"],
        "numero": n["numero"],
        "wa_ativo": exists,
        "wa_jid": r.get("jid"),
        "wa_name": r.get("name") or None,
    })

# Stats
ativos = sum(1 for r in resultado if r["wa_ativo"])
print(f"\n==========")
print(f"WhatsApp ATIVO: {ativos}/{len(resultado)}")
print(f"WhatsApp INATIVO: {len(resultado) - ativos}")

# Lista os ATIVOS
print("\nAtivos:")
for r in resultado:
    if r["wa_ativo"]:
        name = f' | "{r["wa_name"]}"' if r["wa_name"] else ""
        print(f"  [OK] {r['nome'][:45]:45s} | {r['numero']}{name}")

# Lista os INATIVOS
print("\nInativos (sem WA):")
for r in resultado:
    if not r["wa_ativo"]:
        print(f"  [--] {r['nome'][:45]:45s} | {r['numero']}")

with open(OUT, "w", encoding="utf-8") as fh:
    json.dump(resultado, fh, ensure_ascii=False, indent=2)
print(f"\nSalvo: {OUT}")
