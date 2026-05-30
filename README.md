# Chatbot CLI com Gemini (+ hook para MCP)

Chatbot simples de linha de comando que consome a API do **Gemini** (SDK `google-genai`).
Foi pensado para, futuramente, servir de cliente de teste para um servidor **MCP**
(Model Context Protocol): a integração já está pronta no código, apenas desativada por padrão.

## Requisitos

- Python 3.10+
- Uma chave da API do Gemini ([obter aqui](https://aistudio.google.com/apikey))

## Instalação

```bash
pip install -r requirements.txt
```

## Configuração da chave

```bash
cp .env.example .env      # no Windows (PowerShell): Copy-Item .env.example .env
```

Edite `.env` e preencha `GEMINI_API_KEY=...`.
(Alternativamente, exporte `GEMINI_API_KEY` direto no ambiente.)

## Executar

```bash
python main.py
```

Comandos durante a conversa:

| Comando        | Ação                          |
| -------------- | ----------------------------- |
| `/help`        | mostra a ajuda                |
| `/reset`       | limpa o histórico da conversa |
| `/sair` `/exit`| encerra                       |

`Ctrl+C` / `Ctrl+D` também encerram.

## Trocar o modelo (hardcoded)

Edite `GEMINI_MODEL` em [`config.py`](config.py):

```python
GEMINI_MODEL = "gemini-2.5-flash"   # ex.: "gemini-2.5-pro", "gemini-2.0-flash"
```

## Ativar a integração MCP

A integração MCP usa transporte **stdio** (o servidor MCP roda como subprocesso).
Para ativar, em [`config.py`](config.py):

1. Defina `MCP_ENABLED = True`.
2. Preencha `MCP_SERVERS` com pelo menos um servidor. Exemplo com o servidor de filesystem:

```python
MCP_ENABLED = True

MCP_SERVERS = [
    {
        "name": "filesystem",
        "command": "npx",
        "args": ["-y", "@modelcontextprotocol/server-filesystem", "."],
        "env": None,
    },
]
```

Ao rodar `python main.py`, as ferramentas expostas pelo servidor MCP ficam disponíveis
ao modelo, e o SDK do Gemini as executa automaticamente quando necessário.

## Estrutura

| Arquivo               | Responsabilidade                                          |
| --------------------- | --------------------------------------------------------- |
| `config.py`           | Configuração hardcoded (modelo, system prompt, MCP)       |
| `mcp_integration.py`  | Abre/mantém as sessões MCP via stdio                      |
| `chatbot.py`          | Wrapper do cliente Gemini + sessão de chat com histórico  |
| `main.py`             | REPL da CLI (entrypoint)                                   |
