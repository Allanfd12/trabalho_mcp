"""
Configurações do chatbot.

Tudo aqui é hardcoded de propósito: para mudar o comportamento do bot,
edite os valores abaixo e reinicie a aplicação.
"""

# ---------------------------------------------------------------------------
# Modelo Gemini (HARDCODED)
# ---------------------------------------------------------------------------
# Basta trocar a string abaixo para usar outro modelo.
# Exemplos: "gemini-2.5-flash", "gemini-2.5-pro", "gemini-2.0-flash"
GEMINI_MODEL = "gemini-2.5-flash"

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
MCP_ENABLED = False

MCP_SERVERS = [
    # Exemplo (descomente e ajuste para usar o servidor de filesystem):
    # {
    #     "name": "filesystem",
    #     "command": "npx",
    #     "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
    #     "env": None,
    # },
]
