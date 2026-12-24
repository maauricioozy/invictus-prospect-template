"""Roda as fases em uma pasta limpa, com empresas fictícias e serviços simulados.

Nenhuma chamada sai do computador: os sites e a Evolution API são servidores
locais; o Google, a BrasilAPI e o Playwright são substituídos dentro de cada
processo.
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

from pasta_trabalho import cabecalhos_supabase

RAIZ = Path(__file__).resolve().parents[1]

# Dígitos verificadores inválidos de propósito: nenhum dos dois CNPJs existe.
CNPJ_AURORA = "12345678000100"
CNPJ_HORIZONTE = "98765432000100"
WA_AURORA, WA_HORIZONTE, WA_SERRA = "5531900000001", "5531900000002", "5531900000003"

VARIAVEIS_DO_PROJETO = (
    "PASTA_TRABALHO", "GOOGLE_PLACES_API_KEY", "EVOLUTION_API_URL", "EVOLUTION_API_KEY", "EVOLUTION_INSTANCE",
    "OUTREACH_DRAFTS", "SUPABASE_URL", "SUPABASE_ANON_KEY", "AGENCIA", "SEGMENTO", "CIDADE",
)

GOOGLE_SIMULADO = """
import json as leitor, requests

RESPOSTAS = leitor.loads({respostas!r})

def post(url, headers, json, timeout):
    assert url == "https://places.googleapis.com/v1/places:searchText", url
    assert headers["X-Goog-Api-Key"] == "teste"
    resposta = requests.Response()
    resposta.status_code = 200
    resposta._content = leitor.dumps({{"places": RESPOSTAS[json["textQuery"]]}}).encode()
    return resposta

requests.post = post
"""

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

    def rodar(self, script, *argumentos, simulado="", codigo=0, **variaveis):
        ambiente = {k: v for k, v in os.environ.items() if k not in VARIAVEIS_DO_PROJETO}
        ambiente.update(PYTHONUTF8="1", NO_PROXY="*", **variaveis)
        alvo = str(self.projeto / script)
        comando = [sys.executable, alvo, *argumentos]
        if simulado:
            comando = [sys.executable, "-c", (
                f"{simulado}\nimport runpy\nsys = __import__('sys')\n"
                f"sys.argv = {[alvo, *argumentos]!r}\nsys.path.insert(0, {str(self.projeto)!r})\n"
                f"runpy.run_path({alvo!r}, run_name='__main__')\n"
            )]
        r = subprocess.run(comando, cwd=self.outra_pasta, env=ambiente, capture_output=True,
                           text=True, encoding="utf-8", timeout=60)
        self.assertEqual(r.returncode, codigo, f"{script}\n{r.stdout}\n{r.stderr}")
        return r.stdout

    def extrair(self, site_aurora="", site_horizonte="", **variaveis):
        """Fase 01: duas buscas, com o Google simulado."""
        def lugar(numero, nome, endereco, ddd=31, **outros):
            telefone = f"90000-000{numero}"
            return {"id": f"lugar-{numero}", "displayName": {"text": nome}, "formattedAddress": endereco,
                    "nationalPhoneNumber": f"({ddd}) {telefone}",
                    "internationalPhoneNumber": f"+55 {ddd} {telefone}", **outros}

        aurora = lugar(1, "Aurora Certificado Digital",
                       "Rua Um, 10 - Sala 2 - Centro, Belo Horizonte - MG, 30000-000, Brasil", websiteUri=site_aurora)
        horizonte = lugar(2, "Horizonte Digital", "Rua Dois, 20 - Industrial, Contagem - MG, 32000-000, Brasil",
                          websiteUri=site_horizonte, rating=4.8, userRatingCount=12, photos=[{}] * 5)
        serra = lugar(3, "Serra Certificação Digital", "Rua Três, 30, Nova Lima - MG, 34000-000, Brasil",
                      rating=4.9, userRatingCount=300, photos=[{}] * 10)
        prefeitura = lugar(4, "Prefeitura Digital", "Rua Quatro, 40 - Centro, Betim - MG, 32600-000, Brasil")
        litoral = lugar(5, "Litoral Digital", "Rua Cinco, 50 - Centro, Santos - SP, 11000-000, Brasil", ddd=13)
        # "agente" no nome da busca já fez o merge.py ignorar o CSV.
        buscas = {
            "certificado digital Belo Horizonte": [serra, aurora, prefeitura],
            "agente de registro Contagem": [aurora, horizonte, litoral],
        }
        for busca in buscas:
            self.rodar("extrator.py", busca, simulado=GOOGLE_SIMULADO.format(respostas=json.dumps(buscas)),
                       GOOGLE_PLACES_API_KEY="teste", **variaveis)

    def ajustar_merge(self, **valores):
        """Edita as configurações do merge.py, como o guia manda fazer."""
        merge = self.projeto / "merge.py"
        texto = merge.read_text(encoding="utf-8")
        for nome, valor in valores.items():
            texto, trocas = re.subn(rf"(?m)^{nome} = .*$", f"{nome} = {valor!r}", texto, count=1)
            self.assertEqual(trocas, 1, nome)
        merge.write_text(texto, encoding="utf-8")

    def nomes_do_merge(self, pasta):
        with (pasta / "leads_bh_merged.csv").open(encoding="utf-8-sig", newline="") as fh:
            return [linha["nome"] for linha in csv.DictReader(fh)]

    def rodada_completa(self, pasta):
        """Executa as fases na ordem do COMO_RODAR.md e confere o que cada uma grava em `pasta`."""
        def ler(nome):
            return json.loads((pasta / nome).read_text(encoding="utf-8"))

        aurora = self.servidor({"/": f"<footer>CNPJ {CNPJ_AURORA}</footer>"})
        horizonte = self.servidor({"/": "<p>Bem-vindo</p>", "/contato": f"<p>CNPJ {CNPJ_HORIZONTE}</p>"})
        evolution = self.servidor()

        self.extrair(aurora.url, horizonte.url)
        self.assertEqual(len(list((pasta / "prospects").glob("*.csv"))), 2)

        self.rodar("merge.py")
        self.assertEqual(self.nomes_do_merge(pasta),
                         ["Aurora Certificado Digital", "Horizonte Digital", "Serra Certificação Digital"])

        self.rodar("fase_a_cnpj.py")
        cnpjs = [re.sub(r"\D", "", item["cnpj"] or "") for item in ler("cnpj_encontrados.json")]
        self.assertEqual(cnpjs, [CNPJ_AURORA, CNPJ_HORIZONTE, ""])

        self.rodar("fase_b_brasilapi.py", simulado=BRASILAPI_SIMULADA)
        self.assertEqual([item["id"] for item in ler("cnpj_enriquecidos.json")], [1, 2])

        self.rodar("gerar_lotes_v2.py")
        lote = ler("lotes_v2/lote_v2_1.json")
        self.assertEqual([item["socios_cnpj"] for item in lote], [["ANA EXEMPLO"], ["ANA EXEMPLO"], []])
        # Faz o papel do subagente da Fase 05, no formato que o PROMPT.md manda gravar.
        prompt = (RAIZ / "PROMPT.md").read_text(encoding="utf-8")
        pesquisa = {**json.loads(re.search(r"```json\n(.+?)```", prompt, re.S)[1])[0], "id": 3}
        (pasta / "lotes_v2/enriched_v2_1.json").write_text(json.dumps([pesquisa]), encoding="utf-8")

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
        nomes = {"dono_identificado": "dono", "nicho_cliente_principal": "nicho_cliente", "bairro_atuacao": "bairro"}
        self.assertEqual({campo: leads[3][nomes.get(campo, campo)] for campo in pesquisa}, pesquisa)
        self.assertEqual([(leads[i]["cidade"], leads[i]["bairro"]) for i in (1, 2, 3)],
                         [("Belo Horizonte", "Centro"), ("Contagem", "Industrial"), ("Nova Lima", "Centro")])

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
        self.extrair(PASTA_TRABALHO=str(escolhida))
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

    def test_crm_leva_o_segmento_e_a_cidade(self):
        (self.projeto / "leads_final.json").write_text('{"leads": []}', encoding="utf-8")
        casos = (
            ("SEGMENTO=\"Bares & Restaurantes\"\nCIDADE=\"Santa Bárbara d'Oeste\"\n",
             "segmento: 'Bares & Restaurantes'", r"cidade: 'Santa Bárbara d\'Oeste'",
             "CRM interno de prospecção: Bares &amp; Restaurantes em Santa Bárbara d&#x27;Oeste"),
            ("CIDADE=Recife\n", "segmento: ''", "cidade: 'Recife'", "CRM interno de prospecção: Recife"),
            ("", "segmento: ''", "cidade: ''", "CRM interno de prospecção"),
        )
        for env, segmento, cidade, descricao in casos:
            with self.subTest(env=env):
                (self.projeto / ".env").write_text(env, encoding="utf-8")
                self.rodar("build_html_v2.py")
                html = (self.projeto / "index.html").read_text(encoding="utf-8")
                self.assertIn(segmento, html)
                self.assertIn(cidade, html)
                self.assertIn(f'<meta property="og:description" content="{descricao}">', html)
                self.assertIn('id="trilha"></div>', html)

    def test_crm_sem_agencia_nao_leva_a_chave_da_nuvem(self):
        nuvem = "SUPABASE_URL=https://exemplo.supabase.co\nSUPABASE_ANON_KEY=chave-de-mentira-bem-comprida\n"
        leads = [{"id": 1, "nome": "Oficina Brumazul"}, {"id": 2, "nome": "Padaria Trigalume"}]
        rascunhos = [{"lead_id": n, "lead_name": nome, "drafts": [{"variant": "direta", "message": f"Mensagem para {nome}."}]}
                     for n, nome in ((1, "Padaria Trigalume"), (2, "Padaria Trigalume"))]
        for arquivo, itens in (("leads_final.json", leads), ("outreach_drafts.json", rascunhos)):
            (self.projeto / arquivo).write_text(json.dumps({"leads": itens}), encoding="utf-8")
        for agencia, ligada in (("", False), ("AGENCIA=Minha\n", True)):
            with self.subTest(agencia=agencia):
                (self.projeto / ".env").write_text(nuvem + agencia, encoding="utf-8")
                saida = self.rodar("build_html_v2.py")
                html = (self.projeto / "index.html").read_text(encoding="utf-8")
                self.assertEqual("exemplo.supabase.co" in html, ligada)
                self.assertEqual("chave-de-mentira" in html, ligada)
                self.assertEqual("precisa de SUPABASE_URL, SUPABASE_ANON_KEY e AGENCIA" in saida, not ligada)
                self.assertIn("Rascunhos de fora: 1", saida)
                self.assertEqual(html.count("Mensagem para Padaria Trigalume."), 1)

    def test_demo_nao_leva_dados_do_env(self):
        (self.projeto / "examples").mkdir()
        shutil.copy(RAIZ / "examples/leads_demo.json", self.projeto / "examples")
        (self.projeto / ".env").write_text("AGENCIA=Minha\nSEGMENTO=academias\nCIDADE=Recife\n", encoding="utf-8")
        self.rodar("build_html_v2.py", "--demo")
        html = (self.projeto / "examples/index.html").read_text(encoding="utf-8")
        for campo in ("agencia", "segmento", "cidade"):
            self.assertIn(f"{campo}: ''", html)

    def test_merge_sem_csv_diz_onde_procurou(self):
        saida = self.rodar("merge.py", codigo=1)
        self.assertIn(str(self.projeto / "prospects"), saida)

    def test_merge_escolhe_os_dias(self):
        self.extrair()
        for csv_de_hoje in (self.projeto / "prospects").glob("*_Belo_Horizonte.csv"):
            antigo = csv_de_hoje.read_text(encoding="utf-8").replace("Aurora", "Nome Antigo")
            csv_de_hoje.with_name("2020-01-01_antiga.csv").write_text(antigo, encoding="utf-8")
        saida = self.rodar("merge.py")
        self.assertIn("Lendo 2 CSVs", saida)
        self.assertIn("1 CSVs de outras datas ficaram de fora", saida)
        self.ajustar_merge(DATE="2020-01-01")
        self.assertIn("Lendo 1 CSVs", self.rodar("merge.py"))
        self.assertIn("Nome Antigo Certificado Digital", self.nomes_do_merge(self.projeto))
        self.ajustar_merge(DATE="20")
        self.assertIn("Lendo 3 CSVs", self.rodar("merge.py"))
        self.assertIn("Aurora Certificado Digital", self.nomes_do_merge(self.projeto))
        self.assertNotIn("Nome Antigo Certificado Digital", self.nomes_do_merge(self.projeto))

    def test_merge_em_outro_estado(self):
        self.extrair()
        self.ajustar_merge(UF="SP", DDDS={"13"})
        self.rodar("merge.py")
        self.assertEqual(self.nomes_do_merge(self.projeto), ["Litoral Digital"])

    def test_merge_sem_nenhuma_empresa_diz_o_que_ajustar(self):
        self.extrair()
        self.ajustar_merge(UF="PE")
        self.assertIn("Ajuste NICHE_TERMS, BLACKLIST_TERMS, UF e DDDS", self.rodar("merge.py", codigo=1))
        self.assertFalse((self.projeto / "leads_bh_merged.csv").exists())

    def test_whatsapp_nunca_validado_fica_sem_resposta(self):
        self.extrair()
        for script in ("merge.py", "consolidate_v2.py", "build_html_v2.py"):
            self.rodar(script)
        leads = json.loads((self.projeto / "leads_final.json").read_text(encoding="utf-8"))["leads"]
        self.assertEqual([lead["whatsapp_ativo"] for lead in leads], [None, None, None])
        self.assertIn('"whatsapp_ativo":null', (self.projeto / "index.html").read_text(encoding="utf-8"))

    def test_whatsapp_sem_configuracao_nao_grava_nada(self):
        saida = self.rodar("fase_d_wa_validar.py")
        self.assertIn("não configurada", saida)
        self.assertFalse((self.projeto / "wa_validado.json").exists())

    def test_whatsapp_com_chave_recusada_mostra_o_motivo(self):
        evolution = self.servidor()
        self.extrair()
        self.rodar("merge.py")
        saida = self.rodar("fase_d_wa_validar.py", codigo=1, EVOLUTION_API_URL=evolution.url,
                           EVOLUTION_API_KEY="outra", EVOLUTION_INSTANCE="principal")
        self.assertIn("HTTP 401", saida)
        self.assertFalse((self.projeto / "wa_validado.json").exists())


class ChaveDoSupabaseTests(unittest.TestCase):
    """A nova (sb_...) é recusada no cabeçalho Authorization. A antiga (eyJ...) vale nos dois."""

    def test_chave_nova_vai_so_no_apikey(self):
        nova, antiga = cabecalhos_supabase("sb_secret_abc"), cabecalhos_supabase("eyJabc.def.ghi")
        self.assertEqual((nova["apikey"], nova.get("Authorization")), ("sb_secret_abc", None))
        self.assertEqual((antiga["apikey"], antiga["Authorization"]), ("eyJabc.def.ghi", "Bearer eyJabc.def.ghi"))

    def test_todo_programa_usa_os_mesmos_cabecalhos(self):
        self.assertEqual([p.name for p in RAIZ.glob("*.py") if "Bearer" in p.read_text(encoding="utf-8")], ["pasta_trabalho.py"])


class SemCaminhoFixoTests(unittest.TestCase):
    def test_nenhum_arquivo_aponta_para_a_maquina_de_alguem(self):
        caminho_do_windows = re.compile(r"\b[A-Za-z]:\\\w")
        arquivos = [*RAIZ.glob("*.py"), *RAIZ.glob("outreach/*.py"), *RAIZ.glob("tests/*.py"),
                    *RAIZ.glob("*.md"), RAIZ / ".env.example"]
        achados = [f"{arquivo.name}:{numero}" for arquivo in arquivos
                   for numero, linha in enumerate(arquivo.read_text(encoding="utf-8").splitlines(), 1)
                   if caminho_do_windows.search(linha)]
        self.assertEqual(achados, [])


class GuiasTests(unittest.TestCase):
    def test_todo_script_citado_nos_guias_existe(self):
        existentes = {arquivo.name for arquivo in RAIZ.rglob("*.py")}
        faltando = {f"{guia.name}: {script}" for guia in RAIZ.glob("*.md")
                    for script in re.findall(r"\b\w+\.py\b", guia.read_text(encoding="utf-8"))
                    if script not in existentes}
        self.assertEqual(faltando, set())


if __name__ == "__main__":
    unittest.main()
