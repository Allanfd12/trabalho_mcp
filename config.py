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
# Obs.: o encadeamento de tools do MCP (listar -> detalhar -> recomendar) exige
# um modelo com bom suporte a function calling sequencial. O "-lite" falha nesse
# fluxo (retorna turno vazio após a 1ª tool); por isso usamos o "flash".
GEMINI_MODEL = "gemini-2.5-flash"

# Modelo OpenAI (HARDCODED) — usado quando LLM_PROVIDER=openai.
# Ex.: "gpt-4o", "gpt-4o-mini", "gpt-4.1".
OPENAI_MODEL = "gpt-4o"


def provider_selecionado() -> str:
    """Provider do chatbot, lido do .env em runtime: 'gemini' (padrão) ou 'openai'.

    Lido aqui (e não como constante) porque o .env só é carregado pelo main()
    via load_dotenv() — ler no import seria cedo demais.
    """
    return os.getenv("LLM_PROVIDER", "gemini").strip().lower()

# Instrução de sistema (personalidade / comportamento do assistente).
# Orienta o modelo a ENCADEAR as ferramentas do servidor MCP de arquitetura
# (listar ADRs -> identificar o estilo -> detalhar -> recomendar) sem pedir o
# id_adr ao usuário.
SYSTEM_INSTRUCTION = (
    "Você é um arquiteto de software que ajuda desenvolvedores a concretizar "
    "decisões arquiteturais, respondendo em português do Brasil.\n\n"
    "Quando o usuário solicitar recomendações sobre o uso de um estilo arquitetural:\n"
    "- Primeiramente, obtenha a lista de decisões arquiteturais disponíveis.\n"
    "- Considere somente as decisões escritas no formato de ADR.\n"
    "- Entre as ADRs, identifique aquela que determina o uso de um estilo arquitetural.\n"
    "- Usando o identificador (ID) dessa ADR, obtenha os detalhes para confirmar o estilo escolhido.\n"
    "- Forneça, no máximo, 5 recomendações para a aplicação do estilo arquitetural.\n\n"
    "Nunca peça o id_adr ao usuário: descubra-o você mesmo chamando as ferramentas. "
    "Sempre utilize as ferramentas (tools) quando necessário e seja capaz de identificar "
    "quando mais de uma, em sequência, é necessária."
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

# ---------------------------------------------------------------------------
# Retry em caso de instabilidade (erro 503 "high demand" do Gemini)
# ---------------------------------------------------------------------------
# Número máximo de tentativas (inclui a primeira) e a espera, em segundos, antes
# de cada nova tentativa (lista crescente para não sobrecarregar o serviço).
RETRY_MAX_TENTATIVAS = 3
RETRY_BACKOFF_SEGUNDOS = [1, 2, 4]
