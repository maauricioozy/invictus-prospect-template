from __future__ import annotations

import json
import unittest

from build_html_v2 import dados_da_nuvem, dados_js, merge_outreach, preencher, texto_js


class BuildTests(unittest.TestCase):
    def test_merge_outreach_matches_lead_id(self):
        data = {"leads": [{"id": 1, "nome": "A"}, {"id": 2, "nome": "B"}]}
        outreach = {
            "leads": [
                {
                    "lead_id": 2,
                    "lead_name": "B",
                    "context_hash": "abc",
                    "generated_at": "2026-09-17T00:00:00Z",
                    "drafts": [{"variant": "direta", "message": "Olá"}],
                }
            ]
        }
        self.assertEqual(merge_outreach(data, outreach), 1)
        self.assertNotIn("outreach_drafts", data["leads"][0])
        self.assertEqual(data["leads"][1]["outreach_context_hash"], "abc")

    def test_merge_without_file_is_noop(self):
        data = {"leads": [{"id": 1}]}
        self.assertEqual(merge_outreach(data, None), 0)
        self.assertEqual(data, {"leads": [{"id": 1}]})

    def test_rascunho_antigo_nao_vai_para_a_empresa_que_ficou_com_o_numero(self):
        rascunho = {"lead_id": 1, "lead_name": "Padaria Trigalume", "context_hash": "abc",
                    "drafts": [{"variant": "direta", "message": "Vi o pão de fermentação natural de vocês."}]}
        renumerada = {"leads": [{"id": 1, "nome": "Oficina Brumazul"}, {"id": 2, "nome": "Padaria Trigalume"}]}
        self.assertEqual(merge_outreach(renumerada, {"leads": [rascunho]}), 0)
        self.assertEqual(renumerada["leads"][0], {"id": 1, "nome": "Oficina Brumazul"})
        mesma = {"leads": [{"id": 1, "nome": "Padaria Trigalume"}]}
        self.assertEqual(merge_outreach(mesma, {"leads": [rascunho]}), 1)
        self.assertEqual(mesma["leads"][0]["outreach_drafts"], rascunho["drafts"])
        sem_nome = {campo: valor for campo, valor in rascunho.items() if campo != "lead_name"}
        self.assertEqual(merge_outreach({"leads": [{"id": 1, "nome": "Padaria Trigalume"}]}, {"leads": [sem_nome]}), 0, "sem o nome, não dá para saber de quem é")

    def test_endereco_e_chave_da_nuvem_so_vao_completos(self):
        tudo = {"SUPABASE_URL": "https://exemplo.supabase.co", "SUPABASE_ANON_KEY": "chave-de-mentira-bem-comprida", "AGENCIA": "Minha"}
        self.assertEqual(dados_da_nuvem(tudo), (tudo["SUPABASE_URL"], tudo["SUPABASE_ANON_KEY"]))
        for falta in ({"AGENCIA": " "}, {"SUPABASE_URL": ""}, {"SUPABASE_URL": "exemplo.supabase.co"}, {"SUPABASE_URL": "https://"},
                      {"SUPABASE_ANON_KEY": ""}, {"SUPABASE_ANON_KEY": "cole-aqui"}):
            with self.subTest(falta=falta):
                self.assertEqual(dados_da_nuvem({**tudo, **falta}), ("", ""))

    def test_texto_de_empresa_nao_fecha_o_script(self):
        nome = "Bar </script><script>alert(1)</script> <!-- & Cia"
        pronto = dados_js({"leads": [{"nome": nome}]})
        self.assertNotIn("<", pronto)
        self.assertEqual(json.loads(pronto)["leads"][0]["nome"], nome)

    def test_texto_do_env_fica_entre_aspas(self):
        self.assertEqual(texto_js("Caixa d'Água & Filhos"), r"Caixa d\'Água & Filhos")
        self.assertEqual(texto_js("C:\\"), r"C:\\")
        self.assertEqual(texto_js("a</script>\r\nb"), r"a\u003c/script>\nb")

    def test_nome_de_empresa_igual_a_um_campo_continua_igual(self):
        pronto = preencher("__LEADS_DATA__ | __AGENCIA__", {"__LEADS_DATA__": "Loja __AGENCIA__", "__AGENCIA__": r"a\1b"})
        self.assertEqual(pronto, r"Loja __AGENCIA__ | a\1b")


if __name__ == "__main__":
    unittest.main()
