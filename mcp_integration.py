"""
Integração com servidores MCP (Model Context Protocol) via transporte stdio.

O SDK `google-genai` aceita uma `mcp.ClientSession` diretamente como tool.
Aqui apenas abrimos e mantemos vivas as sessões enquanto o chat estiver rodando.
"""

from contextlib import asynccontextmanager
from typing import AsyncIterator, List

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client

import config


@asynccontextmanager
async def open_mcp_sessions() -> AsyncIterator[List[ClientSession]]:
    """
    Abre todas as sessões MCP configuradas em `config.MCP_SERVERS`.

    Uso:
        async with open_mcp_sessions() as sessions:
            ...  # passe `sessions` ao Chatbot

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
            params = StdioServerParameters(
                command=server["command"],
                args=server.get("args", []),
                env=server.get("env"),
                cwd=server.get("cwd"),
            )
            read, write = await stack.enter_async_context(stdio_client(params))
            session = await stack.enter_async_context(ClientSession(read, write))
            await session.initialize()
            sessions.append(session)
            print(f"[mcp] servidor conectado: {server.get('name', server['command'])}")

        yield sessions
