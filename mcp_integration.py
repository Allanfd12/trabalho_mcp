"""
Integração com servidores MCP (Model Context Protocol) via transporte stdio.

O SDK `google-genai` aceita uma `mcp.ClientSession` diretamente como tool.
Aqui apenas abrimos e mantemos vivas as sessões enquanto o chat estiver rodando.
"""

import os
from contextlib import asynccontextmanager
from typing import AsyncIterator, Callable, List, Optional

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import config


def _resumo_resultado(resultado, max_linhas: int = 2, max_colunas: int = 120) -> List[str]:
    """Extrai as primeiras `max_linhas` linhas do texto do resultado da tool."""
    partes = []
    for item in (getattr(resultado, "content", None) or []):
        texto = getattr(item, "text", None)
        if texto:
            partes.append(texto)
    texto = "\n".join(partes) if partes else str(getattr(resultado, "content", resultado))

    linhas = texto.strip().splitlines()[:max_linhas]
    return [
        (linha[:max_colunas] + "...") if len(linha) > max_colunas else linha
        for linha in linhas
    ]


def _instrumentar_call_tool(
    session: ClientSession,
    on_tool_call: Callable[[str], None],
    on_tool_result: Optional[Callable[[List[str]], None]] = None,
) -> None:
    """Embrulha `session.call_tool` para anunciar cada tool acionada e seu resumo.

    O SDK do google-genai chama `session.call_tool(name=..., arguments=...)`
    internamente (automatic function calling); interceptamos essa chamada para
    dar transparência ao usuário sobre qual MCP Tool está sendo consumida e
    sobre as primeiras linhas do resultado.
    """
    original = session.call_tool

    async def call_tool_com_aviso(*args, **kwargs):
        nome = kwargs.get("name") or (args[0] if args else "?")
        on_tool_call(nome)
        resultado = await original(*args, **kwargs)
        if on_tool_result is not None:
            try:
                on_tool_result(_resumo_resultado(resultado))
            except Exception:  # noqa: BLE001 - resumo é só cosmético, nunca quebra a tool
                pass
        return resultado

    session.call_tool = call_tool_com_aviso


@asynccontextmanager
async def open_mcp_sessions(
    on_tool_call: Optional[Callable[[str], None]] = None,
    on_tool_result: Optional[Callable[[List[str]], None]] = None,
) -> AsyncIterator[List[ClientSession]]:
    """
    Abre todas as sessões MCP configuradas em `config.MCP_SERVERS`.

    Uso:
        async with open_mcp_sessions() as sessions:
            ...  # passe `sessions` ao Chatbot

    `on_tool_call`, se fornecido, é chamado com o nome de cada tool no momento em
    que ela é acionada. `on_tool_result`, se fornecido, recebe as primeiras
    linhas (resumo) do resultado da tool logo após a execução.

    Retorna uma lista vazia quando o MCP está desativado ou sem servidores,
    permitindo que o chatbot funcione normalmente só com o Gemini.
    """
    if not config.MCP_ENABLED or not config.MCP_SERVERS:
        yield []
        return

    # AsyncExitStack permite empilhar vários context managers (1 por servidor)
    # e fechá-los todos de uma vez ao sair do `async with`.
    from contextlib import AsyncExitStack

    sessions: List[ClientSession] = []
    async with AsyncExitStack() as stack:
        for server in config.MCP_SERVERS:
            # Por padrão o MCP SDK dá ao subprocesso um ambiente mínimo (sem as
            # nossas variáveis). Encaminhamos o ambiente atual — que já tem o
            # GEMINI_API_KEY carregado do .env — para que o servidor consiga
            # chamar o Gemini internamente (ex.: tool de recomendações).
            child_env = dict(os.environ)
            if server.get("env"):
                child_env.update(server["env"])

            params = StdioServerParameters(
                command=server["command"],
                args=server.get("args", []),
                env=child_env,
                cwd=server.get("cwd"),
            )
            read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            if on_tool_call is not None:
                _instrumentar_call_tool(session, on_tool_call, on_tool_result)
            sessions.append(session)
            print(f"[mcp] servidor conectado: {server.get('name', server['command'])}")

        yield sessions
