import io
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

import generate_outreach as cli
from outreach.models import CampaignConfig, DraftBatch
from outreach.responses_adapter import SYSTEM_PROMPT


class ProviderTests(unittest.TestCase):
    def test_selection(self):
        for env, flags, expected in [
            ({}, [], "openai"),
            ({"OUTREACH_PROVIDER": "xai"}, [], "xai"),
            ({"OUTREACH_PROVIDER": "xai"}, ["--provider", "openai"], "openai"),
        ]:
            with self.subTest(env=env, flags=flags), patch.dict(os.environ, env, clear=True):
                with patch("sys.argv", ["cli", *flags]):
                    self.assertEqual(cli.parse_args().provider, expected)

    @patch("openai.OpenAI")
    def test_xai_response(self, client):
        config = CampaignConfig(company_name="Exemplo", offer="Livro", audience="Leitores")
        batch = DraftBatch(candidates=[
            dict(variant=name, message="Olá!", evidence_ids=["nome"], rationale="Teste")
            for name in ("direta", "gancho_real", "diagnostica")
        ])
        with patch.dict(os.environ, {"XAI_API_KEY": "teste"}, clear=True):
            adapter = cli.PROVIDERS["xai"]()
            self.assertEqual(adapter.model, "grok-4.7")
            client.assert_called_once_with(api_key="teste", base_url="https://api.x.ai/v1")
            os.environ["XAI_MODEL"] = "modelo-do-ambiente"
            self.assertEqual(cli.PROVIDERS["xai"]().model, "modelo-do-ambiente")
            self.assertEqual(cli.PROVIDERS["xai"]("modelo-da-cli").model, "modelo-da-cli")
        parse = client.return_value.responses.parse
        parse.return_value.output_parsed = batch
        self.assertIs(adapter.generate({}, config), batch)
        self.assertIs(parse.call_args.kwargs["text_format"], DraftBatch)
        self.assertEqual(parse.call_args.kwargs["model"], adapter.model)
        self.assertEqual(parse.call_args.kwargs["input"][0]["content"], SYSTEM_PROMPT)
        parse.return_value.output_parsed = None
        with self.assertRaisesRegex(RuntimeError, "saída estruturada"):
            adapter.generate({}, config)

    @patch("openai.OpenAI")
    @patch("generate_outreach.load_dotenv")
    def test_keys_and_dry_run(self, dotenv, client):
        for provider in cli.PROVIDERS:
            key = provider.upper() + "_API_KEY"
            args = ["cli", "--provider", provider, "--leads", "examples/leads_demo.json",
                    "--campaign", "outreach_campaign.example.json"]
            with self.subTest(provider=provider), patch.dict(os.environ, {}, clear=True):
                with patch("sys.argv", args), redirect_stdout(io.StringIO()) as output:
                    self.assertEqual(cli.main(), 1)
                    self.assertIn(key, output.getvalue())
                with patch("sys.argv", args + ["--dry-run"]), redirect_stdout(io.StringIO()):
                    self.assertEqual(cli.main(), 0)
        client.assert_not_called()
