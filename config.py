"""
Configurações do chatbot.

Tudo aqui é hardcoded de propósito: para mudar o comportamento do bot,
edite os valores abaixo e reinicie a aplicação.
"""

import os
import sys

# ---------------------------------------------------------------------------
# Modelo Gemini (HARDCODED)
# ---------------------------------------------------------------------------
# Basta trocar a string abaixo para usar outro modelo.
#
# Modelos de texto/chat recomendados para este contexto, ordenados do MAIS
# BARATO ao MAIS CARO. Preços em USD por 1 milhão de tokens, tier pago
# (Standard); a entrada de áudio é cobrada à parte e foi omitida aqui.
# Valores de referência (consultados em 2026-05-29) — sempre confira a fonte:
# https://ai.google.dev/gemini-api/docs/pricing?hl=pt-br
#
#   Modelo                      | Entrada (1M) | Saída (1M) | Observação
#   ----------------------------|--------------|------------|----------------------
#   gemini-2.0-flash-lite       | $0,075       | $0,30      | mais econômico
#   gemini-2.5-flash-lite       | $0,10        | $0,40      | bom custo/benefício
#   gemini-2.0-flash            | $0,10        | $0,40      |
#   gemini-3.1-flash-lite       | $0,25        | $1,50      |
#   gemini-2.5-flash            | $0,30        | $2,50      | EM USO (equilibrado)
#   gemini-3-flash-preview      | $0,50        | $3,00      | preview
#   gemini-3.5-flash            | $1,50        | $9,00      | flash topo de linha
#   gemini-2.5-pro              | $1,25/$2,50  | $10/$15    | tier por contexto (>200k)
#   gemini-3.1-pro-preview      | $2,00/$4,00  | $12/$18    | preview, mais caro
#
# Notas:
#   - Modelos "-lite" priorizam baixo custo/latência; "-pro" priorizam
#     raciocínio e qualidade (e custam bem mais).
#   - Modelos "preview" podem mudar de preço ou ser descontinuados sem aviso.
#   - Foram omitidos modelos fora do nosso escopo (imagem/Imagen, vídeo/Veo,
#     TTS/áudio nativo, embeddings).
GEMINI_MODEL = "gemini-2.5-flash-lite"

# Instrução de sistema (personalidade / comportamento do assistente).
SYSTEM_INSTRUCTION = (
    "Você é um assistente útil e direto, respondendo em português do Brasil. "
    "Quando tiver ferramentas (tools) disponíveis, use-as sempre que ajudarem "
    "a responder com precisão."
)

# ---------------------------------------------------------------------------
# Integração MCP (Model Context Protocol)
# ---------------------------------------------------------------------------
# Por padrão o MCP está DESLIGADO: o chatbot funciona somente com o Gemini.
# Para ativar:
#   1. Defina MCP_ENABLED = True
#   2. Preencha MCP_SERVERS com pelo menos um servidor stdio.
#
# Cada servidor é um dict com:
#   - name:    rótulo amigável (apenas para logs)
#   - command: executável que sobe o servidor MCP (ex.: "npx", "python", "uvx")
#   - args:    lista de argumentos
#   - env:     dict de variáveis de ambiente extras, ou None
#   - cwd:     diretório de trabalho do subprocesso (opcional)
MCP_ENABLED = True

# Diretório do servidor MCP de arquitetura (módulo `mcp/`, independente do chatbot).
_MCP_DIR = os.path.join(os.path.dirname(os.path.abspath(__file__)), "mcp")

MCP_SERVERS = [
    {
        "name": "arch-IA",
        "command": sys.executable,
        "args": [os.path.join(_MCP_DIR, "adrs.py")],
        "env": None,
        "cwd": _MCP_DIR,
    },
]
