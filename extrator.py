#!/usr/bin/env python3
"""
extrator.py
===========

Fase 01: busca empresas no Google Maps, pela Places API (New), e grava um CSV
em `prospects/`, dentro da pasta de trabalho. O merge.py lê esses CSVs.

Uso:
    python extrator.py "academias Belo Horizonte"
    python extrator.py "academias Belo Horizonte" --sem-variacoes
    python extrator.py "academias Belo Horizonte" --avaliacoes

Cada execução faz até quatro consultas: a sua busca e até três sinônimos do
segmento. O Google cobra por consulta. As cotas gratuitas e os preços estão no
Passo 3 do COMO_RODAR.md.
"""

from __future__ import annotations

import argparse
import csv
import re
import sys
import unicodedata
from datetime import date, datetime, timezone

try:
    import requests
except ImportError:
    print("[erro] requests não instalado. Rode: pip install requests")
    sys.exit(1)

from pasta_trabalho import configuracao, pasta_trabalho

URL = "https://places.googleapis.com/v1/places:searchText"

# A consulta inteira é cobrada pela faixa do campo mais caro. O telefone já exige a
# faixa Enterprise, então nota, fotos, site e horário entram sem custo a mais.
CAMPOS = [
    "id", "displayName", "formattedAddress", "primaryTypeDisplayName", "businessStatus", "googleMapsUri",
    "photos", "nationalPhoneNumber", "internationalPhoneNumber", "websiteUri", "rating", "userRatingCount",
    "regularOpeningHours",
]
# Estes dois passam a consulta para a faixa mais cara, Enterprise + Atmosphere.
CAMPOS_AVALIACOES = ["reviews", "editorialSummary"]

COLUNAS = [
    "prioridade", "nome", "telefone", "whatsapp", "celular", "nota", "avaliacoes", "fotos", "nrl", "nrl_class",
    "categoria", "review_recente", "recencia_dias", "qualidade_reviews", "horario", "site", "descricao",
    "endereco", "maps", "score", "motivos",
]

# Outros nomes do mesmo segmento, para achar empresas que a busca original não traz.
SINONIMOS = {
    "espaço de festas": ["salão de festas", "casa de festas", "buffet infantil"],
    "espaço para festas": ["salão de festas", "casa de festas", "buffet infantil"],
    "salão de festas": ["espaço de festas", "casa de festas", "espaço de eventos"],
    "buffet": ["buffet infantil", "espaço de festas", "salão de eventos"],
    "clínica odontológica": ["dentista", "consultório odontológico", "ortodontista"],
    "dentista": ["clínica odontológica", "consultório dentário", "ortodontista"],
    "clínica de estética": ["estética facial", "estética corporal", "clínica de beleza"],
    "pet shop": ["banho e tosa", "clínica veterinária", "pet center"],
    "clínica veterinária": ["veterinário", "hospital veterinário", "pet shop"],
    "salão de beleza": ["barbearia", "cabeleireiro", "estúdio de beleza"],
    "barbearia": ["salão de beleza masculino", "barber shop"],
    "restaurante": ["lanchonete", "pizzaria", "churrascaria"],
    "academia": ["crossfit", "estúdio fitness", "pilates"],
    "hotel": ["pousada", "hostel", "apart hotel"],
    "imobiliária": ["corretor de imóveis", "construtora"],
    "advogado": ["escritório de advocacia", "escritório jurídico"],
    "oficina mecânica": ["auto center", "centro automotivo", "mecânico"],
    "escola": ["colégio", "escola infantil", "creche"],
    "clínica médica": ["consultório médico", "centro médico"],
    "loja de roupas": ["boutique", "moda feminina", "moda masculina"],
    "padaria": ["confeitaria", "panificadora", "doceria"],
    "farmácia": ["drogaria", "farmácia de manipulação"],
    "lavanderia": ["lavanderia self service", "lava e seca"],
    "auto escola": ["centro de formação de condutores", "escola de condução"],
    "floricultura": ["loja de flores", "garden center"],
    "ótica": ["loja de óculos", "ótica digital"],
    "papelaria": ["livraria", "loja de material escolar"],
    "açougue": ["casa de carnes", "boutique de carnes"],
    "clínica de fisioterapia": ["fisioterapeuta", "estúdio de pilates", "clínica de reabilitação"],
    "consultório psicológico": ["psicólogo", "clínica de psicologia", "terapeuta"],
}

ORIENTACAO = {
    400: "Confira a chave em GOOGLE_PLACES_API_KEY, no .env.",
    403: "No Google Cloud, confira se a Places API (New) e o faturamento estão ativos e se a chave pode usar essa API.",
    429: "A cota acabou por enquanto. Se você limitou as consultas por dia, ela volta no dia seguinte.",
}


def sem_acento(texto: str) -> str:
    decomposto = unicodedata.normalize("NFD", texto.lower())
    return "".join(letra for letra in decomposto if not unicodedata.combining(letra))


def variacoes(busca: str) -> list[str]:
    """A busca original e até três versões com um sinônimo no lugar do segmento."""
    simples = sem_acento(busca)
    for termo in sorted(SINONIMOS, key=len, reverse=True):
        # Aceita o plural de cada palavra e a escrita junta: "clínicas odontológicas", "autoescolas".
        padrao = r"\s*".join(f"{re.escape(palavra)}s?" for palavra in sem_acento(termo).split())
        achado = re.search(rf"\b{padrao}\b", simples)
        if achado:
            antes, depois = busca[:achado.start()], busca[achado.end():]
            trocas = [f"{antes}{sinonimo}{depois}" for sinonimo in SINONIMOS[termo]
                      if sem_acento(sinonimo) not in simples]
            return [busca, *trocas[:3]]
    return [busca]


def buscar(consultas: list[str], chave: str, campos: list[str]) -> tuple[list[dict], int]:
    """Faz as consultas e junta as empresas sem repetir. Devolve também quantas o Google respondeu."""
    empresas: dict[str, dict] = {}
    respondidas = 0
    for consulta in consultas:
        try:
            resposta = requests.post(
                URL,
                headers={"X-Goog-Api-Key": chave, "X-Goog-FieldMask": ",".join(f"places.{c}" for c in campos)},
                json={"textQuery": consulta, "languageCode": "pt-BR", "pageSize": 20},
                timeout=30,
            )
            dados = resposta.json()
        except requests.RequestException as exc:
            print(f'[aviso] sem resposta do Google para "{consulta}" ({type(exc).__name__}). Confira a internet.')
            continue
        if not resposta.ok:
            # O Google às vezes repete a chave na mensagem de erro.
            motivo = str((dados.get("error") or {}).get("message", "")).replace(chave, "[chave]")
            print(f"[erro] o Google não aceitou a consulta (HTTP {resposta.status_code}): {motivo}")
            if resposta.status_code in ORIENTACAO:
                print(f"       {ORIENTACAO[resposta.status_code]}")
                break
            continue
        respondidas += 1
        lugares = dados.get("places", [])
        novos = {lugar["id"]: lugar for lugar in lugares if lugar["id"] not in empresas}
        empresas.update(novos)
        print(f'  "{consulta}": {len(lugares)} empresas, {len(novos)} novas')
    return list(empresas.values()), respondidas


def faixa(valor, degraus, abaixo):
    """Resultado do primeiro degrau que o valor alcança. Os degraus vão do maior para o menor."""
    return next((resultado for minimo, resultado in degraus if valor >= minimo), abaixo)


def contato(lugar: dict) -> dict:
    """Telefone como o Google mostra e, quando pode ter WhatsApp, o número completo."""
    telefone = lugar.get("nationalPhoneNumber") or lugar.get("internationalPhoneNumber") or ""
    # O formato internacional separa o 55 do Brasil do DDD 55, do Rio Grande do Sul.
    numero = re.sub(r"\D", "", lugar.get("internationalPhoneNumber") or "")
    # 55, DDD e 8 ou 9 dígitos: ficam de fora 0800, 4004 e telefones de outros países.
    brasileiro = re.fullmatch(r"55[1-9]{2}(9?)\d{8}", numero)
    if not telefone:
        tipo = "Sem telefone"
    else:
        tipo = "Sim" if brasileiro and brasileiro[1] else "Fixo"
    return {"telefone": telefone, "whatsapp": numero if brasileiro else "", "celular": tipo}


def resumo_das_avaliacoes(lugar: dict) -> dict:
    """Data e qualidade das avaliações. O Google devolve até cinco, por relevância e não por data."""
    avaliacoes = lugar.get("reviews", [])
    datas = [date.fromisoformat(a["publishTime"][:10]) for a in avaliacoes if a.get("publishTime")]
    mais_recente = max(datas, default=None)
    if avaliacoes:
        tamanho = sum(len((a.get("text") or {}).get("text", "")) for a in avaliacoes) / len(avaliacoes)
        qualidade = faixa(tamanho, [(80, "detalhado"), (20, "moderado"), (1, "genérico")], "sem texto")
    else:
        qualidade = "sem avaliações"
    return {
        "review_recente": f"{mais_recente:%d/%m/%Y}" if mais_recente else "",
        "recencia_dias": (datetime.now(timezone.utc).date() - mais_recente).days if mais_recente else "",
        "qualidade_reviews": qualidade,
    }


def estimar_nrl(empresa: dict, com_avaliacoes: bool) -> float:
    """Nota de Reputação Local, de 0 a 10: média ponderada só dos sinais pedidos ao Google."""
    perfil = faixa(empresa["fotos"], [(10, 3), (5, 2), (1, 1)], 0)
    perfil += 2 * bool(empresa["site"]) + 2 * (empresa["horario"] == "Sim") + bool(empresa["categoria"])
    perfil_maximo = 8
    if com_avaliacoes:
        perfil += 2 * bool(empresa["descricao"])
        perfil_maximo = 10

    pilares = [  # (pontos de 0 a 10, peso)
        (faixa(empresa["nota"] or 0, [(4.8, 10), (4.5, 9), (4, 7), (3.5, 5), (0.1, 3)], 0), 1.5),
        (faixa(empresa["avaliacoes"], [(200, 10), (100, 8), (50, 7), (30, 5), (10, 3), (1, 1)], 0), 2),
        (perfil * 10 / perfil_maximo, 1),
    ]
    if com_avaliacoes:
        dias = empresa["recencia_dias"]
        recencia = 2 if dias == "" else faixa(-dias, [(-7, 10), (-30, 8), (-90, 6), (-180, 4)], 2)
        qualidade = {"detalhado": 9, "moderado": 7, "genérico": 4, "sem texto": 2, "sem avaliações": 0}
        pilares += [(recencia, 1.5), (qualidade[empresa["qualidade_reviews"]], 1)]
    return round(sum(pontos * peso for pontos, peso in pilares) / sum(peso for _, peso in pilares), 1)


def oportunidades(empresa: dict, com_avaliacoes: bool) -> list[tuple[int, str]]:
    """Pontos e motivos. Quanto mais fraco o perfil no Google, melhor o prospect."""
    nrl, total, fotos = empresa["nrl"], empresa["avaliacoes"], empresa["fotos"]
    sinais = []
    if nrl < 7.5:
        sinais.append((30 if nrl < 4 else 20 if nrl < 6 else 10, f"NRL {nrl}"))
    if total < 30:
        sinais.append((25 if total == 0 else 20 if total < 10 else 10, f"Poucas avaliações ({total})"))
        if (empresa["nota"] or 0) >= 4.5:
            sinais.append((15, "Boa nota e pouca visibilidade"))
    if fotos < 5:
        sinais.append((15 if fotos == 0 else 10, f"Poucas fotos ({fotos})"))
    if not empresa["site"]:
        sinais.append((5, "Sem site"))
    if com_avaliacoes:
        dias = empresa["recencia_dias"]
        if dias != "" and dias > 90:
            sinais.append((15 if dias > 180 else 10, f"Avaliação mais recente há {dias} dias"))
        if not empresa["descricao"]:
            sinais.append((5, "Sem descrição"))
    return sinais


def analisar(lugar: dict, com_avaliacoes: bool) -> dict:
    """Transforma uma empresa do Google em uma linha do CSV."""
    empresa = {
        **dict.fromkeys(COLUNAS, ""),
        **contato(lugar),
        "nome": lugar.get("displayName", {}).get("text", ""),
        "nota": lugar.get("rating", ""),
        "avaliacoes": lugar.get("userRatingCount", 0),
        "fotos": len(lugar.get("photos", [])),  # o Google devolve no máximo dez
        "categoria": lugar.get("primaryTypeDisplayName", {}).get("text", ""),
        "horario": "Sim" if lugar.get("regularOpeningHours", {}).get("periods") else "Não",
        "site": lugar.get("websiteUri", ""),
        "endereco": lugar.get("formattedAddress", ""),
        "maps": lugar.get("googleMapsUri", ""),
    }
    if com_avaliacoes:
        empresa["descricao"] = lugar.get("editorialSummary", {}).get("text", "")
        empresa.update(resumo_das_avaliacoes(lugar))
    empresa["nrl"] = estimar_nrl(empresa, com_avaliacoes)
    empresa["nrl_class"] = faixa(empresa["nrl"], [(9, "Excelente"), (7, "Boa"), (5, "Frágil")], "Crítica")
    sinais = oportunidades(empresa, com_avaliacoes)
    empresa["score"] = sum(pontos for pontos, _ in sinais)
    empresa["motivos"] = "; ".join(motivo for _, motivo in sinais)
    empresa["prioridade"] = faixa(empresa["score"], [(50, "ALTA"), (25, "MÉDIA")], "BAIXA")
    return empresa


def main() -> int:
    parser = argparse.ArgumentParser(description="Busca empresas no Google Maps e grava um CSV em prospects/.")
    parser.add_argument("busca", nargs="+", help='segmento e cidade, como "academias Belo Horizonte"')
    parser.add_argument("--sem-variacoes", action="store_true",
                        help="faz uma consulta só, sem buscar também por sinônimos do segmento")
    parser.add_argument("--avaliacoes", action="store_true",
                        help="pede também avaliações e descrição, em uma faixa de preço mais cara do Google")
    args = parser.parse_args()
    busca = unicodedata.normalize("NFC", " ".join(" ".join(args.busca).split()))

    chave = configuracao("GOOGLE_PLACES_API_KEY")
    if not chave:
        print("[erro] falta a chave do Google. Preencha GOOGLE_PLACES_API_KEY no .env.")
        print("       O COMO_RODAR.md mostra como criar a chave.")
        return 1

    nome = re.sub(r"[^\w-]+", "_", busca).strip("_")[:100]
    destino = pasta_trabalho() / "prospects" / f"{date.today():%Y-%m-%d}_{nome}.csv"
    try:
        # Confere antes de gastar consultas: o Excel aberto no arquivo impede a gravação.
        destino.parent.mkdir(exist_ok=True)
        if destino.exists():
            destino.open("r+").close()
    except OSError as exc:
        print(f"[erro] não foi possível gravar em {destino}: {exc.strerror}")
        print("       Se o arquivo estiver aberto no Excel, feche e rode de novo.")
        return 1

    print("Buscando no Google Maps:")
    lugares, respondidas = buscar(
        [busca] if args.sem_variacoes else variacoes(busca),
        chave,
        CAMPOS + CAMPOS_AVALIACOES if args.avaliacoes else CAMPOS,
    )
    if not respondidas:
        print("[erro] nenhuma consulta foi respondida. Nada foi gravado.")
        return 1

    empresas = [analisar(lugar, args.avaliacoes) for lugar in lugares
                if lugar.get("businessStatus") != "CLOSED_PERMANENTLY"]
    empresas.sort(key=lambda empresa: -empresa["score"])
    print(f"\nConsultas respondidas pelo Google: {respondidas}")
    if not empresas:
        print("[aviso] nenhuma empresa encontrada. Tente outro termo ou uma cidade vizinha.")
        return 0

    with destino.open("w", encoding="utf-8-sig", newline="") as fh:
        writer = csv.DictWriter(fh, fieldnames=COLUNAS)
        writer.writeheader()
        writer.writerows(empresas)

    celulares = sum(empresa["celular"] == "Sim" for empresa in empresas)
    altas = sum(empresa["prioridade"] == "ALTA" for empresa in empresas)
    print(f"Empresas encontradas: {len(empresas)} ({celulares} com celular, {altas} com prioridade alta)")
    for posicao, empresa in enumerate(empresas[:10], 1):
        print(f"  {posicao:2d}. {empresa['prioridade']:5s} | {empresa['nome'][:45]:45s} | "
              f"{empresa['telefone'] or 'sem telefone'} | {empresa['motivos']}")
    print(f"\nCSV salvo: {destino}")
    return 0


if __name__ == "__main__":
    if sys.platform == "win32":
        sys.stdout.reconfigure(encoding="utf-8", errors="replace")
    sys.exit(main())
