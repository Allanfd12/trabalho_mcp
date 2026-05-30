from mcp.client.stdio import stdio_client
from mcp import ClientSession as session, StdioServerParameters as session_parameters
from ia import *

import asyncio
# import json

SYSTEM_PROMPT = """
Você é um arquiteto de software que deve ajudar desenvolvedores a concretizar decisões arquiteturais.

Quando o usuário solicitar recomendações sobre o uso de um estilo arquitetural:
- Primeiramente, obtenha uma lista de decisões arquiteturais disponíveis
- Considere somente as decisões escritas no formato de ADR
- Entre as ADRs identifique aquela que determina o uso de um estilo arquitetural
- Utilizando o identificador (ID) da ADR do estilo, obtenha detalhes sobre a ADR para confirmar o estilo arquitetural escolhido
- Forneça, no máximo, 5 recomendações para a aplicação do estilo arquitetural

Sempre utilize ferramentas quando necessário, também seja capaz de identificar quando mais de uma em sequência é necessário.
"""

async def get_response(ai_connection, mensagem):
    params = session_parameters(command = "python3", args = ["adrs.py"])
    async with stdio_client(params) as (read, write):
        async with session(read, write) as s:
            await s.initialize()
            
            list = await s.list_tools()
            arch_tools = [
                {
                    "type": "function",
                    "function": {
                        "name": tool.name,
                        "description": tool.description,
                        "parameters": tool.inputSchema
                    }
                } for tool in list.tools
            ]

            messages = [
                {"role": "system", "content": SYSTEM_PROMPT},
                {"role": "user", "content": mensagem}
            ]

            # loop até a IA não precisar mais de tools
            while True:
                response = ai_connection.chat.completions.create(
                    model = MODEL,
                    messages = messages,
                    tools = arch_tools,
                    tool_choice = "auto"
                )

                choice = response.choices[0]

                if choice.finish_reason == "stop":
                    print(f"resposta final: {choice.message.content}")
                    break

                elif choice.finish_reason == "tool_calls":
                    messages.append(choice.message)

                    # executa TODAS as tools do turno antes de voltar para a IA
                    for tool in choice.message.tool_calls:
                        tool_response = await s.call_tool(
                            name = tool.function.name,
                            arguments = eval(tool.function.arguments)
                        )
                        print(f"tool '{tool.function.name}' executada")

                        messages.append({
                            "role": "tool",
                            "tool_call_id": tool.id,
                            "name": tool.function.name,
                            "content": str(tool_response.content)
                        })

if __name__ == "__main__":
    load_dotenv()
    openai_key = os.getenv("OPENAI_API_KEY")

    asyncio.run(get_response(conectar_openia(openai_key), "me forneça recomendações para o estilo arquitetural escolhido para o framework flutter"))
