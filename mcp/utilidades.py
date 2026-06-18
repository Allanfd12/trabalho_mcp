import json


def carregar_adrs_json(arquivo):
    """Carrega as ADRs de um arquivo JSON (lista de objetos) e as indexa por id.

    Retorna (carregadas: bool, adrs: dict[id -> adr]).
    """
    carregadas, adrs = False, {}

    try:
        with open(arquivo, "r", encoding="utf-8") as a:
            lista = json.load(a)

        adrs = {item["id"]: item for item in lista if "id" in item}
        carregadas = True
    except Exception as e:
        print(f"erro carregando ADRs (json): {e}")

    return carregadas, adrs
