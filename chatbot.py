"""
Núcleo do chatbot: encapsula o cliente Gemini e a sessão de chat (com histórico).
"""

from typing import List, Optional

from google import genai
from google.genai import types
from mcp import ClientSession

import config


class Chatbot:
    """
    Wrapper simples sobre o SDK `google-genai`.

    Mantém uma sessão de chat com histórico automático. Se sessões MCP forem
    passadas, elas entram em `tools` e o SDK executa as ferramentas
    automaticamente (automatic function calling).
    """

    def __init__(self, mcp_sessions: Optional[List[ClientSession]] = None) -> None:
        # A API key é lida automaticamente das envs GEMINI_API_KEY / GOOGLE_API_KEY.
        self._client = genai.Client()
        self._mcp_sessions = mcp_sessions or []
        self._chat = self._new_chat()

    def _build_config(self) -> types.GenerateContentConfig:
        tools = list(self._mcp_sessions) if self._mcp_sessions else None
        return types.GenerateContentConfig(
            system_instruction=config.SYSTEM_INSTRUCTION,
            tools=tools,
        )

    def _new_chat(self):
        # Cliente async porque as sessões MCP exigem contexto assíncrono.
        return self._client.aio.chats.create(
            model=config.GEMINI_MODEL,
            config=self._build_config(),
        )

    async def send(self, text: str) -> str:
        """Envia uma mensagem do usuário e retorna a resposta do modelo."""
        response = await self._chat.send_message(text)
        return response.text or "(resposta vazia)"

    def reset(self) -> None:
        """Limpa o histórico iniciando uma nova sessão de chat."""
        self._chat = self._new_chat()

    @property
    def model(self) -> str:
        return config.GEMINI_MODEL

    @property
    def mcp_enabled(self) -> bool:
        return bool(self._mcp_sessions)
