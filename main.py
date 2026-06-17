"""
Chatbot CLI consumindo a API do Gemini.

Uso:
    python main.py

Comandos durante a conversa:
    /help    mostra a ajuda
    /reset   limpa o histórico da conversa
    /sair    encerra (também: /exit, Ctrl+C, Ctrl+D)
"""

import asyncio
import os
import sys

from dotenv import load_dotenv

import config
from chatbot import Chatbot
from mcp_integration import open_mcp_sessions

HELP_TEXT = """\
Comandos disponíveis:
  /help    mostra esta ajuda
  /reset   limpa o histórico da conversa
  /sair    encerra o chatbot (também: /exit)
"""


def _check_api_key() -> bool:
    if os.getenv("GEMINI_API_KEY") or os.getenv("GOOGLE_API_KEY"):
        return True
    print(
        "ERRO: defina a variável de ambiente GEMINI_API_KEY.\n"
        "Copie .env.example para .env e preencha sua chave, ou exporte-a no shell.",
        file=sys.stderr,
    )
    return False


def _status(msg: str) -> None:
    """Imprime uma linha discreta de progresso/transparência do processo."""
    print(f"   {msg}")


async def main() -> int:
    load_dotenv()
    if not _check_api_key():
        return 1

    on_tool_call = lambda nome: _status(f"Consumindo MCP Tool {nome}...")

    async with open_mcp_sessions(on_tool_call=on_tool_call) as sessions:
        bot = Chatbot(mcp_sessions=sessions)

        print("=" * 60)
        print("Chatbot Gemini (CLI)")
        print(f"Modelo: {bot.model}")
        print(f"MCP: {'ativo (' + str(len(sessions)) + ' servidor(es))' if bot.mcp_enabled else 'desativado'}")
        print("Digite /help para ver os comandos.")
        print("=" * 60)

        while True:
            try:
                user_input = await asyncio.to_thread(input, "\nVocê: ")
            except (EOFError, KeyboardInterrupt):
                print("\nAté logo!")
                break

            text = user_input.strip()
            if not text:
                continue

            command = text.lower()
            if command in ("/sair", "/exit"):
                print("Até logo!")
                break
            if command == "/help":
                print(HELP_TEXT)
                continue
            if command == "/reset":
                bot.reset()
                print("[histórico limpo]")
                continue

            try:
                resposta = await bot.send(text, on_status=_status)
            except Exception as exc:  # noqa: BLE001 - feedback simples na CLI
                print(f"[erro ao chamar o Gemini] {exc}", file=sys.stderr)
                continue

            print(f"\nBot: {resposta}")

    return 0


if __name__ == "__main__":
    raise SystemExit(asyncio.run(main()))
