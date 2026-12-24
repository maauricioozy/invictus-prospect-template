"""Usa o CRM num navegador de verdade, com empresas inventadas.

Precisa do Chromium do Playwright:

    python -m playwright install chromium

Sem ele, estes testes são pulados. Na integração contínua, a falta dele é erro.
Para repetir no Firefox ou no motor do Safari, instale e escolha: NAVEGADOR=firefox ou NAVEGADOR=webkit.
As páginas saem do build_html_v2.py, e a nuvem é simulada dentro do navegador.
"""

from __future__ import annotations

import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

RAIZ = Path(__file__).resolve().parents[1]
DEMO = json.loads((RAIZ / "examples/leads_demo.json").read_text(encoding="utf-8"))
ANTIGO = json.loads((RAIZ / "tests/dados/estado-1.4.1.json").read_text(encoding="utf-8"))
LARGURAS = {375: 812, 768: 1024, 1024: 768, 1280: 800, 1600: 900}
TELAS = ("hoje", "quadro", "lista", "funil")
GUIAS = ("geral", "rapport", "dor", "mensagens", "atividade")
DO_AMBIENTE = ("PASTA_TRABALHO", "OUTREACH_DRAFTS", "SUPABASE_URL", "SUPABASE_ANON_KEY", "AGENCIA", "SEGMENTO", "CIDADE")
QUEM_USA = "AGENCIA=Agência Exemplo\nSEGMENTO=Comércio local\nCIDADE=Vila Inventada\n"
NA_NUVEM = QUEM_USA + "SUPABASE_URL=https://nuvem.example\nSUPABASE_ANON_KEY=chave-anonima-de-exemplo-para-teste\n"
ETAPAS_DO_ANTIGO = {
    "Padaria Trigalume": "Novo", "Oficina Brumazul": "Novo", "Clínica Veterinária Bichoalto": "Respondeu",
    "Cafeteria Grãoluar": "Abordado", "Marcenaria Cedronil": "Sem resposta", "Escola de Música Solfejar": "Agendado",
    "Floricultura Folhastro": "Proposta enviada", "Cerâmica Barroluz": "Ganhou", "Pet Shop Patavento": "Perdeu"}
IR = "rota => new Promise(foi => { addEventListener('hashchange', () => setTimeout(foi), { once: true }); location.hash = rota; })"


def setUpModule():
    global NAVEGADOR, PASTA
    try:
        from playwright.sync_api import sync_playwright
        motor = sync_playwright().start()
        unittest.addModuleCleanup(motor.stop)
        qual = os.getenv("NAVEGADOR") or "chromium"
        NAVEGADOR = getattr(motor, qual).launch(**{"channel": "chromium"} if qual == "chromium" else {})
    except Exception as erro:
        unittest.doModuleCleanups()
        if os.getenv("CI"):
            raise
        raise unittest.SkipTest("falta o navegador: python -m playwright install chromium") from erro
    unittest.addModuleCleanup(NAVEGADOR.close)
    pasta = tempfile.TemporaryDirectory()
    unittest.addModuleCleanup(pasta.cleanup)
    PASTA = Path(pasta.name)


def gerar(nome: str, leads: list[dict], env: str = QUEM_USA) -> str:
    """Gera a página como quem usa: o build_html_v2.py lê o .env e o leads_final.json da pasta."""
    pasta = PASTA / nome
    if not pasta.exists():
        pasta.mkdir()
        for arquivo in ("build_html_v2.py", "pasta_trabalho.py", "template_crm.html"):
            shutil.copy(RAIZ / arquivo, pasta)
        (pasta / ".env").write_text(env, encoding="utf-8")
        (pasta / "leads_final.json").write_text(json.dumps({"leads": leads}, ensure_ascii=False), encoding="utf-8")
        ambiente = {nome: valor for nome, valor in os.environ.items() if nome not in DO_AMBIENTE}
        subprocess.run([sys.executable, "build_html_v2.py"], cwd=pasta, env=ambiente, check=True, capture_output=True)
    return (pasta / "index.html").as_uri()


def empresas() -> list[dict]:
    """As empresas da demonstração, sem o andamento delas: é o que uma busca traria."""
    andamento = {"status", "notes", "activity", "followup_num", "motivo_perda", "outreach_state",
                 "proximo_passo_em", "proximo_passo_tipo", "proximo_passo_nota"}
    return [{campo: valor for campo, valor in lead.items() if campo not in andamento} for lead in DEMO["leads"]]


def andamento() -> dict:
    """O que o navegador teria guardado de quem já vinha usando."""
    return {"leads": {str(lead["id"]): {campo: valor for campo, valor in lead.items() if campo not in empresas()[0]}
                      for lead in DEMO["leads"]}}


class CrmTests(unittest.TestCase):
    def abrir(self, url, largura=1280, toque=False, salvo=None, nuvem=None, agora=DEMO["gerado_em"]):
        """Abre a página com o relógio parado. Sem nuvem simulada, o navegador fica sem internet."""
        sem_internet = nuvem is None and NAVEGADOR.browser_type.name != "webkit"  # sem internet, ele recusa até file://
        contexto = NAVEGADOR.new_context(
            viewport={"width": largura, "height": LARGURAS[largura]}, locale="pt-BR", timezone_id="America/Sao_Paulo",
            has_touch=toque, reduced_motion="reduce", offline=sem_internet, accept_downloads=True)
        self.addCleanup(contexto.close)
        contexto.set_default_timeout(6000)
        if nuvem:
            contexto.route("https://nuvem.example/**", nuvem)
        if salvo:
            texto = json.dumps(json.dumps(salvo))
            contexto.add_init_script(f"if (!localStorage.length) localStorage.setItem('invictus_crm', {texto})")
        pagina = contexto.new_page()
        pagina.clock.set_fixed_time(datetime.fromisoformat(agora))
        self.erros, self.pedidos = [], []
        pagina.on("pageerror", lambda erro: self.erros.append(str(erro)))
        pagina.on("console", lambda linha: self.erros.append(linha.text) if linha.type in ("error", "warning") else None)
        pagina.on("request", lambda p: self.pedidos.append(p.url) if p.url.startswith("http") else None)
        pagina.goto(url)
        return pagina

    def guardado(self, pagina, id_empresa):
        return pagina.evaluate("id => JSON.parse(localStorage.invictus_crm).leads[id]", str(id_empresa))

    def na_coluna(self, pagina, etapa):
        return pagina.locator(f".col[data-etapa={etapa}] .item-nome").all_inner_texts()

    def test_todas_as_telas_em_todas_as_larguras(self):
        com_dados = [*TELAS, *(f"lista/3/{guia}" for guia in GUIAS)]
        casos = (("cheio", gerar("cheio", empresas()), andamento(), com_dados), ("vazio", gerar("vazio", []), None, TELAS))
        for nome, url, salvo, rotas in casos:
            for largura in LARGURAS:
                pagina = self.abrir(url + "#nenhuma", largura, salvo=salvo)
                for rota in rotas:
                    with self.subTest(dados=nome, largura=largura, rota=rota):
                        pagina.evaluate(IR, rota)
                        tela, _, resto = rota.partition("/")
                        self.assertTrue(pagina.locator("#palco").inner_text().strip())
                        self.assertEqual(pagina.locator(f"[data-qual={tela}][aria-current=page]:visible").count(), 1)
                        self.assertEqual(pagina.locator("#ficha").is_visible(), bool(resto))
                        sobra = pagina.evaluate("document.documentElement.scrollWidth - innerWidth")
                        self.assertLessEqual(sobra, 0, "a página passou da largura da tela")
                self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_andamento_da_versao_1_4_1_continua_igual(self):
        antes = ANTIGO["invictus_crm"]["leads"]
        pagina = self.abrir(gerar("antigo", ANTIGO["leads"]) + "#lista", salvo=ANTIGO["invictus_crm"], agora="2026-12-22T10:00:00")
        self.assertEqual({linha.locator(".nome").inner_text(): linha.locator(".et").get_attribute("aria-label").split(".")[0]
                          for linha in pagina.locator("#palco tbody tr").all()}, ETAPAS_DO_ANTIGO)
        pagina.get_by_role("button", name="Clínica Veterinária Bichoalto", exact=True).click()
        pagina.get_by_role("tab", name="Atividade").click()
        for nota in antes["3"]["notes"]:
            self.assertIn(nota["text"], pagina.locator("#f-corpo").inner_text())
        pagina.locator("#f-corpo textarea").fill("Pediu para ligar cedo")
        pagina.get_by_role("button", name="Salvar nota").click()
        depois = self.guardado(pagina, 3)
        self.assertEqual([nota["text"] for nota in depois["notes"]], ["Pediu para ligar cedo", *(n["text"] for n in antes["3"]["notes"])])
        for id_empresa, registro in antes.items():
            novo = self.guardado(pagina, id_empresa) or {"status": "novo", "activity": []}  # sem andamento, nada é gravado
            for campo in ("status", "proximo_passo_em", "motivo_perda"):
                self.assertEqual(novo.get(campo) or "", registro.get(campo) or "", (id_empresa, campo))
            self.assertEqual(novo["activity"], registro["activity"])
        self.assertEqual(self.erros, [])

    def test_teclado(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        titulo = pagina.locator("#f-titulo")
        pagina.keyboard.press("/")
        pagina.keyboard.type("graoluar")
        pagina.keyboard.press("Enter")
        self.assertEqual(titulo.inner_text(), "Cafeteria Grãoluar")
        pagina.get_by_role("tab", name="Visão geral").focus()
        pagina.keyboard.press("ArrowRight")
        self.assertEqual(pagina.locator("[role=tab][aria-selected=true]").get_attribute("aria-label"), "Rapport")
        pagina.keyboard.press("j")
        seguinte = titulo.inner_text()
        self.assertNotEqual(seguinte, "Cafeteria Grãoluar")
        pagina.keyboard.press("k")
        self.assertEqual(titulo.inner_text(), "Cafeteria Grãoluar")
        pagina.keyboard.press("m")
        pagina.locator("#janela").get_by_role("button", name="Respondeu").click()
        self.assertIn("Cafeteria Grãoluar", self.na_coluna(pagina, "respondeu"))
        pagina.keyboard.press("Control+z")
        self.assertIn("Cafeteria Grãoluar", self.na_coluna(pagina, "abordado"))
        pagina.keyboard.press("Escape")
        self.assertFalse(pagina.locator("#ficha").is_visible())
        self.assertEqual(self.erros, [])

    def test_arrastar_no_quadro_e_reabrir(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        cartao = pagina.locator(".col[data-etapa=novo] .item").first
        nome, de, para = cartao.locator(".item-nome").inner_text(), cartao.bounding_box(), pagina.locator(".col[data-etapa=abordado]").bounding_box()
        pagina.mouse.move(de["x"] + 30, de["y"] + 14)
        pagina.mouse.down()
        pagina.mouse.move(de["x"] + 60, de["y"] + 40, steps=3)
        pagina.mouse.move(para["x"] + 40, para["y"] + 120, steps=5)
        pagina.mouse.up()
        pagina.wait_for_function("nome => [...document.querySelectorAll('.col[data-etapa=abordado] .item-nome')].some(e => e.innerText === nome)", arg=nome)
        self.assertFalse(pagina.locator("#ficha").is_visible(), "soltar o cartão não abre a ficha")
        pagina.reload()
        self.assertIn(nome, self.na_coluna(pagina, "abordado"))
        self.assertEqual(self.erros, [])

    def test_toque_no_tablet_e_no_celular(self):
        for largura in (375, 768):
            with self.subTest(largura=largura):
                pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", largura, toque=True, salvo=andamento())
                cartao = pagina.locator(".col[data-etapa=abordado] .item").first
                nome = cartao.locator(".item-nome").inner_text()
                cartao.locator(".item-nome").tap()
                self.assertEqual(pagina.locator("#f-titulo").inner_text(), nome)
                pagina.get_by_role("button", name="Fechar ficha").tap()
                cartao.locator(".item-mover").tap()
                pagina.locator("#janela").get_by_role("button", name="Agendado").tap()
                self.assertNotIn(nome, self.na_coluna(pagina, "abordado"))
                self.assertEqual(self.erros, [])

    def test_nome_da_empresa_sobe_para_o_topo_ao_rolar_a_ficha(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro/1", salvo=andamento())
        nome = pagina.locator(".f-nav strong")
        self.assertEqual(nome.evaluate("e => getComputedStyle(e).opacity"), "0")
        pagina.locator("#ficha").evaluate(
            "f => new Promise(foi => { f.addEventListener('scroll', () => setTimeout(foi), { once: true }); f.scrollTo(0, 400); })")
        self.assertEqual(nome.evaluate("e => getComputedStyle(e).opacity"), "1")
        pagina.get_by_role("button", name="Próxima empresa").click()
        self.assertEqual(nome.evaluate("e => getComputedStyle(e).opacity"), "0")
        self.assertEqual(self.erros, [])

    def test_aviso_deixa_livre_a_proxima_conversa(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#hoje", 375, toque=True, salvo=andamento())
        pagina.locator(".foco-acoes").get_by_role("button", name="Feito").tap()
        aviso, zap = pagina.locator("#aviso.visivel"), pagina.locator(".foco-acoes .bt").first
        self.assertIn("Feito.", aviso.inner_text())
        self.assertLessEqual(zap.bounding_box()["y"] + zap.bounding_box()["height"], aviso.bounding_box()["y"])
        pagina.locator(".foco h2 button").tap()  # a ficha cobre a tela, e o aviso falava de outra empresa
        self.assertTrue(pagina.locator("#ficha").is_visible())
        self.assertEqual(aviso.count(), 0)
        self.assertEqual(self.erros, [])

    def test_planilha_copia_de_seguranca_e_zerar(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        ganhou = sorted(self.na_coluna(pagina, "ganhou"))

        def baixar(*botoes):
            for botao in botoes[:-1]:
                pagina.get_by_role("button", name=botao).click()
            with pagina.expect_download() as espera:
                pagina.get_by_role("button", name=botoes[-1]).click()
            return Path(espera.value.path()).read_text(encoding="utf-8-sig"), espera.value.suggested_filename

        planilha, nome = baixar("Mais opções", "Baixar planilha")
        self.assertTrue(nome.endswith(".csv"), nome)
        self.assertEqual(len(planilha.strip().splitlines()), 1 + len(DEMO["leads"]))
        copia, nome = baixar("Mais opções", "Zerar o andamento", "Baixar cópia e zerar")
        self.assertTrue(nome.endswith(".json"), nome)
        self.assertEqual(self.na_coluna(pagina, "ganhou"), [])
        pagina.get_by_role("button", name="Mais opções").click()
        with pagina.expect_file_chooser() as escolha:
            pagina.get_by_role("button", name="Abrir cópia de segurança").click()
        escolha.value.set_files({"name": "copia.json", "mimeType": "application/json", "buffer": copia.encode()})
        pagina.get_by_role("button", name="Abrir cópia", exact=True).click()
        self.assertEqual(sorted(self.na_coluna(pagina, "ganhou")), ganhou)
        self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_nuvem(self):
        linhas = {f"uuid-{lead['id']}": {
            "id": f"uuid-{lead['id']}", "external_id": lead["id"], "nome": lead["nome"], "cidade": lead["cidade"],
            "agencia": "Agência Exemplo", "status": "novo", "notes": [], "activity": [],
            "updated_at": "2026-12-20T10:00:00+00:00"} for lead in empresas()}
        gravados, no_ar = [], [True]

        def servidor(rota):
            """Responde o que o CRM usa do Supabase: ler tudo, ler o que mudou, ler uma linha e gravar nela."""
            if not no_ar[0]:
                return rota.abort()
            pedido, liberado = rota.request, {f"Access-Control-Allow-{nome}": "*" for nome in ("Origin", "Headers", "Methods")}
            procura = {nome: valor[0] for nome, valor in parse_qs(urlsplit(pedido.url).query).items()}
            escolhida = linhas.get(procura.get("id", "").removeprefix("eq."))
            if pedido.method == "OPTIONS":
                return rota.fulfill(status=204, headers=liberado)
            if pedido.method == "PATCH":
                gravados.append(pedido.post_data_json)
                escolhida.update(pedido.post_data_json)
            tudo = pedido.url.split("?")[0].endswith("/leads") and "updated_at" not in procura and procura.get("offset") == "0"
            return rota.fulfill(json=[escolhida] if escolhida else list(linhas.values()) if tudo else [], headers=liberado)

        def mover(etapa):
            pagina.keyboard.press("m")
            pagina.locator("#janela").get_by_role("button", name=etapa).click()

        pagina = self.abrir(gerar("nuvem", empresas(), NA_NUVEM) + "#quadro/1", nuvem=servidor)
        situacao = pagina.locator(".nuvem")
        situacao.get_by_text("Salvo na nuvem").wait_for()
        mover("Respondeu")
        situacao.get_by_text("Enviando").wait_for()
        situacao.get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual([gravado["status"] for gravado in gravados], ["respondeu"])
        no_ar[0] = False
        mover("Agendado")
        situacao.get_by_text("1 mudança por enviar").wait_for()
        self.assertEqual(self.guardado(pagina, 1)["status"], "agendado", "sem conexão, a mudança fica neste navegador")
        no_ar[0] = True
        situacao.click()
        situacao.get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual([gravado["status"] for gravado in gravados], ["respondeu", "agendado"])


if __name__ == "__main__":
    unittest.main()
