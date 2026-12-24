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


class LeituraPelaMetade(SystemExit):
    """A nuvem parou de responder no meio da lista. Quem chamou não segue com o que veio."""


def ler_leads(url: str, chave: str, agencia: str, colunas: str = "*") -> list[dict]:
    """Todas as empresas da agência no Supabase. Ou vem a lista inteira, ou o programa para.

    O Supabase entrega no máximo 1.000 linhas por pedido, e cada projeto pode ter um teto menor. Por isso a leitura
    só acaba quando uma página vem vazia. Cada página começa depois do último id lido: uma empresa que entra ou sai
    no meio não faz outra ser pulada.
    """
    try:
        import requests
    except ImportError:
        print("[erro] requests não instalado. Rode: pip install requests")
        sys.exit(1)

    leads: list[dict] = []
    busca = {"agencia": f"eq.{agencia}", "select": colunas, "order": "id", "limit": 1000}
    while True:
        try:
            resp = requests.get(f"{url}/rest/v1/leads", headers=cabecalhos_supabase(chave), params=busca, timeout=60)
            pagina = resp.json() if resp.status_code == 200 else None
        except requests.RequestException as exc:  # sem conexão, demora, resposta cortada ou que não é JSON
            erro = f"A nuvem não respondeu por inteiro ({type(exc).__name__}). Confira a internet e o SUPABASE_URL do .env."
            break
        if not isinstance(pagina, list):
            erro = f"HTTP {resp.status_code} ao buscar as empresas na nuvem: {resp.text[:200]}"
            break
        if not pagina:
            return leads
        leads += pagina
        busca["id"] = f"gt.{pagina[-1]['id']}"

    print(f"[erro] {erro}")
    if not leads:
        sys.exit(1)
    print(f"       A leitura parou depois de {len(leads)} empresas. Nada foi gravado. Rode de novo.")
    raise LeituraPelaMetade(1)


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
