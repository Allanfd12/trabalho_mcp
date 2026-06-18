from mcp.server.fastmcp import FastMCP
from utilidades import *
from ia import *
import os

import logging
logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s"
)

# Caminho resolvido relativo a este arquivo, para funcionar mesmo quando o
# servidor é iniciado por outro processo (ex.: o chatbot) a partir de outro diretório.
ARQUIVO_ADRs = os.path.join(
    os.path.dirname(os.path.abspath(__file__)),
    "arquitetura/adrs.json",
)

NAME = "arch-IA"
mcp = FastMCP(NAME)
logger = logging.getLogger(NAME)

global adrs
adrs = None
global adrs_carregadas
adrs_carregadas = False

global ai_connection 
ai_connection = None

load_dotenv()

def conectar_ia():
    global ai_connection

    if ai_connection == None:
        # A seleção de provider (gemini/openai) e a leitura da key ficam no ia.py.
        ai_connection = criar_cliente_ia()

    return ai_connection

def iniciar_adrs():
    global adrs
    global adrs_carregadas

    if not adrs or len(adrs) == 0:
        adrs_carregadas, adrs = carregar_adrs_json(ARQUIVO_ADRs)
        if adrs_carregadas:
            logger.info("adrs carregadas com sucesso")
        else:
            logger.error("não foi possível carregar as adrs")

    return adrs_carregadas, adrs    

@mcp.tool(name="decisoes_arquiteturais", title="lista de decisoes arquiteturais", description="retorna a lista completa de decisoes arquiteturais")
def get_adrs():
    decisoes = []

    carregadas, adrs = iniciar_adrs()
    if carregadas:
        for adr in adrs.values():
            decisoes.append({
                "id": adr["id"],
                "titulo": adr["titulo"]
            })

    return decisoes

@mcp.tool(name="decisao_arquitetural", title="lista detalhes de uma decisao arquitetural", description="retorna a lista de detalhes sobre uma decisao arquitetural")
def get_detalhes_adr(id_adr):
    detalhes = {}    
    
    carregadas, adrs = iniciar_adrs()
    if carregadas:
        detalhes = adrs[id_adr]

    return detalhes

@mcp.tool(name="recomendacoes", title="recomendacoes para uma decisao arquitetural", description="dado o identificador de uma decisao arquitetural retorna dicas e recomendacoes de boas praticas sobre como implementar")
def get_recomendacoes(id_adr, linguagem_framework):
    recomendacoes = {}

    carregadas, adrs = iniciar_adrs()
    if carregadas:
        recomendacoes = ia_recomendacoes_para_adr(conectar_ia(), adrs[id_adr], linguagem_framework)

    return recomendacoes

@mcp.tool(name="gerar_plano_implementacao", title="gera plano de implementacao para uma ADR", description="dado o identificador de uma decisao arquitetural e a linguagem/framework alvo, gera um plano de implementacao detalhado com etapas, tecnologias e consideracoes especificas")
def gerar_plano_implementacao(id_adr, linguagem_framework):
    plano = {}

    carregadas, adrs = iniciar_adrs()
    if carregadas:
        plano = ia_gerar_plano(conectar_ia(), adrs[id_adr], linguagem_framework)

    return plano

@mcp.tool(name="rever_adr_e_plano", title="revisa uma ADR e seu plano de implementacao", description="dado o identificador de uma decisao arquitetural e um plano de implementacao, revisa se o plano e viavel, completo e alinhado a ADR; retorna parecer de aprovacao, perguntas de esclarecimento e sugestoes de melhoria")
def rever_adr_e_plano(id_adr, plano):
    revisao = {}

    carregadas, adrs = iniciar_adrs()
    if carregadas:
        revisao = ia_rever_adr_e_plano(conectar_ia(), adrs[id_adr], plano)

    return revisao

if __name__ == "__main__":
    try:
        iniciar_adrs()
        # print(get_adrs())
        mcp.run()
    except Exception as e:
        raise