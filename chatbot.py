"""
Núcleo do chatbot: encapsula o provider de IA (Gemini ou OpenAI) e a conversa.

A escolha do provider vem de `config.provider_selecionado()` (flag LLM_PROVIDER
no .env). Use a factory `criar_chatbot(...)`.
"""

import asyncio
import json
import sys
from typing import Callable, List, Optional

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

# Limite de iterações do loop manual de tool-calling (OpenAI), por segurança.
MAX_ITERACOES_TOOLS = 10


async def _executar_com_retry(operacao, e_sobrecarregado, notify) -> str:
    """Executa `operacao()` (corrotina) com retry e backoff em caso de sobrecarga.

    `e_sobrecarregado(exc)` decide se a exceção é um caso de instabilidade
    (rate limit 429 / indisponibilidade 503) que justifica nova tentativa.
    Outras exceções sobem. Esgotadas as tentativas, retorna `MSG_FALHA_FINAL`.
    """
    avisou_instabilidade = False
    ultimo_erro = None
    for tentativa in range(1, config.RETRY_MAX_TENTATIVAS + 1):
        if tentativa > 1:
            notify(
                f"Tentando novamente... "
                f"(tentativa {tentativa} de {config.RETRY_MAX_TENTATIVAS})"
            )
        try:
            return await operacao()
        except Exception as e:  # noqa: BLE001 - delega a decisão ao predicado
            if not e_sobrecarregado(e):
                raise
            ultimo_erro = e
            if not avisou_instabilidade:
                notify(MSG_INSTABILIDADE)
                avisou_instabilidade = True
            if tentativa < config.RETRY_MAX_TENTATIVAS:
                await asyncio.sleep(config.RETRY_BACKOFF_SEGUNDOS[tentativa - 1])

    # Esgotadas as tentativas: revela a causa real (não fica mascarada).
    if ultimo_erro is not None:
        print(
            f"[detalhe do erro] {type(ultimo_erro).__name__}: {ultimo_erro}",
            file=sys.stderr,
        )
    return MSG_FALHA_FINAL


def _texto_do_resultado_mcp(resultado) -> str:
    """Extrai texto de um CallToolResult do MCP para devolver ao modelo."""
    partes = []
    for item in (getattr(resultado, "content", None) or []):
        texto = getattr(item, "text", None)
        if texto:
            partes.append(texto)
    return "\n".join(partes) if partes else str(getattr(resultado, "content", resultado))


# ---------------------------------------------------------------------------
# Provider Gemini (automatic function calling nativo com a sessão MCP)
# ---------------------------------------------------------------------------
class GeminiChatbot:
    provider = "gemini"

    def __init__(self, mcp_sessions: Optional[List] = None) -> None:
        from google import genai

        # A API key é lida automaticamente das envs GEMINI_API_KEY / GOOGLE_API_KEY.
        self._client = genai.Client()
        self._mcp_sessions = mcp_sessions or []
        self._chat = self._new_chat()

    def _new_chat(self):
        from google.genai import types

        tools = list(self._mcp_sessions) if self._mcp_sessions else None
        cfg = types.GenerateContentConfig(
            system_instruction=config.SYSTEM_INSTRUCTION,
            tools=tools,
        )
        # Cliente async porque as sessões MCP exigem contexto assíncrono.
        return self._client.aio.chats.create(model=config.GEMINI_MODEL, config=cfg)

    async def send(
        self, text: str, on_status: Optional[Callable[[str], None]] = None
    ) -> str:
        notify = on_status or (lambda _m: None)
        notify(MSG_PENSANDO)

        async def operacao():
            response = await self._chat.send_message(text)
            if not self._usou_mcp(response):
                notify(MSG_SEM_MCP)
            return self._extrair_texto(response)

        return await _executar_com_retry(operacao, self._e_sobrecarregado, notify)

    @staticmethod
    def _e_sobrecarregado(exc) -> bool:
        from google.genai import errors

        code = getattr(exc, "code", None)
        if isinstance(exc, errors.ServerError) and code in (500, 503, 529):
            return True
        if isinstance(exc, errors.ClientError) and code == 429:  # rate limit
            return True
        return False

    @staticmethod
    def _usou_mcp(response) -> bool:
        historico = getattr(response, "automatic_function_calling_history", None) or []
        for item in historico:
            for part in (getattr(item, "parts", None) or []):
                if getattr(part, "function_call", None):
                    return True
        return False

    @staticmethod
    def _extrair_texto(response) -> str:
        if response.text:
            return response.text
        partes = []
        for cand in (response.candidates or []):
            content = getattr(cand, "content", None)
            for part in (getattr(content, "parts", None) or []):
                if getattr(part, "text", None):
                    partes.append(part.text)
        if partes:
            return "\n".join(partes)
        motivos = [
            str(getattr(c, "finish_reason", None)) for c in (response.candidates or [])
        ]
        return f"(resposta vazia — finish_reason={motivos or 'desconhecido'})"

    def reset(self) -> None:
        self._chat = self._new_chat()

    @property
    def model(self) -> str:
        return config.GEMINI_MODEL

    @property
    def mcp_enabled(self) -> bool:
        return bool(self._mcp_sessions)


# ---------------------------------------------------------------------------
# Provider OpenAI (loop manual de tool-calling sobre as sessões MCP)
# ---------------------------------------------------------------------------
class OpenAIChatbot:
    provider = "openai"

    def __init__(self, mcp_sessions: Optional[List] = None) -> None:
        from openai import AsyncOpenAI

        # A API key é lida automaticamente da env OPENAI_API_KEY.
        self._client = AsyncOpenAI()
        self._mcp_sessions = mcp_sessions or []
        self._messages = [{"role": "system", "content": config.SYSTEM_INSTRUCTION}]
        self._tools = None          # specs de tools no formato OpenAI (lazy)
        self._tool_to_session = {}  # nome da tool -> sessão MCP

    async def _montar_tools(self):
        """Lista as tools de cada sessão MCP e converte para o formato OpenAI."""
        if self._tools is not None:
            return
        self._tools = []
        for session in self._mcp_sessions:
            lista = await session.list_tools()
            for tool in lista.tools:
                self._tools.append(
                    {
                        "type": "function",
                        "function": {
                            "name": tool.name,
                            "description": tool.description,
                            "parameters": tool.inputSchema,
                        },
                    }
                )
                self._tool_to_session[tool.name] = session

    async def send(
        self, text: str, on_status: Optional[Callable[[str], None]] = None
    ) -> str:
        notify = on_status or (lambda _m: None)
        notify(MSG_PENSANDO)
        await self._montar_tools()

        async def operacao():
            return await self._completar(text, notify)

        return await _executar_com_retry(operacao, self._e_sobrecarregado, notify)

    async def _completar(self, text: str, notify) -> str:
        # Trabalha numa cópia local; só promove a `self._messages` ao concluir com
        # sucesso, evitando histórico duplicado quando há retry no meio do loop.
        mensagens = list(self._messages)
        mensagens.append({"role": "user", "content": text})
        usou_mcp = False

        for _ in range(MAX_ITERACOES_TOOLS):
            kwargs = {"model": config.OPENAI_MODEL, "messages": mensagens}
            if self._tools:
                kwargs["tools"] = self._tools
                kwargs["tool_choice"] = "auto"
            resposta = await self._client.chat.completions.create(**kwargs)
            msg = resposta.choices[0].message
            mensagens.append(msg)

            if not msg.tool_calls:
                if not usou_mcp:
                    notify(MSG_SEM_MCP)
                self._messages = mensagens
                return msg.content or "(resposta vazia)"

            usou_mcp = True
            for chamada in msg.tool_calls:
                nome = chamada.function.name
                try:
                    args = json.loads(chamada.function.arguments or "{}")
                except json.JSONDecodeError:
                    args = {}
                session = self._tool_to_session.get(nome)
                if session is None:
                    conteudo = f"(tool desconhecida: {nome})"
                else:
                    # O wrapper de open_mcp_sessions imprime "Consumindo MCP Tool ...".
                    resultado = await session.call_tool(name=nome, arguments=args)
                    conteudo = _texto_do_resultado_mcp(resultado)
                mensagens.append(
                    {
                        "role": "tool",
                        "tool_call_id": chamada.id,
                        "content": conteudo,
                    }
                )

        # Excedeu o limite de iterações de tools.
        self._messages = mensagens
        return "(não foi possível concluir: muitas chamadas de ferramenta seguidas)"

    @staticmethod
    def _e_sobrecarregado(exc) -> bool:
        from openai import APIStatusError, InternalServerError, RateLimitError

        if isinstance(exc, RateLimitError):
            # insufficient_quota é permanente (falta de créditos/billing): não adianta
            # repetir. Só vale retry em rate limit transitório.
            return getattr(exc, "code", None) != "insufficient_quota"
        if isinstance(exc, InternalServerError):
            return True
        if isinstance(exc, APIStatusError):
            return getattr(exc, "status_code", None) in (429, 500, 503, 529)
        return False

    def reset(self) -> None:
        self._messages = [{"role": "system", "content": config.SYSTEM_INSTRUCTION}]

    @property
    def model(self) -> str:
        return config.OPENAI_MODEL

    @property
    def mcp_enabled(self) -> bool:
        return bool(self._mcp_sessions)


def criar_chatbot(mcp_sessions: Optional[List] = None):
    """Factory: instancia o chatbot do provider escolhido em LLM_PROVIDER."""
    if config.provider_selecionado() == "openai":
        return OpenAIChatbot(mcp_sessions)
    return GeminiChatbot(mcp_sessions)
