"""Configuração do provedor OpenAI para rascunhos."""

import os

from .responses_adapter import ResponsesAdapter


class OpenAIResponsesAdapter(ResponsesAdapter):
    def __init__(self, model: str | None = None) -> None:
        from openai import OpenAI

        key = os.getenv("OPENAI_API_KEY")
        if not key or not key.strip():
            raise ValueError("OPENAI_API_KEY não configurada no .env ou no ambiente.")
        self.model = model or os.getenv("OPENAI_MODEL") or "gpt-5.6-luna"
        self._client = OpenAI(api_key=key)
