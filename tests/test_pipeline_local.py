"""Roda as fases em uma pasta limpa, com empresas fictícias e serviços simulados.

Nenhuma chamada sai do computador: os sites e a Evolution API são servidores
locais; a BrasilAPI e o Playwright são substituídos dentro de cada processo.
"""

from __future__ import annotations

import csv
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import threading
import unittest
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

RAIZ = Path(__file__).resolve().parents[1]

# Dígitos verificadores inválidos de propósito: nenhum dos dois CNPJs existe.
CNPJ_AURORA = "12345678000100"
CNPJ_HORIZONTE = "98765432000100"
WA_AURORA, WA_HORIZONTE, WA_SERRA = "5531000000001", "5531000000002", "5531000000003"

VARIAVEIS_DO_PROJETO = (
    "PASTA_TRABALHO", "EVOLUTION_API_URL", "EVOLUTION_API_KEY", "EVOLUTION_INSTANCE",
    "OUTREACH_DRAFTS", "SUPABASE_URL", "SUPABASE_ANON_KEY", "AGENCIA", "SEGMENTO",
)

BRASILAPI_SIMULADA = """
import requests, time

class Resposta:
    status_code = 200
    def json(self):
        return {"razao_social": "EMPRESA FICTICIA LTDA", "data_inicio_atividade": "2015-03-10",
                "qsa": [{"nome_socio": "ANA EXEMPLO", "qualificacao_socio": "Administradora"}]}

def get(url, **kwargs):
    assert url.startswith("https://brasilapi.com.br/api/cnpj/v1/"), url
    return Resposta()

requests.get = get
time.sleep = lambda segundos: None
"""

PLAYWRIGHT_SIMULADO = """
import sys, time, types

class Pagina:
    def goto(self, url, **kwargs):
        self.url = url
    def wait_for_timeout(self, ms):
        pass
    def content(self):
        if "facebook.com/ads/library" not in self.url:
            return "<p>No results</p>"
        return "<p>~2 resultados</p>" if "Aurora" in self.url else "<p>Nenhum anúncio</p>"

class Navegador:
    def new_context(self, **kwargs):
        return self
    def add_init_script(self, script):
        pass
    def new_page(self):
        return Pagina()
    def close(self):
        pass

class Playwright:
    def __enter__(self):
        self.chromium = self
        return self
    def __exit__(self, *erro):
        return False
    def launch(self, **kwargs):
        return Navegador()

modulo = types.ModuleType("playwright.sync_api")
modulo.sync_playwright = Playwright
sys.modules["playwright"] = types.ModuleType("playwright")
sys.modules["playwright.sync_api"] = modulo
time.sleep = lambda segundos: None
"""


class ServicoLocal(BaseHTTPRequestHandler):
    """Site de empresa (GET) ou Evolution API (POST), conforme o servidor que o usa."""

    def do_GET(self):
        pagina = self.server.paginas.get(self.path)
        self.responder(200 if pagina else 404, "text/html; charset=utf-8", pagina or "")

    def do_POST(self):
        corpo = json.loads(self.rfile.read(int(self.headers["Content-Length"])))
        self.server.pedidos.append((self.path, self.headers.get("apikey"), corpo))
        if self.headers.get("apikey") != "teste":
            self.responder(401, "application/json", '{"message": "Unauthorized"}')
            return
        resposta = [{"number": n, "exists": n == WA_AURORA, "jid": f"{n}@s.whatsapp.net"} for n in corpo["numbers"]]
        self.responder(200, "application/json", json.dumps(resposta))

    def responder(self, status, tipo, corpo):
        dados = corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", tipo)
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def log_message(self, *args):
        pass


class PipelineLocalTests(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        base = Path(temporaria.name).resolve()
        # Espaço, colchetes e "_agente" no caminho já atrapalharam a busca dos CSVs.
        self.projeto = base / "meu projeto_agente [1]"
        self.projeto.mkdir()
        for arquivo in [*RAIZ.glob("*.py"), RAIZ / "template_crm.html"]:
            shutil.copy(arquivo, self.projeto)
        # Os scripts rodam a partir de outra pasta: nada pode depender de onde o terminal está.
        self.outra_pasta = base / "terminal"
        self.outra_pasta.mkdir()

    def servidor(self, paginas=None):
        servidor = ThreadingHTTPServer(("127.0.0.1", 0), ServicoLocal)
        servidor.paginas, servidor.pedidos = paginas or {}, []
        threading.Thread(target=servidor.serve_forever, daemon=True).start()
        self.addCleanup(servidor.server_close)
        self.addCleanup(servidor.shutdown)
        servidor.url = f"http://127.0.0.1:{servidor.server_port}"
        return servidor

    def rodar(self, script, *, simulado="", codigo=0, **variaveis):
        ambiente = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}
        ambiente.update(PYTHONUTF8="1", NO_PROXY="*", **variaveis)
        alvo = str(self.projeto / script)
        comando = [sys.executable, alvo]
        if simulado:
            comando = [sys.executable, "-c", (
                f"{simulado}\nimport runpy\nsys = __import__('sys')\n"
                f"sys.argv = [{alvo!r}]\nsys.path.insert(0, {str(self.projeto)!r})\n"
                f"runpy.run_path({alvo!r}, run_name='__main__')\n"
            )]
        r = subprocess.run(comando, cwd=self.outra_pasta, env=ambiente, capture_output=True,
                           text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, codigo, f"{script}\n{r.stdout}\n{r.stderr}")
        return r.stdout

    def gravar_csvs(self, pasta, site_aurora="", site_horizonte=""):
        def empresa(nome, whatsapp, score, **outros):
            return {"nome": nome, "telefone": "", "whatsapp": whatsapp, "celular": "Sim", "site": "",
                    "endereco": "Rua das Flores, 10 - Centro - Belo Horizonte - MG", "categoria": "Certificadora",
                    "score": score, "nrl": "3", "avaliacoes": "12", "nota": "4.8", "recencia_dias": "20",
                    "fotos": "5", "maps": "", "whatsapp_status": "provavel", **outros}

        aurora = empresa("Aurora Certificado Digital", WA_AURORA, "90", site=site_aurora)
        rodadas = {
            "2026-04-22_certificado_digital.csv": [
                empresa("Serra Certificação Digital", WA_SERRA, "70"),
                aurora,
                empresa("Prefeitura Digital", "5531000000004", "99"),
            ],
            "2026-04-22_ecnpj.csv": [
                aurora,
                empresa("Horizonte Digital", WA_HORIZONTE, "80", site=site_horizonte),
                empresa("Litoral Digital", "5531000000005", "95", endereco="Avenida Um, 1 - Santos - SP"),
            ],
        }
        pasta.mkdir(parents=True)
        for nome, linhas in rodadas.items():
            with (pasta / nome).open("w", encoding="utf-8-sig", newline="") as fh:
                writer = csv.DictWriter(fh, fieldnames=list(linhas[0]))
                writer.writeheader()
                writer.writerows(linhas)

    def rodada_completa(self, pasta):
        """Executa as fases na ordem do COMO_RODAR.md e confere o que cada uma grava em `pasta`."""
        def ler(nome):
            return json.loads((pasta / nome).read_text(encoding="utf-8"))

        aurora = self.servidor({"/": f"<footer>CNPJ {CNPJ_AURORA}</footer>"})
        horizonte = self.servidor({"/": "<p>Bem-vindo</p>", "/contato": f"<p>CNPJ {CNPJ_HORIZONTE}</p>"})
        evolution = self.servidor()
        self.gravar_csvs(pasta / "prospects", aurora.url, horizonte.url)

        self.rodar("merge.py")
        with (pasta / "leads_bh_merged.csv").open(encoding="utf-8-sig", newline="") as fh:
            nomes = [linha["nome"] for linha in csv.DictReader(fh)]
        self.assertEqual(nomes, ["Aurora Certificado Digital", "Horizonte Digital", "Serra Certificação Digital"])

        self.rodar("fase_a_cnpj.py")
        cnpjs = [re.sub(r"\D", "", item["cnpj"] or "") for item in ler("cnpj_encontrados.json")]
        self.assertEqual(cnpjs, [CNPJ_AURORA, CNPJ_HORIZONTE, ""])

        self.rodar("fase_b_brasilapi.py", simulado=BRASILAPI_SIMULADA)
        self.assertEqual([item["id"] for item in ler("cnpj_enriquecidos.json")], [1, 2])

        self.rodar("gerar_lotes_v2.py")
        lote = ler("lotes_v2/lote_v2_1.json")
        self.assertEqual([item["socios_cnpj"] for item in lote], [["ANA EXEMPLO"], ["ANA EXEMPLO"], []])
        # Faz o papel do subagente da Fase 05.
        (pasta / "lotes_v2/enriched_v2_1.json").write_text(
            json.dumps([{"id": 3, "rapport_humano": ["Atende o bairro"]}]), encoding="utf-8")

        self.rodar("fase_d_wa_validar.py", EVOLUTION_API_URL=evolution.url + "/",
                   EVOLUTION_API_KEY="teste", EVOLUTION_INSTANCE="minha instancia")
        self.assertEqual(evolution.pedidos, [
            ("/chat/whatsappNumbers/minha%20instancia", "teste", {"numbers": [WA_AURORA, WA_HORIZONTE, WA_SERRA]}),
        ])
        self.assertEqual([item["wa_ativo"] for item in ler("wa_validado.json")], [True, False, False])

        # A Fase 07 vem antes da consolidação, então não pode depender do leads_final.json.
        self.assertFalse((pasta / "leads_final.json").exists())
        self.rodar("fase_e_anuncia_real.py", simulado=PLAYWRIGHT_SIMULADO)
        self.assertEqual([item["anuncia_meta"] for item in ler("anuncia_validado.json")], ["sim", "nao", "nao"])

        self.rodar("consolidate_v2.py")
        leads = {lead["id"]: lead for lead in ler("leads_final.json")["leads"]}
        self.assertEqual(leads[1]["razao_social"], "EMPRESA FICTICIA LTDA")
        self.assertEqual((leads[1]["whatsapp_ativo"], leads[1]["meta_ads_count"]), (True, 2))
        self.assertEqual(leads[3]["rapport_humano"], ["Atende o bairro"])

        self.rodar("build_html_v2.py")
        self.assertIn("Aurora Certificado Digital", (pasta / "index.html").read_text(encoding="utf-8"))

    def test_rodada_na_pasta_do_projeto(self):
        shutil.copy(RAIZ / ".env.example", self.projeto / ".env")
        self.rodada_completa(self.projeto)

    def test_rodada_em_outra_pasta_pelo_env(self):
        (self.projeto / ".env").write_text("PASTA_TRABALHO=rodadas/recife\n", encoding="utf-8")
        antes = {item.name for item in self.projeto.iterdir()}
        self.rodada_completa(self.projeto / "rodadas/recife")
        depois = {item.name for item in self.projeto.iterdir()} - {"__pycache__"}
        self.assertEqual(depois - antes, {"rodadas"})

    def test_variavel_de_ambiente_prevalece_sobre_o_env(self):
        (self.projeto / ".env").write_text("PASTA_TRABALHO=ignorada\n", encoding="utf-8")
        escolhida = self.outra_pasta / "escolhida"
        self.gravar_csvs(escolhida / "prospects")
        self.rodar("merge.py", PASTA_TRABALHO=str(escolhida))
        self.assertTrue((escolhida / "leads_bh_merged.csv").exists())
        self.assertFalse((self.projeto / "ignorada").exists())

    def test_crm_leva_o_nome_da_agencia_e_nenhuma_marca_fixa(self):
        (self.projeto / "leads_final.json").write_text('{"leads": []}', encoding="utf-8")
        (self.projeto / ".env").write_text("AGENCIA=\"Caixa d'Água & Filhos\"\n", encoding="utf-8")
        self.rodar("build_html_v2.py")
        html = (self.projeto / "index.html").read_text(encoding="utf-8")
        self.assertIn(r"agencia: 'Caixa d\'Água & Filhos'", html)
        self.assertIn("<title>Prospecção</title>", html)
        self.assertIn('id="marca-nome"></span>', html)

    def test_merge_sem_csv_diz_onde_procurou(self):
        saida = self.rodar("merge.py", codigo=1)
        self.assertIn(str(self.projeto / "prospects"), saida)

    def test_whatsapp_sem_configuracao_nao_grava_nada(self):
        saida = self.rodar("fase_d_wa_validar.py")
        self.assertIn("não configurada", saida)
        self.assertFalse((self.projeto / "wa_validado.json").exists())

    def test_whatsapp_com_chave_recusada_mostra_o_motivo(self):
        evolution = self.servidor()
        self.gravar_csvs(self.projeto / "prospects")
        self.rodar("merge.py")
        saida = self.rodar("fase_d_wa_validar.py", codigo=1, EVOLUTION_API_URL=evolution.url,
                           EVOLUTION_API_KEY="outra", EVOLUTION_INSTANCE="principal")
        self.assertIn("HTTP 401", saida)
        self.assertFalse((self.projeto / "wa_validado.json").exists())


class SemCaminhoFixoTests(unittest.TestCase):
    def test_nenhum_arquivo_aponta_para_a_maquina_de_alguem(self):
        caminho_do_windows = re.compile(r"\b[A-Za-z]:\\\w")
        arquivos = [*RAIZ.glob("*.py"), *RAIZ.glob("outreach/*.py"), *RAIZ.glob("tests/*.py"),
                    *RAIZ.glob("*.md"), RAIZ / ".env.example"]
        achados = [f"{arquivo.name}:{numero}" for arquivo in arquivos
                   for numero, linha in enumerate(arquivo.read_text(encoding="utf-8").splitlines(), 1)
                   if caminho_do_windows.search(linha)]
        self.assertEqual(achados, [])


if __name__ == "__main__":
    unittest.main()
