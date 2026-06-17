"""
Núcleo do chatbot: encapsula o cliente Gemini e a sessão de chat (com histórico).
"""

import asyncio
from typing import Callable, List, Optional

from google import genai
from google.genai import errors, types
from mcp import ClientSession

import config

# Mensagens amigáveis exibidas durante a obtenção da resposta.
MSG_PENSANDO = "Pensando..."
MSG_SEM_MCP = "Respondendo diretamente (sem uso de MCP)..."
MSG_INSTABILIDADE = (
    "Estamos passando por instabilidade no momento, essa resposta pode demorar um pouco."
)
MSG_FALHA_FINAL = (
    "Desculpe, não foi possível obter a resposta no momento. "
    "Por favor, tente novamente mais tarde."
)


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

    async def send(
        self, text: str, on_status: Optional[Callable[[str], None]] = None
    ) -> str:
        """Envia uma mensagem do usuário e retorna a resposta do modelo.

        `on_status`, se fornecido, recebe mensagens amigáveis de progresso
        ("Pensando...", avisos de retry etc.) para dar transparência ao usuário.
        """
        notify = on_status or (lambda _m: None)
        notify(MSG_PENSANDO)
        return await self._enviar_com_retry(text, notify)

    async def _enviar_com_retry(self, text: str, notify: Callable[[str], None]) -> str:
        """Envia a mensagem com retry e backoff em caso de instabilidade (503)."""
        avisou_instabilidade = False

        for tentativa in range(1, config.RETRY_MAX_TENTATIVAS + 1):
            if tentativa > 1:
                notify(
                    f"Tentando novamente... "
                    f"(tentativa {tentativa} de {config.RETRY_MAX_TENTATIVAS})"
                )
            try:
                response = await self._chat.send_message(text)
                if not self._usou_mcp(response):
                    notify(MSG_SEM_MCP)
                return self._extrair_texto(response)
            except errors.ServerError as e:
                # Só tratamos "high demand" (503). Outros erros sobem para o main.
                if getattr(e, "code", None) != 503:
                    raise
                if not avisou_instabilidade:
                    notify(MSG_INSTABILIDADE)
                    avisou_instabilidade = True
                if tentativa < config.RETRY_MAX_TENTATIVAS:
                    await asyncio.sleep(config.RETRY_BACKOFF_SEGUNDOS[tentativa - 1])

        # Esgotaram-se as tentativas.
        return MSG_FALHA_FINAL

    @staticmethod
    def _usou_mcp(response) -> bool:
        """True se alguma MCP Tool foi acionada nesta resposta."""
        historico = getattr(response, "automatic_function_calling_history", None) or []
        for item in historico:
            for part in (getattr(item, "parts", None) or []):
                if getattr(part, "function_call", None):
                    return True
        return False

    @staticmethod
    def _extrair_texto(response) -> str:
        """Extrai o texto da resposta, com fallback para as parts do candidato."""
        if response.text:
            return response.text

        # O acessor .text pode vir vazio quando há parts não-textuais misturadas.
        partes = []
        for cand in (response.candidates or []):
            content = getattr(cand, "content", None)
            for part in (getattr(content, "parts", None) or []):
                if getattr(part, "text", None):
                    partes.append(part.text)
        if partes:
            return "\n".join(partes)

        # Sem texto: expõe o motivo (finish_reason) para facilitar o diagnóstico.
        motivos = [
            str(getattr(c, "finish_reason", None))
            for c in (response.candidates or [])
        ]
        return f"(resposta vazia — finish_reason={motivos or 'desconhecido'})"

    def reset(self) -> None:
        """Limpa o histórico iniciando uma nova sessão de chat."""
        self._chat = self._new_chat()

    @property
    def model(self) -> str:
        return config.GEMINI_MODEL

    @property
    def mcp_enabled(self) -> bool:
        return bool(self._mcp_sessions)
