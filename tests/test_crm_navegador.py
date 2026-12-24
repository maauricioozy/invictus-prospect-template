"""Usa o CRM num navegador de verdade, com empresas inventadas.

Precisa do Chromium do Playwright:

    python -m playwright install chromium

Sem ele, estes testes são pulados. Na integração contínua, a falta dele é erro.
Para repetir no Firefox ou no motor do Safari, instale e escolha: NAVEGADOR=firefox ou NAVEGADOR=webkit.
As páginas saem do build_html_v2.py, e a nuvem é simulada dentro do navegador.
"""

from __future__ import annotations

import copy
import csv
import io
import json
import os
import re
import shutil
import subprocess
import sys
import tempfile
import unicodedata
import unittest
from datetime import datetime
from pathlib import Path
from urllib.parse import parse_qs, urlsplit

RAIZ = Path(__file__).resolve().parents[1]
DEMO = json.loads((RAIZ / "examples/leads_demo.json").read_text(encoding="utf-8"))
ANTIGO = json.loads((RAIZ / "tests/dados/estado-1.4.1.json").read_text(encoding="utf-8"))
LARGURAS = {375: 812, 768: 1024, 1024: 768, 1280: 800, 1600: 900}
GUIAS = {"geral": "Visão geral", "rapport": "Rapport", "dor": "Ganchos de dor", "mensagens": "Mensagens", "atividade": "Atividade"}
ETAPAS = {"novo": "Novo", "abordado": "Abordado", "respondeu": "Respondeu", "agendado": "Agendado",
          "proposta": "Proposta enviada", "ganhou": "Ganhou", "sem_resposta": "Sem resposta", "perdeu": "Perdeu"}
DO_ANDAMENTO = ("status", "notes", "activity", "followup_num", "motivo_perda", "outreach_state",
                "proximo_passo_em", "proximo_passo_tipo", "proximo_passo_nota")
DO_AMBIENTE = ("PASTA_TRABALHO", "OUTREACH_DRAFTS", "SUPABASE_URL", "SUPABASE_ANON_KEY", "AGENCIA", "SEGMENTO", "CIDADE")
AGENCIA = "Agência Exemplo"
QUEM_USA = f"AGENCIA={AGENCIA}\nSEGMENTO=Comércio local\nCIDADE=Vila Inventada\n"
NA_NUVEM = QUEM_USA + "SUPABASE_URL=https://nuvem.example\nSUPABASE_ANON_KEY=chave-anonima-de-exemplo-para-teste\n"
CHAVE, CHAVE_V1 = f"invictus_crm:{AGENCIA}", "invictus_crm"
DA_VERSAO_1 = {CHAVE_V1: ANTIGO["invictus_crm"]}
IR = "rota => new Promise(foi => { addEventListener('hashchange', () => setTimeout(foi), { once: true }); location.hash = rota; })"
ESPERA = 60000  # num computador ocupado com outra coisa, o aviso de uma aba demora a chegar à outra

# O que passa da borda da tela. A rua e, no tablet, o quadro rolam de lado de propósito.
CORTADOS = """() => {
  const rolam = [...document.querySelectorAll('.rua, .quadro')].filter(e => e.scrollWidth > e.clientWidth);
  return [...document.querySelectorAll('body *')].filter(e => {
    const { left, right, width } = e.getBoundingClientRect();
    return width > 1 && (left < -1 || right > innerWidth + 1) && e.checkVisibility({ checkOpacity: true, checkVisibilityCSS: true })
      && !e.closest('.ceu') && !rolam.some(r => r !== e && r.contains(e));
  }).map(e => e.outerHTML.slice(0, 90));
}"""


# O Chrome quando demora a registrar que a página abriu: quem lê antes de ele responder fica com uma aba vazia, desligada do que está guardado.
DEMORADO = """(() => {
  const guardado = Object.getOwnPropertyDescriptor(window, 'localStorage').get;
  const vazia = Object.create({ getItem: () => null, setItem(k, v) { this[k] = String(v); }, removeItem(k) { delete this[k]; } });
  let respondeu = false, desligada = false;
  Object.defineProperty(navigator, 'storage', { value: { persisted: () => new Promise(ok => setTimeout(() => ok(respondeu = true), 700)) } });
  Object.defineProperty(window, 'localStorage', { get: () => (desligada ||= !respondeu) ? vazia : guardado.call(window) });
})()"""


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


def gerar(nome: str, leads: list[dict], env: str = QUEM_USA, **mais) -> str:
    """Gera a página como quem usa: o build_html_v2.py lê o .env e o leads_final.json da pasta."""
    pasta = PASTA / nome
    if not pasta.exists():
        pasta.mkdir()
        for arquivo in ("build_html_v2.py", "pasta_trabalho.py", "template_crm.html"):
            shutil.copy(RAIZ / arquivo, pasta)
        (pasta / ".env").write_text(env, encoding="utf-8")
        (pasta / "leads_final.json").write_text(json.dumps({**mais, "leads": leads}, ensure_ascii=False), encoding="utf-8")
        ambiente = {nome: valor for nome, valor in os.environ.items() if nome not in DO_AMBIENTE}
        subprocess.run([sys.executable, "build_html_v2.py"], cwd=pasta, env=ambiente, check=True, capture_output=True)
    return (pasta / "index.html").as_uri()


def empresas() -> list[dict]:
    """As empresas da demonstração, sem o andamento delas: é o que uma busca traria."""
    return [{campo: valor for campo, valor in lead.items() if campo not in DO_ANDAMENTO} for lead in DEMO["leads"]]


def simples(texto: str) -> str:
    """O nome como o CRM compara: sem acento, sem maiúscula e sem pontuação."""
    return " ".join(re.findall("[a-z0-9]+", unicodedata.normalize("NFD", texto).encode("ascii", "ignore").decode().lower()))


def andamento(chave: str = CHAVE) -> dict:
    """O que o navegador teria guardado de quem já vinha usando."""
    return {chave: {"leads": {str(lead["id"]): {
        **{campo: copy.deepcopy(lead[campo]) for campo in DO_ANDAMENTO if campo in lead}, "id": str(lead["id"]), "nome": lead["nome"],
        "quem": {"nome": simples(lead["nome"]), "cidade": simples(lead["cidade"])}} for lead in DEMO["leads"]}}}


def por_etapa() -> dict[str, list[str]]:
    return {etapa: sorted(lead["nome"] for lead in DEMO["leads"] if lead.get("status", "novo") == etapa) for etapa in ETAPAS}


def textos(notas: list[dict]) -> list[str]:
    return [nota["text"] for nota in notas]


def ler_planilha(conteudo: bytes) -> list[dict]:
    return list(csv.DictReader(io.StringIO(conteudo.decode("utf-8-sig"), newline=""), delimiter=";"))


class Nuvem:
    """Um Supabase de mentira, com o pouco da API dele que o CRM usa. As colunas são as do schema.sql."""

    TABELA = (RAIZ / "supabase/schema.sql").read_text(encoding="utf-8").split("CREATE TABLE IF NOT EXISTS leads (")[1].split("\n);")[0]
    COLUNAS = set(re.findall(r"^  ([a-z_]+) ", TABELA, re.M))
    PASSA = {"eq": lambda tem, quer: str(tem) == quer, "is": lambda tem, quer: tem is None,
             "in": lambda tem, quer: str(tem) in quer.strip("()").split(","),
             "gt": lambda tem, quer: tem > (datetime.fromisoformat(quer.replace("Z", "+00:00")) if isinstance(tem, datetime) else quer)}

    def __init__(self, leads):
        self.minuto, self.no_ar, self.no_meio, self.gravados = 0, True, None, []
        self.linhas = {lead["nome"]: {
            **dict.fromkeys(self.COLUNAS), "id": f"linha-{n:02}", "external_id": str(lead["id"]), "agencia": AGENCIA,
            "nome": lead["nome"], "cidade": lead["cidade"], "status": "novo", "notes": [], "activity": [],
            "updated_at": self.agora()} for n, lead in enumerate(leads)}

    def agora(self):
        self.minuto += 1
        return f"2026-12-20T{10 + self.minuto // 60}:{self.minuto % 60:02}:00.123456+00:00"

    def gravar(self, nome, corpo):
        self.linhas[nome].update(corpo, updated_at=self.agora())

    def __call__(self, rota):
        if not self.no_ar:
            return rota.abort()
        pedido, liberado = rota.request, {f"Access-Control-Allow-{nome}": "*" for nome in ("Origin", "Headers", "Methods")}
        if pedido.method == "OPTIONS":
            return rota.fulfill(status=204, headers=liberado)
        if pedido.method == "PATCH" and self.no_meio:  # outro computador grava entre a leitura e a gravação daqui
            de_la, self.no_meio = self.no_meio, None
            self.gravar(*de_la)
        procura = {nome: valor[0] for nome, valor in parse_qs(urlsplit(pedido.url).query).items()}
        colunas, limite = procura.pop("select", "*").split(","), int(procura.pop("limit", 1000))
        procura.pop("order", None)
        estranhas = (set(procura) | set(colunas) | set(pedido.method == "PATCH" and pedido.post_data_json or [])) - {"*"} - self.COLUNAS
        if estranhas:
            return rota.fulfill(status=400, json={"message": f"column {estranhas} does not exist"}, headers=liberado)
        achadas = [linha for linha in self.linhas.values() if all(self.serve(linha[campo], quer) for campo, quer in procura.items())]
        achadas = sorted(achadas, key=lambda linha: linha["id"])[:limite]
        if pedido.method == "PATCH":
            for linha in achadas:
                self.gravados.append(pedido.post_data_json)
                self.gravar(linha["nome"], pedido.post_data_json)
        colunas = sorted(self.COLUNAS) if colunas == ["*"] else colunas
        return rota.fulfill(json=[{campo: linha[campo] for campo in colunas} for linha in achadas], headers=liberado)

    def serve(self, tem, quer):
        qual, _, valor = quer.partition(".")
        if qual == "gt" and re.match(r"\d{4}-\d\d-\d\dT", str(tem)):
            tem = datetime.fromisoformat(tem)
        return self.PASSA[qual](tem, valor)


class CrmTests(unittest.TestCase):
    def abrir(self, url, largura=1280, toque=False, salvo=None, nuvem=None, agora=DEMO["gerado_em"], baixa=True):
        """Abre a página com o relógio parado. Sem nuvem simulada, o navegador fica sem internet."""
        sem_internet = nuvem is None and NAVEGADOR.browser_type.name != "webkit"  # sem internet, ele recusa até file://
        contexto = NAVEGADOR.new_context(
            viewport={"width": largura, "height": LARGURAS[largura]}, locale="pt-BR", timezone_id="America/Sao_Paulo",
            has_touch=toque, reduced_motion="reduce", offline=sem_internet, accept_downloads=baixa)
        self.addCleanup(contexto.close)
        contexto.set_default_timeout(ESPERA)
        contexto.clock.set_fixed_time(datetime.fromisoformat(agora))
        if nuvem:
            contexto.route("https://nuvem.example/**", nuvem)
        self.erros, self.pedidos = [], []
        return self.aba(contexto, url, salvo)

    def aba(self, contexto, url, salvo=None):
        pagina = contexto.new_page()
        if salvo:  # guarda com o CRM já aberto, sem a nuvem, e recarrega. Gravado por outra aba, poderia não ter chegado ainda
            pagina.route("https://**", lambda pedido: pedido.abort())
            pagina.goto(url)
            self.pronta(pagina)
            pagina.evaluate("([tudo, url]) => { localStorage.clear(); Object.assign(localStorage, tudo); history.replaceState(null, '', url); }",
                            [{chave: json.dumps(valor, ensure_ascii=False) for chave, valor in salvo.items()}, url])
            pagina.unroute("https://**")
        pagina.on("pageerror", lambda erro: self.erros.append(str(erro)))
        pagina.on("console", lambda linha: self.erros.append(linha.text) if linha.type in ("error", "warning") else None)
        pagina.on("request", lambda p: self.pedidos.append(p.url) if p.url.startswith("http") else None)
        pagina.reload() if salvo else pagina.goto(url)
        self.pronta(pagina)
        return pagina

    def pronta(self, pagina):
        """Espera o CRM se desenhar: ele só lê o que está guardado depois que o navegador responde."""
        pagina.wait_for_function("() => document.querySelector('#palco')?.childElementCount")

    def recarregar(self, pagina):
        pagina.reload()
        self.pronta(pagina)

    def cru(self, pagina, chave):
        return pagina.evaluate("chave => localStorage.getItem(chave)", chave)

    def guardado(self, pagina, chave=CHAVE):
        return json.loads(self.cru(pagina, chave))

    def na_coluna(self, pagina, etapa):
        """Os nomes que a coluna mostra. No celular aparece uma coluna por vez."""
        if pagina.viewport_size["width"] < 700:
            pagina.locator(f".etapas [data-qual={etapa}]").click()
        return pagina.locator(f".col[data-etapa={etapa}] .item-nome").all_inner_texts()

    def na_lista(self, pagina):
        """Nome e etapa de cada linha da Lista, na ordem da tela."""
        return [(linha.locator(".nome").inner_text(), linha.locator(".et").get_attribute("aria-label").split(".")[0])
                for linha in pagina.locator("#palco tbody tr").all()]

    def menu(self, pagina, item):
        pagina.get_by_role("button", name="Mais opções").click()
        pagina.locator("#janela").get_by_role("button", name=item).click()

    def baixar(self, pagina, clicar):
        with pagina.expect_download() as espera:
            clicar()
        return Path(espera.value.path()).read_bytes(), espera.value.suggested_filename

    def abrir_copia(self, pagina, conteudo: bytes):
        with pagina.expect_file_chooser() as escolha:
            self.menu(pagina, "Abrir cópia de segurança")
        escolha.value.set_files({"name": "copia.json", "mimeType": "application/json", "buffer": conteudo})

    def mover(self, pagina, etapa):
        pagina.keyboard.press("m")
        pagina.locator("#janela").get_by_role("button", name=etapa).click()

    def avisou(self, pagina, texto):
        pagina.locator("#aviso.visivel").get_by_text(texto).wait_for()

    # ---------- O que cada tela mostra ----------

    def conferir_tela(self, pagina, rota, largura):
        """O conteúdo de cada tela, com as empresas da demonstração, e os comandos que precisam estar ao alcance."""
        palco, corpo = pagina.locator("#palco"), pagina.locator("#f-corpo")
        comandos = [pagina.get_by_role("button", name=nome) for nome in ("Buscar empresa", "Mais opções")]
        if rota == "hoje":
            self.assertEqual(palco.locator("h1").inner_text(), "Dois atrasados e dois para hoje")
            self.assertEqual(palco.locator(".foco h2").inner_text(), "Floricultura Folhastro")
            self.assertEqual(palco.get_by_text("Próximos dias").count(), 1)
            dias = palco.locator(".bloco [data-acao=dia]")
            if largura < 1024:  # em tela estreita, a agenda mostra um dia por vez
                dias.nth(1).click()
            self.assertTrue(palco.locator(".bloco").get_by_text("Estúdio de Pilates Gestoleve").is_visible())
            botoes = "WhatsApp", "Feito", "Adiar para amanhã", "Pular"
            comandos += [palco.locator(".foco").get_by_text(nome, exact=True) for nome in botoes]
        elif rota == "quadro":
            contador = ".etapas [data-qual={}] .n" if largura < 700 else ".col[data-etapa={}] strong"
            for etapa, nomes in por_etapa().items():
                self.assertEqual(palco.locator(contador.format(etapa)).inner_text(), str(len(nomes)), etapa)
                if largura < 700 or etapa not in ("sem_resposta", "perdeu"):  # estas duas começam recolhidas
                    self.assertEqual(sorted(self.na_coluna(pagina, etapa)), nomes)
                    self.assertEqual(palco.locator(f".col[data-etapa={etapa}] .item-mover").count(), len(nomes))
            comandos.append(palco.locator(".item-mover" if largura < 700 else ".item-nome").first)  # com mouse, o cartão se arrasta
        elif rota == "lista":
            esperado = sorted(DEMO["leads"], key=lambda lead: -lead["priority_score"])
            self.assertEqual(self.na_lista(pagina), [(lead["nome"], ETAPAS[lead.get("status", "novo")]) for lead in esperado])
            comandos += [palco.locator("tbody .nome").first, palco.locator("tbody .et").first]
        elif rota == "funil":
            self.assertEqual(palco.locator("h1").inner_text().replace("\xa0", " "), "De 17 empresas abordadas, 11 responderam")
            self.assertEqual(palco.locator(".passo-nome strong").all_inner_texts(), ["24", "17", "11", "7", "4", "2"])
            comandos.append(palco.get_by_role("button", name="Ver na Lista: Ganhou, 2"))
        else:
            lead, guia = DEMO["leads"][1], rota.split("/")[2]
            self.assertEqual(pagina.locator("#f-titulo").inner_text(), lead["nome"])
            aparece = {"geral": [lead["rapport_humano"][0], lead["gancho_dor"][0], lead["endereco_completo"]],
                       "rapport": lead["rapport_humano"], "dor": lead["gancho_dor"], "mensagens": ["Rascunho"],
                       "atividade": [lead["notes"][0]["text"], lead["activity"][0]["msg"]]}
            for texto in aparece[guia]:
                self.assertIn(texto, corpo.inner_text())
            comandos = [pagina.get_by_role("tab", name=nome) for nome in GUIAS.values()]
            comandos += [pagina.get_by_role("button", name=nome) for nome in ("Fechar ficha", "Próxima empresa")]
            if guia == "mensagens":
                escrito = [campo.input_value() for campo in corpo.locator("textarea").all()]
                self.assertEqual(escrito, [rascunho["message"] for rascunho in lead["outreach_drafts"]])
                comandos.append(corpo.get_by_role("button", name="Aprovar").first)
            if guia == "atividade":
                comandos.append(corpo.get_by_role("button", name="Salvar nota"))
        return comandos

    def conferir_vazia(self, pagina, rota, largura):
        palco = pagina.locator("#palco")
        self.assertEqual(palco.locator("h1").inner_text(), "A rua está pronta. Faltam as empresas")
        for comando in ('python extrator.py "Comércio local Vila Inventada"',  # o ramo e a cidade de quem usa
                        "python merge.py", "python consolidate_v2.py", "python build_html_v2.py"):
            self.assertTrue(palco.locator("li").get_by_text(comando, exact=True).is_visible(), comando)
        return [pagina.get_by_role("button", name="Mais opções")]

    def percorrer(self, url, rotas, conferir, salvo=None):
        for largura in LARGURAS:
            pagina = self.abrir(url + "#nenhuma", largura, salvo=salvo)
            for rota in rotas:
                with self.subTest(largura=largura, rota=rota):
                    pagina.evaluate(IR, rota)
                    self.assertEqual(pagina.locator(f"[data-qual={rota.partition('/')[0]}][aria-current=page]:visible").count(), 1)
                    self.assertEqual(pagina.locator("#ficha").is_visible(), "/" in rota)
                    for comando in conferir(pagina, rota, largura):
                        comando.click(trial=True)  # à vista, parado, ligado e sem nada por cima
                    self.assertNotRegex(pagina.locator("body").inner_text(), r"undefined|NaN|\[object|\bnull\b")
                    self.assertEqual(pagina.evaluate(CORTADOS), [], "passou da borda da tela")
            self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_todas_as_telas_em_todas_as_larguras(self):
        self.percorrer(gerar("cheio", empresas()), ("hoje", "quadro", "lista", "funil"), self.conferir_tela, andamento())

    def test_todas_as_guias_da_ficha_em_todas_as_larguras(self):
        self.percorrer(gerar("cheio", empresas()), [f"lista/2/{guia}" for guia in GUIAS], self.conferir_tela, andamento())

    def test_crm_vazio_em_todas_as_larguras(self):
        self.percorrer(gerar("vazio", []), ("hoje", "quadro", "lista", "funil"), self.conferir_vazia)

    def test_filtro_sem_resultado_e_funil_que_abre_a_lista(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista", salvo=andamento())
        filtro = pagina.get_by_role("searchbox", name="Filtrar empresas")
        filtro.fill("zzz")
        self.assertEqual(self.na_lista(pagina), [])
        self.assertTrue(pagina.get_by_text("Nenhuma empresa com estes filtros.").is_visible())
        filtro.fill("clinica")  # sem acento também acha
        self.assertEqual([nome for nome, _ in self.na_lista(pagina)], ["Clínica Veterinária Bichoalto"])
        pagina.get_by_role("button", name="Limpar").click()
        self.assertEqual(len(self.na_lista(pagina)), 24)
        pagina.evaluate(IR, "funil")
        pagina.get_by_role("button", name="Ver na Lista: Ganhou, 2").click()
        self.assertEqual(sorted(self.na_lista(pagina)), [(nome, "Ganhou") for nome in por_etapa()["ganhou"]])
        self.assertEqual(self.erros, [])

    def test_funil_lembra_ate_onde_a_conversa_chegou(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1")
        for etapa in ("Abordado", "Respondeu", "Novo"):
            self.mover(pagina, etapa)
        pagina.evaluate(IR, "funil")
        self.assertEqual(pagina.locator("#palco h1").inner_text().replace("\xa0", " "), "De 1 empresa abordada, 1 respondeu")
        pagina.evaluate(IR, "lista/2/atividade")
        pagina.locator("#f-corpo textarea").fill("Só atende de manhã")
        pagina.get_by_role("button", name="Salvar nota").click()
        linha = pagina.locator("#palco tbody tr", has_text="Clínica Veterinária Bichoalto")
        self.assertIn("Só atende de manhã", linha.locator(".c-atividade").inner_text())
        pagina.keyboard.press("Escape")
        pagina.evaluate(IR, "funil")
        self.assertEqual(pagina.locator(".dias > div").last.get_attribute("title"), "Qui, 24 dez: 2 empresas")
        self.assertEqual(self.erros, [])

    def test_dados_estranhos_nao_quebram_nenhuma_tela(self):
        estranhas = [
            {"id": 1, "nome": "Oficina Brumazul", "socios_cnpj": {}, "dono": {}, "rapport_humano": "Só um texto", "gancho_dor": {},
             "instagram": "@brumazul", "outreach_drafts": {}, "maps_nota": "4,7", "priority_score": "alta",
             "cidade": ["Vila Inventada"], "site": {"url": "x"}, "data_abertura": "2026-05-10", "tempo_mercado_anos": 0.6},
            {"id": 55, "nome": 77, "dono": 55, "bairro": 12, "nicho_cliente": 9, "cnpj": 123, "instagram": {"handle": 8, "url": 3}, "socios_cnpj": [7]},
            {"id": 1, "nome": {}, "socios_cnpj": [{}, None, "Ana Prado"], "instagram": [],
             "outreach_drafts": [{}, None, {"variant": "direta", "message": None}]},
            {"nome": "<img src=x onerror=alert(1)>", "telefone": 5500900000003, "maps_url": "javascript:alert(1)"}, None, "texto solto"]
        pagina = self.abrir(gerar("estranho", estranhas) + "#nenhuma")
        fichas = [f"lista/{numero}/{guia}" for numero in ("1", "55", "1-2", "linha-4") for guia in GUIAS]
        for rota in ("hoje", "quadro", "funil", "lista", *fichas):
            with self.subTest(rota=rota):
                pagina.evaluate(IR, rota)
                self.assertNotRegex(pagina.locator("body").inner_text(), r"undefined|NaN|\[object|\bnull\b")
                self.assertEqual(pagina.locator("#ficha").is_visible(), "/" in rota)
        pagina.evaluate(IR, "lista/1")
        self.assertIn("10/05/2026, menos de 1 ano", pagina.locator("#f-corpo").inner_text())
        nomes = [nome for nome, _ in self.na_lista(pagina)]
        self.assertEqual(nomes, ["Oficina Brumazul", "77", "Empresa sem nome", "<img src=x onerror=alert(1)>"])
        self.assertEqual(pagina.locator("a[href^=javascript]").count(), 0)
        self.assertEqual((self.erros, self.pedidos), ([], []))

    # ---------- Conversas da versão 1 ----------

    def test_conversas_da_versao_1_vem_depois_de_conferidas(self):
        antes = ANTIGO["invictus_crm"]["leads"]
        etapas = {lead["nome"]: ETAPAS[antes[str(lead["id"])]["status"]] for lead in ANTIGO["leads"]}
        self.assertEqual(sorted(set(etapas.values())), sorted(ETAPAS.values()), "o arquivo de exemplo tem uma empresa em cada etapa")
        pagina = self.abrir(gerar("antigo", ANTIGO["leads"]) + "#lista", salvo=DA_VERSAO_1, agora="2026-12-22T10:00:00")
        janela, velha = pagina.locator("#janela"), self.cru(pagina, CHAVE_V1)
        self.assertIn("8 de 8 marcadas", janela.inner_text())
        self.assertIn("Clínica Veterinária Bichoalto\nRespondeu · 2 notas\n" + antes["3"]["notes"][0]["text"], janela.inner_text())
        com_conversa = sorted(lead["nome"] for lead in ANTIGO["leads"] if antes[str(lead["id"])]["status"] != "novo" or antes[str(lead["id"])]["activity"])
        self.assertEqual(sorted(janela.locator(".velhas b").all_inner_texts()), com_conversa, "todas aparecem, e não uma amostra")
        self.assertEqual({etapa for _, etapa in self.na_lista(pagina)}, {"Novo"}, "antes de conferir, nada entra")
        janela.get_by_role("button", name="Trazer as 8").click()
        self.avisou(pagina, "8 conversas trazidas.")
        for volta in ("na hora", "ao reabrir"):
            with self.subTest(volta=volta):
                self.assertEqual(dict(self.na_lista(pagina)), etapas)
                self.assertFalse(janela.is_visible())
                self.assertEqual(self.cru(pagina, CHAVE_V1), velha, "a versão 1 continua com o que é dela")
                self.recarregar(pagina)
        pagina.get_by_role("button", name="Clínica Veterinária Bichoalto", exact=True).click()
        pagina.get_by_role("tab", name="Atividade").click()
        pagina.locator("#f-corpo textarea").fill("Pediu para ligar cedo")
        pagina.get_by_role("button", name="Salvar nota").click()
        depois = self.guardado(pagina)["leads"]
        self.assertEqual(textos(depois["3"]["notes"]), ["Pediu para ligar cedo", *textos(antes["3"]["notes"])])
        for numero, registro in antes.items():
            novo = depois.get(numero) or {"status": "novo", "activity": []}  # sem andamento, nada é gravado
            for campo in ("status", "proximo_passo_em", "motivo_perda"):
                self.assertEqual(novo.get(campo) or "", registro.get(campo) or "", (numero, campo))
            self.assertEqual(novo["activity"], registro["activity"])
        self.assertEqual(self.erros, [])

    def test_lista_renumerada_nao_entrega_a_conversa_a_outra_empresa(self):
        trocadas = [{**lead, "id": numero} for numero, lead in enumerate(reversed(ANTIGO["leads"]), 1)]
        pagina = self.abrir(gerar("renumerado", trocadas) + "#lista", salvo=DA_VERSAO_1, agora="2026-12-22T10:00:00")
        janela, velha = pagina.locator("#janela"), self.cru(pagina, CHAVE_V1)
        esta = trocadas[2]["nome"] + "\nRespondeu · 2 notas"
        self.assertIn(esta, janela.inner_text(), "a pessoa vê o nome de hoje ao lado da nota antiga")
        janela.get_by_role("button", name="Não são essas").click()
        self.avisou(pagina, "Elas continuam guardadas.")
        self.recarregar(pagina)
        self.assertFalse(janela.is_visible(), "respondeu uma vez, não pergunta de novo")
        self.assertEqual({etapa for _, etapa in self.na_lista(pagina)}, {"Novo"})
        self.assertEqual(self.cru(pagina, CHAVE_V1), velha)
        self.menu(pagina, "Conversas da versão anterior")
        self.assertEqual(janela.locator(".velhas b").count(), 8)
        self.assertEqual(self.erros, [])

    def test_so_vem_a_conversa_que_a_pessoa_marcou(self):
        """Duas empresas trocaram de número e as outras não: a prévia parece certa, e só olhando todas dá para ver."""
        trocadas = [lead["nome"] for lead in ANTIGO["leads"] if lead["id"] in (4, 6)]
        lista = [{**lead, "id": {4: 6, 6: 4}.get(lead["id"], lead["id"])} for lead in ANTIGO["leads"]]
        antes = ANTIGO["invictus_crm"]["leads"]
        pagina = self.abrir(gerar("trocado", lista, gerado_em="2026-12-23T08:00:00") + "#lista", 375, salvo=DA_VERSAO_1, agora="2026-12-24T10:00:00")
        janela = pagina.locator("#janela")
        self.assertIn("0 de 8 marcadas", janela.inner_text(), "a lista é mais nova que as conversas: nada vem marcado")
        recusar = janela.get_by_role("button", name="Não são essas").bounding_box()
        self.assertLessEqual(recusar["y"] + recusar["height"], 812, "com a lista comprida, os botões continuam à vista")
        janela.get_by_role("button", name="Marcar todas").click()
        for nome in trocadas:
            janela.get_by_role("checkbox", name=nome).click()
        janela.get_by_role("button", name="Trazer 6").click()
        self.avisou(pagina, "6 conversas trazidas. 2 ficaram para conferir.")
        for volta in ("na hora", "ao reabrir"):
            with self.subTest(volta=volta):
                etapas = dict(pagina.evaluate("EMPRESAS.map(l => [l.nome, reg(l.id).status])"))
                self.assertEqual({nome: etapas[nome] for nome in trocadas}, dict.fromkeys(trocadas, "novo"))
                self.assertEqual({nome: etapa for nome, etapa in etapas.items() if nome not in trocadas},
                                 {lead["nome"]: antes[str(lead["id"])]["status"] for lead in ANTIGO["leads"] if lead["nome"] not in trocadas})
                self.recarregar(pagina)
        self.assertIn("0 de 2 marcadas", janela.inner_text(), "as que faltam voltam a perguntar na próxima vez")
        self.assertEqual(self.erros, [])

    def test_a_duvida_que_mudou_com_a_janela_aberta_pergunta_de_novo(self):
        """O botão vale para o que estava escrito na janela. Se outra aba mexeu no meio, nada muda sem a pessoa ver."""
        salvo = andamento()
        salvo[CHAVE]["leads"]["2"]["activity"].append({
            "t": 1798110000000, "type": "conflito", "msg": "Mudou em dois lugares. Ficou Respondeu, e a outra era Agendado", "outra": {"status": "agendado"}})
        uma = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=salvo)
        outra, janela = self.aba(uma.context, uma.url), uma.locator("#janela")
        etapa = "reg('2').status"

        def responder():
            janela.get_by_role("button", name="Clínica Veterinária Bichoalto: Agendado").click()

        uma.get_by_role("button", name="Conferir").click()
        outra.evaluate("mudar('2', r => { r.proximo_passo_em = '2026-12-30'; })")
        responder()
        janela.get_by_text("Alguma coisa mudou enquanto esta janela estava aberta.").wait_for()
        self.assertEqual(uma.evaluate(etapa), "respondeu")
        outra.evaluate("mover('2', 'proposta')")
        responder()
        self.avisou(uma, "Já estava conferido: Clínica Veterinária Bichoalto em Proposta enviada.")
        self.assertEqual((uma.evaluate(etapa), janela.is_visible(), self.erros), ("proposta", False, []))

    def test_janelas_em_tela_baixa(self):
        """No celular deitado e na tela pequena, os botões ficam à vista e a lista inteira aparece rolando."""
        a_vista = """e => {
          const { x, y, width, height, bottom } = e.getBoundingClientRect();
          return y >= 0 && bottom <= innerHeight && e.contains(document.elementFromPoint(x + width / 2, y + height / 2));
        }"""
        pagina = self.abrir(gerar("antigo", ANTIGO["leads"], gerado_em="2026-12-23T08:00:00") + "#lista", salvo=DA_VERSAO_1, agora="2026-12-24T10:00:00")
        janela, botoes = pagina.locator("#janela"), pagina.locator("#janela .jan-pe button")
        parou = "Promise.all(document.getAnimations().map(a => a.finished))"
        for largura, altura in ((320, 568), (667, 375), (812, 375), (1280, 400)):
            with self.subTest(tela=f"{largura}x{altura}"):
                pagina.set_viewport_size({"width": largura, "height": altura})
                self.recarregar(pagina)
                pagina.evaluate(parou)
                self.assertEqual([botao.evaluate(a_vista) for botao in botoes.all()], [True, True])
                pagina.mouse.move(largura / 2, altura / 2)
                ultima = janela.get_by_role("checkbox").last
                for _ in range(40):
                    if ultima.evaluate(a_vista):
                        break
                    pagina.mouse.wheel(0, 300)
                    pagina.wait_for_timeout(50)
                self.assertEqual([item.evaluate(a_vista) for item in (ultima, *botoes.all())], [True] * 3)
                pagina.keyboard.press("Escape")
                for abre in (pagina.get_by_role("button", name="Mais opções"), pagina.get_by_role("button", name="Buscar empresa")):
                    abre.click()
                    pagina.evaluate(parou)
                    caixa = janela.bounding_box()
                    self.assertGreaterEqual(caixa["y"], 0)
                    self.assertLessEqual(caixa["y"] + caixa["height"], altura)
                    pagina.keyboard.press("Escape")
        self.assertEqual(self.erros, [])

    # ---------- Usar no dia a dia ----------

    def test_teclado(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        titulo = pagina.locator("#f-titulo")
        if NAVEGADOR.browser_type.name == "webkit":  # no Safari, a tecla Tab pula os links
            pagina.locator("a.pular").focus()
        else:
            pagina.keyboard.press("Tab")
        self.assertEqual(pagina.evaluate("document.activeElement.textContent"), "Ir para o conteúdo")
        pagina.keyboard.press("Enter")
        self.assertEqual(pagina.evaluate("[document.activeElement.id, location.hash]"), ["palco", "#quadro"])
        pagina.keyboard.press("/")
        pagina.keyboard.type("graoluar")
        pagina.keyboard.press("Enter")
        self.assertEqual(titulo.inner_text(), "Cafeteria Grãoluar")
        pagina.get_by_role("tab", name="Visão geral").focus()
        pagina.keyboard.press("ArrowRight")
        self.assertEqual(pagina.locator("[role=tab][aria-selected=true]").get_attribute("aria-label"), "Rapport")
        pagina.keyboard.press("j")
        self.assertNotEqual(titulo.inner_text(), "Cafeteria Grãoluar")
        pagina.keyboard.press("k")
        self.assertEqual(titulo.inner_text(), "Cafeteria Grãoluar")
        self.mover(pagina, "Respondeu")
        self.assertIn("Cafeteria Grãoluar", self.na_coluna(pagina, "respondeu"))
        pagina.keyboard.press("Control+z")
        self.assertIn("Cafeteria Grãoluar", self.na_coluna(pagina, "abordado"))
        pagina.keyboard.press("Escape")
        self.assertFalse(pagina.locator("#ficha").is_visible())
        self.assertEqual(self.erros, [])

    def test_arrastar_no_quadro_e_reabrir(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        cartao = pagina.locator(".col[data-etapa=novo] .item").first
        nome, de = cartao.locator(".item-nome").inner_text(), cartao.bounding_box()
        para = pagina.locator(".col[data-etapa=abordado]").bounding_box()
        pagina.mouse.move(de["x"] + 30, de["y"] + 14)
        pagina.mouse.down()
        pagina.mouse.move(de["x"] + 60, de["y"] + 40, steps=3)
        pagina.mouse.move(para["x"] + 40, para["y"] + 120, steps=5)
        pagina.mouse.up()
        pagina.locator(".col[data-etapa=abordado]").get_by_text(nome, exact=True).wait_for()
        cartao = pagina.locator(".col[data-etapa=respondeu] .item").first
        de = cartao.bounding_box()
        pagina.mouse.move(de["x"] + 30, de["y"] + 14)
        pagina.mouse.down()
        pagina.mouse.move(de["x"] + 90, de["y"] + 60, steps=3)
        pagina.mouse.move(de["x"] + 34, de["y"] + 14, steps=3)
        pagina.mouse.up()  # desistiu: soltou no mesmo lugar
        pagina.evaluate("() => new Promise(foi => setTimeout(foi, 50))")
        self.assertFalse(pagina.locator("#ficha").is_visible(), "soltar o cartão não abre a ficha")
        self.recarregar(pagina)
        self.assertEqual([etapa for etapa in ETAPAS if nome in self.na_coluna(pagina, etapa)], ["abordado"])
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
                for _ in ("na hora", "ao reabrir"):
                    onde = [etapa for etapa in ETAPAS for item in self.na_coluna(pagina, etapa) if item == nome]
                    self.assertEqual(onde, ["agendado"], "aparece uma vez só, na etapa escolhida")
                    self.recarregar(pagina)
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

    def test_proximo_passo_datas_e_texto_comecado(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1", agora="2027-01-31T10:00:00")
        o_que, quando = pagina.locator("#ficha [name=tipo]"), pagina.locator("#ficha [name=em]")
        pagina.get_by_role("button", name="Marcar").click()
        o_que.fill("Visita")
        pagina.get_by_role("button", name="Em um mês").click()
        self.assertEqual((o_que.input_value(), quando.input_value()), ("Visita", "2027-02-28"), "fevereiro não tem dia 31")
        pagina.get_by_role("button", name="Cancelar").click()
        pagina.get_by_role("button", name="Marcar").click()
        self.assertEqual((o_que.input_value(), quando.input_value()), ("", ""), "cancelar joga o texto fora")
        o_que.fill("Visita")
        self.recarregar(pagina)
        pagina.get_by_role("button", name="Marcar").click()
        self.assertEqual(o_que.input_value(), "Visita", "fechar a página no meio não perde o que estava escrito")
        pagina.get_by_role("button", name="Em uma semana").click()
        pagina.get_by_role("button", name="Salvar", exact=True).click()
        registro = self.guardado(pagina)["leads"]["1"]
        self.assertEqual((registro["proximo_passo_tipo"], registro["proximo_passo_em"]), ("Visita", "2027-02-07"))
        self.assertIn("Visita", pagina.locator("#palco tbody tr", has_text="Padaria Trigalume").locator(".c-passo").inner_text())
        self.assertEqual(self.erros, [])

    def test_mensagem_ajustada_e_aprovada(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1")
        pagina.get_by_role("tab", name="Mensagens").click()
        campo = pagina.locator("#f-corpo textarea").first
        aprovar = pagina.locator("#f-corpo").get_by_role("button", name="Aprovar").first
        caixa = aprovar.bounding_box()
        self.assertLessEqual(caixa["y"] + caixa["height"], LARGURAS[1280], "o botão de aprovar cabe na tela ao abrir a guia")
        original = campo.input_value()
        campo.press("Control+Home")
        pagina.keyboard.type("Oi, tudo bem? ")  # o cursor fica no lugar a cada letra
        self.assertEqual(campo.input_value(), "Oi, tudo bem? " + original)
        aprovar.click()
        self.assertIn("Aprovado", pagina.locator("#f-corpo").inner_text())
        self.recarregar(pagina)
        self.assertEqual(campo.input_value(), "Oi, tudo bem? " + original)
        self.assertIn("Aprovado", pagina.locator("#f-corpo").inner_text())
        self.assertEqual(self.erros, [])

    def test_botao_que_nao_tira_o_cursor_do_campo(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1/atividade", agora="2026-12-24T10:00:00")
        pagina.evaluate("addEventListener('mousedown', e => e.preventDefault(), true)")  # nenhum clique mexe no foco
        nota, quando = pagina.locator("#f-corpo textarea"), pagina.locator("#ficha [name=em]")
        filtro = pagina.get_by_role("searchbox", name="Filtrar empresas")
        nota.fill("Só uma vez")
        pagina.get_by_role("button", name="Salvar nota").click()
        self.assertEqual((nota.input_value(), len(self.guardado(pagina)["leads"]["1"]["notes"])), ("", 1))
        pagina.get_by_role("tab", name="Visão geral").click()
        pagina.get_by_role("button", name="Marcar").click()
        quando.fill("2027-03-15")
        pagina.get_by_role("button", name="Em uma semana").click()
        self.assertEqual(quando.input_value(), "2026-12-31")
        filtro.fill("zzz")
        pagina.get_by_role("button", name="Limpar").click()
        self.assertEqual((filtro.input_value(), len(self.na_lista(pagina))), ("", 24))
        self.assertEqual(self.erros, [])

    # ---------- Planilha e cópia de segurança ----------

    def test_planilha_traz_o_que_a_tela_mostra(self):
        dificeis = [
            {"id": 1, "nome": 'Café "Grãoluar"; pão & cia', "dono": "=HYPERLINK(x)", "cnpj": "00.000.000/0000-00",
             "cidade": "Vila Inventada", "bairro": "Praça do Relógio, 10", "telefone": "+55 00 90000-0001",
             "whatsapp_ativo": True, "priority_score": 90},
            {"id": 2, "nome": " \n=1+1", "dono": "@fulano", "cidade": "-1-2", "bairro": "+1-2",
             "whatsapp_ativo": False, "priority_score": 95}]
        pagina = self.abrir(gerar("dificil", dificeis) + "#lista/1/atividade")
        pagina.locator("#f-corpo textarea").fill('Linha um\nlinha dois; com "aspas"')
        pagina.get_by_role("button", name="Salvar nota").click()
        self.mover(pagina, "Abordado")
        pagina.keyboard.press("Escape")
        conteudo, nome = self.baixar(pagina, lambda: self.menu(pagina, "Baixar planilha"))
        self.assertTrue(nome.endswith(".csv"), nome)
        self.assertTrue(conteudo.startswith(b"\xef\xbb\xbf"), "a marca que faz o Excel ler os acentos")
        conta, cafe = ler_planilha(conteudo)  # na ordem da Lista
        esperado = {
            "nome": 'Café "Grãoluar"; pão & cia', "dono": "'=HYPERLINK(x)", "cnpj": "00.000.000/0000-00",
            "cidade": "Vila Inventada", "bairro": "Praça do Relógio", "telefone": "55 00 90000-0001", "wa_ativo": "sim",
            "status": "Abordado", "notas": 'Linha um\nlinha dois; com "aspas"', "score_prioridade": "90"}
        self.assertEqual({campo: cafe[campo] for campo in esperado}, esperado)
        esperado = {"nome": "'=1+1", "dono": "'@fulano", "cidade": "'-1-2", "bairro": "'+1-2", "wa_ativo": "nao", "status": "Novo"}
        self.assertEqual({campo: conta[campo] for campo in esperado}, esperado, "texto da internet não vira fórmula")
        pagina.get_by_role("searchbox", name="Filtrar empresas").fill("cafe")
        conteudo, _ = self.baixar(pagina, lambda: self.menu(pagina, "Baixar planilha"))
        self.assertEqual([linha["id"] for linha in ler_planilha(conteudo)], ["1"])
        self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_zerar_e_voltar_pela_copia(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())

        def campos(registros):
            return {numero: {campo: registro.get(campo) or None for campo in DO_ANDAMENTO} for numero, registro in registros.items()}

        antes = {numero: registro for numero, registro in andamento()[CHAVE]["leads"].items() if registro.get("status", "novo") != "novo"}
        self.menu(pagina, "Zerar o andamento")
        self.assertIn("17 empresas voltam para Novo", pagina.locator("#janela").inner_text())
        copia, nome = self.baixar(pagina, pagina.get_by_role("button", name="Guardar cópia e zerar").click)
        self.assertTrue(nome.endswith(".json"), nome)
        self.avisou(pagina, "Andamento zerado.")
        self.recarregar(pagina)
        self.assertEqual(sorted(self.na_coluna(pagina, "novo")), sorted(lead["nome"] for lead in DEMO["leads"]))
        self.abrir_copia(pagina, copia)
        pagina.get_by_role("button", name="Abrir cópia", exact=True).click()
        self.avisou(pagina, "17 empresas trazidas da cópia.")
        self.assertEqual(campos(self.guardado(pagina)["leads"]), campos(antes))
        self.recarregar(pagina)
        for etapa in ("novo", "abordado", "respondeu", "agendado", "proposta", "ganhou"):
            self.assertEqual(sorted(self.na_coluna(pagina, etapa)), por_etapa()[etapa])
        self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_o_que_foi_zerado_volta_pelo_menu(self):
        """O arquivo pode se perder ou nem ser baixado. A cópia que fica no navegador tem tudo, até o texto que nem virou nota."""
        rota = gerar("cheio", empresas())
        pagina = self.abrir(rota + "#lista/3/atividade", salvo=andamento(), baixa=False)
        pagina.locator("#f-corpo textarea").fill("Comecei a escrever")
        self.menu(pagina, "Zerar o andamento")
        self.assertIn("18 empresas voltam para Novo", pagina.locator("#janela").inner_text(), "17 com andamento e uma só com o texto começado")
        pagina.get_by_role("button", name="Guardar cópia e zerar").click()
        self.avisou(pagina, "Andamento zerado.")
        self.assertEqual(pagina.locator("#f-corpo textarea").input_value(), "")
        self.recarregar(pagina)
        self.menu(pagina, "O que já foi zerado")
        pagina.locator("#janela").get_by_role("button", name="Trazer de volta").click()
        pagina.get_by_role("button", name="Abrir cópia", exact=True).click()
        self.avisou(pagina, "18 empresas trazidas da cópia.")
        self.assertEqual(pagina.locator("#f-corpo textarea").input_value(), "Comecei a escrever")
        self.menu(pagina, "O que já foi zerado")
        pagina.locator("#janela").get_by_role("button", name="Apagar").click()
        self.avisou(pagina, "Cópia apagada.")
        pagina.goto(rota + "#quadro")
        self.recarregar(pagina)
        self.assertEqual(sorted(self.na_coluna(pagina, "ganhou")), por_etapa()["ganhou"])
        pagina.get_by_role("button", name="Mais opções").click()
        self.assertEqual(pagina.get_by_role("button", name="O que já foi zerado").count(), 0)
        self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_arquivo_que_nao_e_copia_nao_muda_nada(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        boa, _ = self.baixar(pagina, lambda: self.menu(pagina, "Salvar cópia de segurança"))
        boa = json.loads(boa)
        antes = pagina.evaluate("({ ...localStorage })"), pagina.locator("#palco").inner_text()
        clinica = boa["leads"]["2"]
        recusados = {
            "lista de empresas": {"leads": DEMO["leads"]}, "vazio": None, "outro app": {**boa, "app": "outro"},
            "guardados quebrados": {**boa, "guardados": {"x": 1}}, "empresa sem nome": {**boa, "leads": {"99": {"status": "novo"}}},
            "etapa que não existe": {**boa, "leads": {"2": {**clinica, "status": "vip"}}},
            "nota sem texto": {**boa, "leads": {"2": {**clinica, "notes": [{"t": clinica["notes"][0]["t"], "type": "note"}]}}},
            "atividade sem texto": {**boa, "leads": {"2": {**clinica, "activity": [{"t": clinica["activity"][0]["t"], "type": "status"}]}}},
            "empresa sem nenhuma pista": {**boa, "leads": {"2": {**clinica, "quem": {}}}}}
        for nome, conteudo in recusados.items():
            with self.subTest(arquivo=nome):
                self.abrir_copia(pagina, json.dumps(conteudo).encode())
                self.avisou(pagina, "Este arquivo não é uma cópia de segurança")
                self.assertFalse(pagina.locator("#janela").is_visible())
                self.assertEqual((pagina.evaluate("({ ...localStorage })"), pagina.locator("#palco").inner_text()), antes)
                pagina.evaluate("sumirAviso()")
        self.assertEqual((self.erros, self.pedidos), ([], []))

    def test_copia_de_outra_agencia_avisa_antes(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        copia, _ = self.baixar(pagina, lambda: self.menu(pagina, "Salvar cópia de segurança"))
        outra = self.abrir(gerar("outra-agencia", empresas(), QUEM_USA.replace(AGENCIA, "Agência Vizinha")) + "#lista/1/atividade")
        outra.locator("#f-corpo textarea").fill("Só da vizinha")
        outra.get_by_role("button", name="Salvar nota").click()
        outra.keyboard.press("Escape")
        self.abrir_copia(outra, copia)
        outra.locator("#janela").get_by_text(f"Esta cópia foi salva com o nome “{AGENCIA}”").wait_for()
        outra.get_by_role("button", name="Abrir cópia", exact=True).click()
        self.avisou(outra, "17 empresas trazidas da cópia.")
        registros = self.guardado(outra, "invictus_crm:Agência Vizinha")["leads"]
        self.assertEqual((textos(registros["1"]["notes"]), registros["15"]["status"]), (["Só da vizinha"], "ganhou"))
        self.assertEqual((self.erros, self.pedidos), ([], []))

    # ---------- Duas abas, duas agências, pouco espaço ----------

    def test_duas_abas_nao_se_atropelam(self):
        rota = gerar("cheio", empresas()) + "#lista/1/atividade"
        uma = self.abrir(rota)
        outra = self.aba(uma.context, rota)
        campo = "#f-corpo textarea"
        uma.bring_to_front()  # o Firefox só aceita digitação na aba da frente
        uma.locator(campo).press_sequentially("Gosta de café")
        outra.bring_to_front()
        outra.locator(campo).fill("Ligou de volta")
        outra.get_by_role("button", name="Salvar nota").click()
        uma.locator("#f-corpo").get_by_text("Ligou de volta").wait_for()
        uma.bring_to_front()
        self.assertEqual(uma.locator(campo).input_value(), "Gosta de café", "o texto começado continua aqui")
        uma.get_by_role("button", name="Salvar nota").click()
        outra.locator("#f-corpo").get_by_text("Gosta de café").wait_for()
        self.mover(uma, "Respondeu")
        uma.evaluate("() => clearTimeout(relogioAviso)")  # o "Desfazer" some em 8 segundos, e a outra aba pode demorar mais que isso
        outra.locator("#palco tbody tr").get_by_text("Respondeu").wait_for()
        outra.bring_to_front()
        outra.locator("#f-titulo").click()
        self.mover(outra, "Agendado")
        uma.locator("#palco tbody tr").get_by_text("Agendado").wait_for()
        uma.bring_to_front()
        uma.locator("#f-titulo").click()
        uma.keyboard.press("Control+z")
        self.avisou(uma, "Esta empresa mudou depois disso, então nada foi desfeito.")
        for pagina in (uma, outra):
            self.recarregar(pagina)
            self.assertEqual(dict(self.na_lista(pagina))["Padaria Trigalume"], "Agendado")
            for nota in ("Ligou de volta", "Gosta de café"):
                self.assertIn(nota, pagina.locator("#f-corpo").inner_text())
        self.assertEqual(self.erros, [])

    def test_a_nota_da_outra_aba_aparece_mesmo_lida_antes_do_aviso(self):
        """Quem está escrevendo relê o que foi gravado a cada pausa. Se a nota da outra aba entrou assim, a tela ainda precisa mostrar."""
        rota = gerar("cheio", empresas()) + "#lista/1/atividade"
        uma, outra = self.abrir(rota), self.abrir(rota)  # em dois navegadores: o que uma grava só chega à outra pelas linhas abaixo
        lance = outra.evaluate("() => { mudar('1', r => r.notes.unshift({ t: Date.now(), text: 'Da outra aba' })); const k = LANCE + lances()[0]; return [k, localStorage.getItem(k)]; }")
        uma.evaluate("([k, v]) => { localStorage.setItem(k, v); atualizar(); }", lance)
        nota = uma.locator("#f-corpo").get_by_text("Da outra aba")
        self.assertEqual(nota.count(), 0, "ainda ninguém redesenhou")
        uma.evaluate("([key]) => dispatchEvent(new StorageEvent('storage', { key }))", lance)
        nota.wait_for()
        self.assertEqual(self.erros, [])

    def test_aba_ocupada_nao_apaga_a_nota_da_outra(self):
        """O navegador demora a contar a uma aba presa numa tarefa o que a outra gravou, e ela grava por cima."""
        rota = gerar("cheio", empresas()) + "#lista/1/atividade"
        nota = "mudar('%s', r => r.notes.unshift({ t: Date.now(), text: '%s' }))"
        for fecha in (False, True):  # a aba que gravou continua aberta, ou fecha antes de a presa acordar
            with self.subTest(fecha=fecha):
                presa = self.abrir(rota)
                contexto, outra = presa.context, self.aba(presa.context, rota)
                presa.evaluate("() => { setTimeout(() => { const ate = performance.now() + 1200; while (performance.now() < ate); %s; }, 50); }"
                               % (nota % (2, "Da aba presa")))
                outra.wait_for_timeout(400)
                outra.evaluate("() => { %s; mover('3', 'ganhou'); }" % (nota % (1, "Da outra aba")))
                if fecha:
                    outra.close()
                presa.locator("#f-corpo").get_by_text("Da outra aba").wait_for()
                if not fecha:
                    outra.evaluate("location.hash = '#lista/2/atividade'")
                    outra.locator("#f-corpo").get_by_text("Da aba presa").wait_for()
                    outra.close()
                depois = self.aba(contexto, rota)
                presa.close()
                for volta in ("com a outra aberta", "sozinha"):
                    self.assertEqual(depois.evaluate("EMPRESAS.flatMap(l => reg(l.id).notes.map(n => n.text)).sort()"), ["Da aba presa", "Da outra aba"], volta)
                    self.assertEqual(depois.evaluate("reg('3').status"), "ganhou", volta)
                    self.recarregar(depois)
                self.assertEqual(self.erros, [])

    def test_colunas_recolhidas_continuam_assim_ao_reabrir(self):
        def recolhidas():
            return pagina.locator(".col.recolhida").evaluate_all("colunas => colunas.map(c => c.dataset.etapa).sort()")
        pagina = self.abrir(gerar("cheio", empresas()) + "#quadro", salvo=andamento())
        self.assertEqual(recolhidas(), ["perdeu", "sem_resposta"])
        for etapa in ("sem_resposta", "ganhou"):  # abre uma e recolhe outra
            pagina.locator(f"[data-acao=recolher][data-qual={etapa}]").click()
        self.assertEqual(recolhidas(), ["ganhou", "perdeu"])
        self.recarregar(pagina)
        self.assertEqual(recolhidas(), ["ganhou", "perdeu"])
        self.assertEqual(self.erros, [])

    def test_voltar_a_pagina_nao_traz_texto_velho_para_a_nota(self):
        """O navegador guarda o que estava digitado e devolve ao voltar. Aqui quem diz o que está na caixa é o CRM."""
        rota = gerar("cheio", empresas()) + "#lista/1/atividade"
        pagina = self.abrir(rota)
        # sem ter a quem perguntar, como em um site sem https, o CRM se desenha antes de o navegador devolver o texto
        pagina.add_init_script("Object.defineProperty(navigator, 'storage', { value: undefined })")
        caixa = "#f-corpo textarea"
        pagina.locator(caixa).fill("Pediu para ligar cedo")
        (PASTA / "fora.html").write_text("<!DOCTYPE html><title>Outra</title>", encoding="utf-8")
        pagina.goto((PASTA / "fora.html").as_uri())
        outra = self.aba(pagina.context, rota)
        self.assertEqual(outra.locator(caixa).input_value(), "Pediu para ligar cedo", "o texto começado continua")
        outra.get_by_role("button", name="Salvar nota").click()
        self.avisou(outra, "Nota salva")
        pagina.evaluate("() => { setTimeout(() => history.back()); }")  # o go_back do Playwright às vezes não percebe que a página já abriu
        pagina.locator("#f-corpo .nota").get_by_text("Pediu para ligar cedo").wait_for()
        self.assertEqual(pagina.locator(caixa).input_value(), "")
        self.assertEqual(self.erros, [])

    def test_andamento_com_outro_nome_de_agencia(self):
        conhecidas = [lead for lead in empresas() if lead["nome"] != "Cerâmica Barroluz"]  # uma das que têm andamento não está nesta lista
        for resposta, ficam in (("Sim, trazer as 17", por_etapa()["ganhou"]), ("Não, manter separado", [])):
            with self.subTest(resposta=resposta):
                chave = "invictus_crm:Nome Antigo"
                pagina = self.abrir(gerar("menor", conhecidas) + "#quadro", salvo=andamento(chave))
                velha, pergunta, janela = self.cru(pagina, chave), pagina.get_by_text("Há andamento com outro nome."), pagina.locator("#janela")
                self.assertEqual(self.na_coluna(pagina, "ganhou"), [])
                pergunta.wait_for()
                pagina.get_by_role("button", name="Conferir").click()
                self.assertIn("com o nome “Nome Antigo”: 17 empresas, uma delas fora desta lista.", janela.inner_text())
                self.assertEqual(sorted(janela.locator(".velhas b").all_inner_texts()), sorted(lead["nome"] for lead in DEMO["leads"] if lead.get("status", "novo") != "novo"))
                janela.get_by_role("button", name=resposta).click()
                for _ in ("na hora", "ao reabrir"):
                    self.assertEqual(sorted(self.na_coluna(pagina, "ganhou")), ficam)
                    self.assertEqual(pergunta.count(), 0)
                    self.recarregar(pagina)
                self.assertEqual(self.cru(pagina, chave), velha)
                self.assertEqual(self.erros, [])

    def test_a_primeira_leitura_espera_o_navegador(self):
        rota = gerar("cheio", empresas()) + "#quadro"
        contexto = self.abrir(rota, salvo=andamento()).context
        contexto.add_init_script(DEMORADO)
        pagina = contexto.new_page()
        pagina.on("pageerror", lambda erro: self.erros.append(str(erro)))
        pagina.goto(rota)
        pagina.keyboard.press("Control+k")  # ainda não abriu: a tecla e o link que já está na página não fazem nada, nem erro
        pagina.locator("[data-acao=conteudo]").evaluate("link => link.click()")
        self.pronta(pagina)
        self.assertGreater(len(self.na_coluna(pagina, "ganhou")), 0)
        self.assertEqual(self.erros, [])

    def test_sem_resposta_do_navegador_abre_assim_mesmo(self):
        rota = gerar("cheio", empresas()) + "#quadro"
        contexto = self.abrir(rota).context
        for jeito in ("undefined", "{ persisted: () => Promise.reject(Error('não')) }", "{ persisted() { throw Error('não'); } }", "{ persisted: () => new Promise(() => {}) }"):
            with self.subTest(jeito=jeito):
                contexto.add_init_script(f"Object.defineProperty(navigator, 'storage', {{ value: {jeito}, configurable: true }})")
                self.aba(contexto, rota)
        self.assertEqual(self.erros, [])

    def test_navegador_sem_espaco_avisa_e_se_recupera(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1/atividade")
        pagina.evaluate("""() => {
          for (let n = 4e6, i = 0; n >= 1;) try { localStorage.setItem(`ocupado-${i++}`, 'x'.repeat(n)); } catch (e) { n = n / 2 | 0; }
        }""")
        aviso = pagina.get_by_text("Este navegador não deixou gravar.")
        for nota, sem_espaco in (("Não coube", True), ("Agora coube", False)):
            pagina.locator("#f-corpo textarea").fill(nota)
            pagina.get_by_role("button", name="Salvar nota").click()
            self.assertEqual(aviso.is_visible(), sem_espaco)
            pagina.evaluate("localStorage.removeItem('ocupado-0')")
        self.recarregar(pagina)
        for nota in ("Não coube", "Agora coube"):
            self.assertIn(nota, pagina.locator("#f-corpo").inner_text())

    def test_navegador_quase_sem_espaco_diz_o_que_fazer(self):
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1/atividade", salvo=andamento())
        pagina.evaluate("""() => {
          const { setItem } = Storage.prototype, [tudo, pouco] = [2, 0].map(n => JSON.stringify(paraGravar(n)).length);
          Storage.prototype.setItem = function (chave, texto) {
            if (!window.sobrouEspaco && texto.length > (tudo + pouco) / 2) throw new DOMException('cheio', 'QuotaExceededError');
            setItem.call(this, chave, texto);
          };
        }""")
        faixa = pagina.get_by_text("Este navegador está quase sem espaço. Use o CRM em uma aba só e salve uma cópia de segurança.")
        for nota, apertado in (("Coube por pouco", True), ("Coube com folga", False)):
            pagina.locator("#f-corpo textarea").fill(nota)
            pagina.get_by_role("button", name="Salvar nota").click()
            self.avisou(pagina, "Nota salva.")
            self.assertEqual(faixa.is_visible(), apertado)
            if apertado:
                copia, _ = self.baixar(pagina, pagina.get_by_role("button", name="Salvar cópia de segurança").click)
                self.assertIn(nota, textos(json.loads(copia)["leads"]["1"]["notes"]))
            pagina.evaluate("window.sobrouEspaco = true")
        self.recarregar(pagina)
        for nota in ("Coube por pouco", "Coube com folga"):
            self.assertIn(nota, pagina.locator("#f-corpo").inner_text())
        self.assertEqual(self.erros, [])

    def test_sem_espaco_nenhum_o_aviso_traz_o_botao_da_copia(self):
        """No celular a ficha cobre a faixa do topo. O aviso não pode dizer que salvou, e a cópia fica a um toque."""
        pagina = self.abrir(gerar("cheio", empresas()) + "#lista/1/atividade", 375, toque=True, salvo=andamento())
        pagina.evaluate("""() => {
          const { setItem } = Storage.prototype;
          Storage.prototype.setItem = function (chave, texto) {
            if (chave.startsWith('invictus_lance:') && !window.sobrouEspaco) throw new DOMException('cheio', 'QuotaExceededError');
            setItem.call(this, chave, texto);
          };
        }""")
        pagina.locator("#f-corpo textarea").fill("Não coube sozinha")
        pagina.get_by_role("button", name="Salvar nota").tap()
        self.avisou(pagina, "Está na tela, mas este navegador ficou sem espaço para guardar com segurança.")
        copia, _ = self.baixar(pagina, pagina.get_by_role("button", name="Salvar cópia agora").tap)
        self.assertIn("Não coube sozinha", textos(json.loads(copia)["leads"]["1"]["notes"]))
        pagina.evaluate("window.sobrouEspaco = true")
        pagina.locator("#f-corpo textarea").fill("Agora coube")
        pagina.get_by_role("button", name="Salvar nota").tap()
        self.avisou(pagina, "Nota salva.")
        self.assertEqual(pagina.evaluate("esperando.size"), 0, "a que esperava também foi guardada")
        self.assertEqual(self.erros, [])

    # ---------- Nuvem ----------

    def test_nuvem_recebe_e_devolve(self):
        nuvem = Nuvem(empresas())
        pagina = self.abrir(gerar("nuvem", empresas(), NA_NUVEM) + "#quadro/1/atividade", nuvem=nuvem)
        situacao, padaria = pagina.locator(".nuvem"), nuvem.linhas["Padaria Trigalume"]
        situacao.get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual(nuvem.gravados, [], "abrir não grava nada")
        self.mover(pagina, "Respondeu")
        situacao.get_by_text("Enviando").wait_for()
        situacao.get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual((len(nuvem.gravados), padaria["status"]), (1, "respondeu"))

        de_la = {"t": 1798113600000, "text": "Fechou por telefone", "type": "note", "msg": "Fechou por telefone"}
        nuvem.no_meio = "Padaria Trigalume", {"status": "ganhou", "notes": [de_la]}
        pagina.locator("#f-corpo textarea").fill("Prefere falar à tarde")
        pagina.get_by_role("button", name="Salvar nota").click()
        situacao.get_by_text("Enviando").wait_for()
        situacao.get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual(padaria["status"], "ganhou")
        ficou = sorted(textos(padaria["notes"]))
        self.assertEqual(ficou, ["Fechou por telefone", "Prefere falar à tarde"], "fica o que os dois fizeram")
        self.assertIn("Fechou por telefone", pagina.locator("#f-corpo").inner_text())
        self.assertIn("Padaria Trigalume", self.na_coluna(pagina, "ganhou"))

        nuvem.no_ar = False
        self.mover(pagina, "Agendado")
        situacao.get_by_text("1 mudança por enviar").wait_for()
        self.recarregar(pagina)
        self.assertIn("Padaria Trigalume", self.na_coluna(pagina, "agendado"), "sem conexão, a mudança fica neste navegador")
        situacao.get_by_text("1 mudança por enviar").wait_for()
        self.assertEqual(padaria["status"], "ganhou")
        nuvem.no_ar = True
        situacao.click()
        situacao.get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual(padaria["status"], "agendado")
        nuvem.no_ar = False
        self.recarregar(pagina)
        situacao.get_by_text("Sem conexão").wait_for()
        self.assertEqual(situacao.inner_text().strip(), "Sem conexão", "sem nada por enviar, nenhum número aparece")

    def test_etapa_mudada_em_dois_computadores_quem_decide_e_a_pessoa(self):
        nuvem = Nuvem(empresas())
        rota = gerar("nuvem", empresas(), NA_NUVEM) + "#quadro/1"
        um, outro = (self.abrir(rota, nuvem=nuvem) for _ in range(2))

        def em_dia(pagina):
            pagina.locator(".nuvem").click()
            pagina.locator(".nuvem").get_by_text("Salvo na nuvem").wait_for()

        em_dia(um), em_dia(outro)
        nuvem.no_ar = False
        self.mover(um, "Ganhou")
        self.mover(outro, "Proposta")
        nuvem.no_ar = True
        em_dia(um), em_dia(outro), em_dia(um)
        for pagina in (um, outro):
            self.assertEqual(self.na_coluna(pagina, "ganhou"), ["Padaria Trigalume"], "enquanto ninguém confere, fica a mais avançada")
            pagina.get_by_text("1 empresa com a etapa em dúvida.").wait_for()
        outro.get_by_role("button", name="Conferir").click()
        outro.locator("#janela").get_by_role("button", name="Padaria Trigalume: Proposta enviada").click()
        self.assertFalse(outro.locator("#janela").is_visible(), "era a única")
        em_dia(outro), em_dia(um)
        for pagina in (um, outro):
            self.assertEqual(self.na_coluna(pagina, "proposta"), ["Padaria Trigalume"])
            self.assertEqual(pagina.get_by_text("com a etapa em dúvida").count(), 0)
        self.assertEqual(nuvem.linhas["Padaria Trigalume"]["status"], "proposta")

    def test_nuvem_zerar(self):
        nuvem = Nuvem(empresas())
        for nome, etapa in (("Oficina Brumazul", "respondeu"), ("Cafeteria Grãoluar", "ganhou")):
            nuvem.gravar(nome, {"status": etapa})
        pagina = self.abrir(gerar("nuvem", empresas(), NA_NUVEM) + "#quadro", nuvem=nuvem)
        pagina.locator(".nuvem").get_by_text("Salvo na nuvem").wait_for()
        nuvem.no_ar = False
        self.menu(pagina, "Zerar o andamento")
        pagina.locator("#janela").get_by_text("Não deu para conferir a nuvem agora. Nada mudou.").wait_for()
        pagina.keyboard.press("Escape")
        nuvem.no_ar = True
        nuvem.gravar("Padaria Trigalume", {"status": "agendado"})  # chegou de outro computador e ainda não apareceu aqui
        self.menu(pagina, "Zerar o andamento")
        zerar = pagina.get_by_role("button", name="Guardar cópia e zerar")
        zerar.wait_for()
        aviso = "3 empresas voltam para Novo, sem notas, datas, histórico nem textos começados, aqui e na nuvem."
        self.assertIn(aviso, pagina.locator("#janela").inner_text())
        copia, _ = self.baixar(pagina, zerar.click)
        self.avisou(pagina, "Andamento zerado.")
        pagina.wait_for_timeout(1500)  # as três sobem juntas, como qualquer mudança
        pagina.locator(".nuvem").get_by_text("Salvo na nuvem").wait_for()
        self.assertEqual({linha["status"] for linha in nuvem.linhas.values()}, {"novo"})
        na_copia = sorted(registro["status"] for registro in json.loads(copia)["leads"].values())
        self.assertEqual(na_copia, ["agendado", "ganhou", "respondeu"], "a cópia leva também o que chegou por último")
        self.assertEqual(len(self.na_coluna(pagina, "novo")), 24)


if __name__ == "__main__":
    unittest.main()
