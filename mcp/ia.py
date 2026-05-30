from google import genai
from google.genai import types
import json

from dotenv import load_dotenv
import os
import re

# Modelo Gemini do módulo MCP (HARDCODED, independente do chatbot).
# Basta trocar a string para usar outro modelo (ex.: "gemini-2.5-pro", "gemini-2.0-flash").
MODEL = "gemini-2.5-flash"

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

def conectar_ia_gemini(key):
    client = genai.Client(api_key=key)

    return client

def ia_recomendacoes_para_adr(connection, adr, linguagem_framework):
    prompt = f"""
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

    response = connection.models.generate_content(
        model=MODEL,
        contents=prompt,
        config=types.GenerateContentConfig(
            response_mime_type="application/json",
        ),
    )

    conteudo = response.text or ""

    # Com response_mime_type=application/json o retorno já é JSON puro;
    # mantemos o fallback por robustez caso venha texto extra.
    try:
        recomendacoes = json.loads(conteudo)
    except json.JSONDecodeError:
        match = re.search(r"{.*}", conteudo, re.DOTALL)
        recomendacoes = json.loads(match.group(0)) if match else {}

    return recomendacoes

if __name__ == "__main__":
    load_dotenv()
    gemini_key = os.getenv("GEMINI_API_KEY")

    connection = conectar_ia_gemini(gemini_key)
    recomendacoes = ia_recomendacoes_para_adr(connection, ADR, "Flutter")

    print(f"recomendacoes: {recomendacoes}")
