"""Configuração do provedor XAI para rascunhos."""

import os

from .responses_adapter import ResponsesAdapter


class XAIResponsesAdapter(ResponsesAdapter):
    def __init__(self, model: str | None = None) -> None:
        from openai import OpenAI

        key = os.getenv("XAI_API_KEY")
        if not key or not key.strip():
            raise ValueError("XAI_API_KEY não configurada no .env ou no ambiente.")
        self.model = model or os.getenv("XAI_MODEL") or "grok-4.7"
        self._client = OpenAI(api_key=key, base_url="https://api.x.ai/v1")
