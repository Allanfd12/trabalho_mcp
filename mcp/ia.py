from openai import OpenAI
import json

from dotenv import load_dotenv
import os
import re

MODEL = "gpt-4o"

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

def conectar_openia(key):
    client = OpenAI(api_key=key)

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

    response = connection.chat.completions.create(
        model=MODEL,
        messages=[
            {"role": "user", "content": prompt}
        ]
    )

    if response and len(response.choices):
        recomendacoes = response.choices[0].message.content
        recomendacoes = re.search(r'{.*}', recomendacoes, re.DOTALL)
        if recomendacoes:
            recomendacoes = recomendacoes.group(0)

    recomendacoes = json.loads(recomendacoes)

    return recomendacoes

if __name__ == "__main__":
    load_dotenv()
    openai_key = os.getenv("OPENAI_API_KEY")

    connection = conectar_openia(openai_key)
    recomendacoes = ia_recomendacoes_para_adr(connection, ADR, {"linguagem_framework": "Flutter"})
    
    print(f"recomendacoes: {recomendacoes}")