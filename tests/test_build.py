from __future__ import annotations

import json
import unittest

from build_html_v2 import dados_js, merge_outreach, preencher, texto_js


class BuildTests(unittest.TestCase):
    def test_merge_outreach_matches_lead_id(self):
        data = {"leads": [{"id": 1, "nome": "A"}, {"id": 2, "nome": "B"}]}
        outreach = {
            "leads": [
                {
                    "lead_id": 2,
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
