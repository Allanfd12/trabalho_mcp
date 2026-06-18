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


def _gerar_json(connection, prompt):
    """Envia o prompt ao provider selecionado e devolve o JSON parseado (dict).

    Concentra o branching openai/gemini com saída JSON e o fallback de parse.
    """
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
        return json.loads(conteudo)
    except json.JSONDecodeError:
        match = re.search(r"{.*}", conteudo, re.DOTALL)
        return json.loads(match.group(0)) if match else {}


def _prompt_recomendacoes(adr, linguagem_framework):
    return f"""
    Você é um arquiteto de software que deve ajudar desenvolvedores a concretizar decisões arquiteturais.

    Tarefa:
    Forneça recomendações sobre as melhores práticas para a implementação da seguinte decisão arquitetural:

    <adr>{adr}</adr>

    Instruções:
    - A decisão foi escrita no formato de um Archteture Decision Record, então você deve considerar este formato.
    - As recomendações devem estar direcionadas ao uso da linguagem ou framework de programação escolhida para o projeto: {linguagem_framework}
    - Organize as recomendações em um arquivo JSON, que contenha os seguintes campos: (i) "decisao" para exibir a descrição da decisão arquitetural original contida na ADR, (ii) "recomendacoes" para listar uma coleção de recomendações.

    Restrições:
    - Retorne apenas as recomendações. Não inclua explicações sobre o seu processo de raciocínio, comentários ou texto adicional.
    - Cada recomendação deve ser concisa, com texto breve e claro
    """


def _prompt_plano(adr, linguagem_framework):
    return f"""
    Você é um arquiteto de software que deve ajudar desenvolvedores a concretizar decisões arquiteturais.

    Tarefa:
    Gere um plano de implementação detalhado para a seguinte decisão arquitetural:

    <adr>{adr}</adr>

    Instruções:
    - A decisão foi escrita no formato de um Architecture Decision Record (ADR); considere esse formato.
    - O plano deve estar direcionado ao uso da linguagem ou framework escolhido para o projeto: {linguagem_framework}
    - Organize o resultado em um arquivo JSON com os campos:
      (i) "decisao": descrição da decisão arquitetural original contida na ADR;
      (ii) "etapas": lista de etapas, cada uma um objeto com "ordem" (inteiro), "titulo" (curto) e "descricao";
      (iii) "tecnologias": lista de tecnologias/bibliotecas recomendadas para a stack informada;
      (iv) "consideracoes": lista de considerações específicas (riscos, testes, performance, segurança etc.).

    Restrições:
    - Retorne apenas o JSON. Não inclua explicações sobre o seu raciocínio, comentários ou texto adicional.
    - Seja concreto e conciso em cada item; as etapas devem estar em ordem lógica de execução.
    """


def _prompt_revisao(adr, plano):
    return f"""
    Você é um arquiteto de software sênior responsável por revisar planos de implementação.

    Tarefa:
    Revise a decisão arquitetural (ADR) e o plano de implementação proposto, avaliando se o
    plano é viável, completo e alinhado aos objetivos da ADR.

    <adr>{adr}</adr>

    <plano>{plano}</plano>

    Instruções:
    - Verifique alinhamento com a ADR, viabilidade técnica, completude das etapas, tecnologias e riscos.
    - Organize o resultado em um arquivo JSON com os campos:
      (i) "aprovado": booleano (true se o plano pode ser aprovado como está, false caso contrário);
      (ii) "parecer": texto curto justificando a decisão de aprovação ou reprovação;
      (iii) "perguntas_esclarecimento": lista de perguntas a fazer ao autor para esclarecer pontos ambíguos (pode ser vazia);
      (iv) "sugestoes_melhoria": lista de sugestões objetivas de melhoria (pode ser vazia).

    Restrições:
    - Retorne apenas o JSON. Não inclua explicações sobre o seu raciocínio, comentários ou texto adicional.
    - Cada item das listas deve ser conciso e acionável.
    """


def ia_recomendacoes_para_adr(connection, adr, linguagem_framework):
    return _gerar_json(connection, _prompt_recomendacoes(adr, linguagem_framework))


def ia_gerar_plano(connection, adr, linguagem_framework):
    return _gerar_json(connection, _prompt_plano(adr, linguagem_framework))


def ia_rever_adr_e_plano(connection, adr, plano):
    return _gerar_json(connection, _prompt_revisao(adr, plano))


if __name__ == "__main__":
    connection = criar_cliente_ia()
    recomendacoes = ia_recomendacoes_para_adr(connection, ADR, "Flutter")

    print(f"provider: {PROVIDER}")
    print(f"recomendacoes: {recomendacoes}")
