"""Configuração e pasta de trabalho, usadas por todas as fases.

Os dados de cada rodada (CSVs, JSONs e index.html) ficam na pasta do projeto.
Para guardá-los em outro lugar, ou separar uma rodada da outra, defina
PASTA_TRABALHO no .env. O template e o próprio .env continuam na raiz.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

RAIZ = Path(__file__).resolve().parent


def carregar_env() -> dict[str, str]:
    """Carrega .env se existir; retorna dict vazio se ausente."""
    env_path = RAIZ / ".env"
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


def configuracao(nome: str) -> str:
    """Valor de uma variável. A do ambiente prevalece sobre a do .env."""
    valor = os.environ.get(nome)
    if valor is None:
        valor = carregar_env().get(nome, "")
    return valor.strip()


def cabecalhos_supabase(chave: str) -> dict[str, str]:
    """Cabeçalhos de um pedido ao Supabase, com a chave nova ou com a antiga."""
    cabecalhos = {"apikey": chave, "Content-Type": "application/json", "Prefer": "return=representation"}
    if chave.startswith("eyJ"):  # só as antigas (anon e service_role) valem também neste
        cabecalhos["Authorization"] = f"Bearer {chave}"
    return cabecalhos


def pasta_trabalho() -> Path:
    """Pasta dos dados da rodada, criada se ainda não existir."""
    # Caminho relativo parte da raiz do projeto; vazio é a própria raiz.
    pasta = RAIZ / Path(configuracao("PASTA_TRABALHO")).expanduser()
    try:
        pasta.mkdir(parents=True, exist_ok=True)
    except OSError as exc:
        print(f"[erro] não foi possível usar a pasta de trabalho {pasta}: {exc}")
        print("       Confira PASTA_TRABALHO no .env.")
        sys.exit(1)
    return pasta
