import json
import os
import re

from dotenv import load_dotenv

load_dotenv()

# Provider de IA do módulo MCP (HARDCODED via flag, INDEPENDENTE do chatbot).
# Defina MCP_LLM_PROVIDER=gemini|openai no .env. Padrão: gemini.
PROVIDER = os.getenv("MCP_LLM_PROVIDER", "gemini").strip().lower()

# Modelos por provider (basta trocar a string para usar outro modelo).
GEMINI_MODEL = "gemini-2.5-flash"
OPENAI_MODEL = "gpt-4o"

ADR = """
    ## ADR-02: Uso de Lazy Loading

    **Contexto:**
    Necessidade de eficiência em dispositivos móveis.

    **Decisão:**
    Carregamento incremental de dados através de mecanismo de paginação de dados.

    **Status:** Proposto

    **Consequências:**
        - Melhor desempenho
        - Maior complexidade
"""


def criar_cliente_ia():
    """Cria o client do provider selecionado (lê a key do ambiente)."""
    if PROVIDER == "openai":
        from openai import OpenAI

        return OpenAI(api_key=os.getenv("OPENAI_API_KEY"))

    from google import genai

    return genai.Client(api_key=os.getenv("GEMINI_API_KEY"))


def _montar_prompt(adr, linguagem_framework):
    return f"""
    Você é um arquiteto de software que deve ajudar desenvolvedores a concretizar decisões arquiteturais.

    Tarefa:
    Forneça recomendações sobre as melhores práticas para a implementação da seguinte decisão arquitetural:

    {adr}

    Instruções:
    - A decisão foi escrita no formato de um Archteture Decision Record, então você deve considerar este formato.
    - As recomendações devem estar direcionadas ao uso da linguagem ou framework de programação escolhida para o projeto: {linguagem_framework}
    - Organize as recomendações em um arquivo JSON, que contenha os seguintes campos: (i) "decisao" para exibir a descrição da decisão arquitetural original contida na ADR, (ii) "recomendacoes" para listar uma coleção de recomendações.

    Restrições:
    - Retorne apenas as recomendações. Não inclua explicações sobre o seu processo de raciocínio, comentários ou texto adicional.
    - Cada recomendação deve ser concisa, com texto breve e claro
    """


def ia_recomendacoes_para_adr(connection, adr, linguagem_framework):
    prompt = _montar_prompt(adr, linguagem_framework)

    if PROVIDER == "openai":
        response = connection.chat.completions.create(
            model=OPENAI_MODEL,
            messages=[{"role": "user", "content": prompt}],
            response_format={"type": "json_object"},
        )
        conteudo = response.choices[0].message.content or ""
    else:
        from google.genai import types

        response = connection.models.generate_content(
            model=GEMINI_MODEL,
            contents=prompt,
            config=types.GenerateContentConfig(
                response_mime_type="application/json",
            ),
        )
        conteudo = response.text or ""

    # A saída já deve ser JSON puro; mantemos o fallback por robustez.
    try:
        recomendacoes = json.loads(conteudo)
    except json.JSONDecodeError:
        match = re.search(r"{.*}", conteudo, re.DOTALL)
        recomendacoes = json.loads(match.group(0)) if match else {}

    return recomendacoes


if __name__ == "__main__":
    connection = criar_cliente_ia()
    recomendacoes = ia_recomendacoes_para_adr(connection, ADR, "Flutter")

    print(f"provider: {PROVIDER}")
    print(f"recomendacoes: {recomendacoes}")
