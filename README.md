# Chatbot CLI com Gemini/OpenAI (+ servidor MCP)

Chatbot simples de linha de comando que consome a API do **Gemini** ou da **OpenAI**
(selecionável por flag) e usa um servidor **MCP** (Model Context Protocol) de
recomendações arquiteturais (ADRs).

## Requisitos

- Python 3.10+
- Uma chave da API do provider escolhido:
  - Gemini ([obter aqui](https://aistudio.google.com/apikey))
  - OpenAI ([obter aqui](https://platform.openai.com/api-keys))

## Instalação

```bash
pip install -r requirements.txt
```

## Configuração das chaves e do provider

```bash
cp .env.example .env      # no Windows (PowerShell): Copy-Item .env.example .env
```

No `.env`:

```ini
LLM_PROVIDER=gemini        # ou: openai
GEMINI_API_KEY=...
OPENAI_API_KEY=...
```

- **`LLM_PROVIDER`** decide qual API o chatbot consome. Basta trocar o valor e
  reiniciar — útil para contornar rate limit de um dos provedores.
- Só é obrigatória a chave do provider selecionado (mas você pode deixar ambas preenchidas).

## Executar

```bash
python main.py
```

O banner mostra o provider e o modelo ativos. Durante a conversa o bot é transparente
sobre o processo (`Pensando...`, `Consumindo MCP Tool <nome>...`) e, em caso de
instabilidade (rate limit / indisponibilidade), tenta novamente com backoff.

Comandos:

| Comando        | Ação                          |
| -------------- | ----------------------------- |
| `/help`        | mostra a ajuda                |
| `/reset`       | limpa o histórico da conversa |
| `/sair` `/exit`| encerra                       |

`Ctrl+C` / `Ctrl+D` também encerram.

## Trocar o modelo (hardcoded)

Em [`config.py`](config.py), um modelo por provider:

```python
GEMINI_MODEL = "gemini-2.5-flash"   # ex.: "gemini-2.5-pro", "gemini-2.0-flash"
OPENAI_MODEL = "gpt-4o"             # ex.: "gpt-4o-mini", "gpt-4.1"
```

## Servidor MCP (módulo `mcp/`, independente)

O servidor `mcp/adrs.py` expõe as tools `decisoes_arquiteturais`, `decisao_arquitetural`
e `recomendacoes`. Ele tem **provider próprio**, configurado em `mcp/.env`:

```ini
MCP_LLM_PROVIDER=gemini    # ou: openai  (independente do chatbot)
GEMINI_API_KEY=...
OPENAI_API_KEY=...
```

- Quando o chatbot sobe o servidor (via stdio), ele encaminha o ambiente, então as
  chaves do `.env` da raiz também ficam disponíveis ao servidor.
- O provider do servidor (`MCP_LLM_PROVIDER`) é independente do `LLM_PROVIDER` do chatbot:
  é possível, por exemplo, rodar o chatbot na OpenAI e o servidor no Gemini.

A integração MCP é configurada em [`config.py`](config.py) (`MCP_ENABLED`, `MCP_SERVERS`),
já apontando para `mcp/adrs.py`.

## Como funciona com cada provider

- **Gemini:** usa o suporte nativo a MCP do SDK `google-genai` (a sessão MCP entra em
  `tools` e o SDK executa as ferramentas automaticamente).
- **OpenAI:** como o SDK não consome MCP nativamente, o chatbot roda um loop manual de
  *tool-calling* (lista as tools da sessão MCP, deixa o modelo escolher e executa via
  `session.call_tool`). A transparência "Consumindo MCP Tool ..." é a mesma nos dois.

## Estrutura

| Arquivo               | Responsabilidade                                                |
| --------------------- | --------------------------------------------------------------- |
| `config.py`           | Configuração hardcoded (modelos, provider, system prompt, MCP)  |
| `mcp_integration.py`  | Abre/mantém as sessões MCP via stdio + avisos de tool           |
| `chatbot.py`          | Providers (Gemini/OpenAI), retry e factory `criar_chatbot`      |
| `main.py`             | REPL da CLI (entrypoint)                                         |
| `mcp/`                | Servidor MCP de ADRs (provider próprio via `MCP_LLM_PROVIDER`)  |
