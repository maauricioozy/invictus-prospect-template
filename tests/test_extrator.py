"""Extrator da Fase 01 com respostas simuladas do Google.

Nenhuma chamada sai do computador e nenhuma cota é gasta.
"""

from __future__ import annotations

import contextlib
import csv
import io
import json
import os
import sys
import tempfile
import unittest
from datetime import datetime, timedelta, timezone
from pathlib import Path
from unittest import mock

import requests

import extrator
from consolidate_v2 import cidade_e_bairro
from fase_sync_supabase import montar_payload_insert, montar_payload_update

CHAVE = "chave-secreta-de-teste"


def resposta(status, corpo):
    r = requests.Response()
    r.status_code = status
    r._content = json.dumps(corpo).encode()
    return r


def lugares(*itens):
    return resposta(200, {"places": list(itens)})


def recusa(status, mensagem):
    return resposta(status, {"error": {"code": status, "message": mensagem}})


def lugar(identificador, **outros):
    return {"id": identificador, "displayName": {"text": f"Empresa {identificador}"},
            "formattedAddress": "Rua Um, 1 - Centro, Recife - PE, 50000-000, Brasil",
            "nationalPhoneNumber": "(81) 90000-0001", "internationalPhoneNumber": "+55 81 90000-0001",
            "businessStatus": "OPERATIONAL", **outros}


class ExtratorTests(unittest.TestCase):
    def setUp(self):
        temporaria = tempfile.TemporaryDirectory()
        self.addCleanup(temporaria.cleanup)
        self.prospects = Path(temporaria.name) / "prospects"
        self.ambiente = {"PASTA_TRABALHO": temporaria.name, "GOOGLE_PLACES_API_KEY": CHAVE}

    def rodar(self, *argumentos, google=(), codigo=0):
        """Roda o extrator com as respostas do Google, em ordem. Guarda os pedidos e devolve o que ele mostrou."""
        tela = io.StringIO()
        with (mock.patch.dict(os.environ, self.ambiente),
              mock.patch.object(sys, "argv", ["extrator.py", *argumentos]),
              mock.patch.object(extrator.requests, "post", side_effect=list(google)) as post,
              contextlib.redirect_stdout(tela)):
            self.assertEqual(extrator.main(), codigo, tela.getvalue())
        self.pedidos = [(pedido.args[0], pedido.kwargs) for pedido in post.call_args_list]
        self.assertNotIn(CHAVE, tela.getvalue())
        return tela.getvalue()

    def linhas(self):
        (arquivo,) = self.prospects.glob("*.csv")
        with arquivo.open(encoding="utf-8-sig", newline="") as fh:
            return list(csv.DictReader(fh))

    def test_consulta_padrao_fica_na_faixa_economica(self):
        self.rodar("certificado digital Recife", google=[lugares(lugar("a"))])
        [(url, pedido)] = self.pedidos
        self.assertEqual(url, "https://places.googleapis.com/v1/places:searchText")
        self.assertEqual(pedido["headers"]["X-Goog-Api-Key"], CHAVE)
        self.assertEqual(pedido["json"],
                         {"textQuery": "certificado digital Recife", "languageCode": "pt-BR", "pageSize": 20})
        self.assertEqual(set(pedido["headers"]["X-Goog-FieldMask"].split(",")), {
            "places.id", "places.displayName", "places.formattedAddress", "places.primaryTypeDisplayName",
            "places.businessStatus", "places.googleMapsUri", "places.photos", "places.nationalPhoneNumber",
            "places.internationalPhoneNumber", "places.websiteUri", "places.rating", "places.userRatingCount",
            "places.regularOpeningHours"})

    def test_avaliacoes_e_descricao_so_quando_pedidas(self):
        ha_200_dias = (datetime.now(timezone.utc) - timedelta(days=200)).strftime("%Y-%m-%dT%H:%M:%S.123456789Z")
        completa = lugar("a", rating=4.9, userRatingCount=2, editorialSummary={"text": "Academia de bairro"},
                         reviews=[{"publishTime": "2020-01-01T10:00:00Z", "text": {"text": "Muito bom"}},
                                  {"publishTime": ha_200_dias}])
        self.rodar("certificado digital Recife", "--avaliacoes", google=[lugares(completa)])
        mascara = self.pedidos[0][1]["headers"]["X-Goog-FieldMask"].split(",")
        self.assertEqual(mascara[-2:], ["places.reviews", "places.editorialSummary"])
        [com] = self.linhas()
        self.assertEqual((com["recencia_dias"], com["qualidade_reviews"], com["descricao"]),
                         ("200", "genérico", "Academia de bairro"))
        self.assertIn("há 200 dias", com["motivos"])

        self.rodar("certificado digital Recife", google=[lugares(lugar("a"))])
        [sem] = self.linhas()
        self.assertEqual(list(sem), list(com))  # o merge.py junta CSVs dos dois modos
        self.assertEqual((sem["recencia_dias"], sem["qualidade_reviews"], sem["descricao"]), ("", "", ""))

    def test_variacoes_trocam_so_o_segmento(self):
        casos = {
            "academias Belo Horizonte": ["crossfit Belo Horizonte", "estúdio fitness Belo Horizonte",
                                         "pilates Belo Horizonte"],
            "Clinicas Odontologicas Nova Lima": ["dentista Nova Lima", "consultório odontológico Nova Lima",
                                                 "ortodontista Nova Lima"],
            "autoescola Recife": ["centro de formação de condutores Recife", "escola de condução Recife"],
            "buffet infantil Contagem": ["espaço de festas infantil Contagem", "salão de eventos infantil Contagem"],
            "clínica capilar Recife": [],
        }
        for busca, esperadas in casos.items():
            with self.subTest(busca):
                self.assertEqual(extrator.variacoes(busca), [busca, *esperadas])

    def test_sinonimos_somam_empresas_sem_repetir(self):
        saida = self.rodar("advogado", "Recife", google=[
            lugares(lugar("a"), lugar("b")), lugares(lugar("b"), lugar("c")),
            lugares(lugar("d", businessStatus="CLOSED_PERMANENTLY"))])
        self.assertEqual([p["json"]["textQuery"] for _, p in self.pedidos],
                         ["advogado Recife", "escritório de advocacia Recife", "escritório jurídico Recife"])
        self.assertEqual([linha["nome"] for linha in self.linhas()], ["Empresa a", "Empresa b", "Empresa c"])
        self.assertIn("Consultas respondidas pelo Google: 3", saida)

    def test_sem_variacoes_faz_uma_consulta(self):
        self.rodar("academias Recife", "--sem-variacoes", google=[lugares(lugar("a"))])
        self.assertEqual(len(self.pedidos), 1)

    def test_telefones(self):
        casos = {
            "+55 31 90000-0001": ("5531900000001", "Sim"),
            "+55 55 90000-0001": ("5555900000001", "Sim"),  # DDD 55, Rio Grande do Sul
            "+55 55 3000-0000": ("555530000000", "Fixo"),
            "+55 800 000 0000": ("", "Fixo"),
            "+55 4000-0000": ("", "Fixo"),
            "+1 202-555-0100": ("", "Fixo"),
        }
        for telefone, (whatsapp, celular) in casos.items():
            with self.subTest(telefone):
                contato = extrator.contato({"internationalPhoneNumber": telefone, "nationalPhoneNumber": "local"})
                self.assertEqual(contato, {"telefone": "local", "whatsapp": whatsapp, "celular": celular})
        self.assertEqual(extrator.contato({}), {"telefone": "", "whatsapp": "", "celular": "Sem telefone"})

    def test_perfil_fraco_vem_antes_do_forte(self):
        forte = lugar("forte", rating=4.9, userRatingCount=300, photos=[{}] * 10, websiteUri="https://exemplo.test",
                      regularOpeningHours={"periods": [{}]}, primaryTypeDisplayName={"text": "Academia"})
        self.rodar("certificado digital Recife", google=[lugares(forte, lugar("fraco"))])
        fraco, forte = self.linhas()
        self.assertEqual((fraco["nome"], fraco["prioridade"], fraco["nota"], fraco["nrl"]),
                         ("Empresa fraco", "ALTA", "", "0.0"))
        self.assertEqual((forte["prioridade"], forte["score"], forte["nrl"], forte["motivos"]), ("BAIXA", "0", "10.0", ""))

    def test_sem_chave_nao_consulta_o_google(self):
        self.ambiente["GOOGLE_PLACES_API_KEY"] = ""
        self.assertIn("GOOGLE_PLACES_API_KEY", self.rodar("academias Recife", codigo=1))
        self.assertEqual(self.pedidos, [])

    def test_recusa_do_google_mostra_o_motivo_e_para(self):
        casos = {400: "Confira a chave", 403: "Places API (New)", 429: "cota"}
        for status, orientacao in casos.items():
            with self.subTest(status):
                saida = self.rodar("academias Recife", google=[recusa(status, f"Motivo de api_key:{CHAVE}")], codigo=1)
                self.assertIn("Motivo de api_key:[chave]", saida)
                self.assertIn(orientacao, saida)
                self.assertEqual(len(self.pedidos), 1)
                self.assertEqual(list(self.prospects.glob("*")), [])

    def test_falha_no_meio_guarda_o_que_ja_veio(self):
        pagina_de_erro = requests.Response()
        pagina_de_erro.status_code, pagina_de_erro._content = 502, b"<html>Bad Gateway</html>"
        saida = self.rodar("academias Recife", google=[
            requests.ConnectionError(), pagina_de_erro, lugares(lugar("a")), recusa(429, "Quota exceeded")])
        self.assertEqual([linha["nome"] for linha in self.linhas()], ["Empresa a"])
        self.assertEqual(saida.count("[aviso] sem resposta do Google"), 2)
        self.assertIn("Consultas respondidas pelo Google: 1", saida)

    def test_busca_sem_resultado_nao_grava_csv(self):
        self.assertIn("nenhuma empresa encontrada", self.rodar("certificado digital Recife", google=[resposta(200, {})]))
        self.assertEqual(list(self.prospects.glob("*")), [])

    def test_arquivo_bloqueado_para_antes_de_gastar(self):
        self.rodar("certificado digital Recife", google=[lugares(lugar("a"))])
        with mock.patch.object(Path, "open", side_effect=PermissionError(13, "Permission denied")):
            self.assertIn("Excel", self.rodar("certificado digital Recife", codigo=1))
        self.assertEqual(self.pedidos, [])


class EnderecoTests(unittest.TestCase):
    def test_cidade_e_bairro_no_formato_do_google(self):
        casos = {
            "Rua Um, 10 - Centro, Recife - PE, 50000-000, Brasil": ("Recife", "Centro"),
            "Av. Dois, 20 - Loja 3 - Boa Viagem, Recife - PE, 50000-000, Brasil": ("Recife", "Boa Viagem"),
            "Edifício Sol - MG, Rua Três, 30 - Centro, Juiz de Fora - MG, 36000-000, Brasil": ("Juiz de Fora", "Centro"),
            "Rua Quatro, 40, Embu-Guaçu - SP, 06900-000, Brasil": ("Embu-Guaçu", ""),
            "Contagem - MG, 32000-000, Brasil": ("Contagem", ""),
            "Endereço em outro formato": ("", ""),  # sem reconhecer, não inventa
            "": ("", ""),
        }
        for endereco, esperado in casos.items():
            with self.subTest(endereco):
                self.assertEqual(cidade_e_bairro(endereco), esperado)


class WhatsappNaoVerificadoTests(unittest.TestCase):
    def test_sincronizacao_nao_troca_sem_resposta_por_nao(self):
        lead = {"nome": "Empresa", "whatsapp_ativo": None}
        self.assertIsNone(montar_payload_insert(lead, "Agência", "geral")["whatsapp_ativo"])
        self.assertNotIn("whatsapp_ativo", montar_payload_update(lead))
        self.assertIs(montar_payload_update({**lead, "whatsapp_ativo": False})["whatsapp_ativo"], False)


if __name__ == "__main__":
    unittest.main()
