# Controle financeiro pessoal

Aplicação em **Python** com **Streamlit** (dashboard), **SQLAlchemy** (SQLite) e assistente com **LangChain** + **Ollama** local.

## Requisitos

- Python 3.10+
- [Ollama](https://ollama.com/) instalado e em execução (ex.: `ollama pull llama3.2`)

## Instalação

```bash
git clone <URL_DO_REPOSITORIO_NO_GITHUB>
cd controle_financeiro_pessoal
python -m venv .venv
```

**Windows (PowerShell):**

```powershell
.\.venv\Scripts\Activate.ps1
pip install -r requirements.txt
copy .env.example .env
```

**Linux/macOS:**

```bash
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
```

Ajuste `.env` conforme o modelo e a URL do Ollama. O arquivo `data/finance.db` é criado automaticamente na primeira execução.

## Executar o dashboard

```bash
streamlit run dashboard.py
```

## Desenvolvimento e testes

Setup rápido com [uv](https://docs.astral.sh/uv/):

```bash
uv venv .venv
uv pip install -r requirements-dev.txt --python .venv/bin/python
.venv/bin/pytest
```

`requirements-dev.txt` inclui `requirements.txt` + `pytest`. Os testes em `tests/` cobrem `finance_core/services.py` e `finance_core/tools_langchain.py` com um SQLite temporário isolado (não tocam em `data/finance.db`); `finance_core/agent.py` fica de fora por depender de um Ollama em execução.

## Estrutura principal

| Caminho | Descrição |
|---------|-----------|
| `dashboard.py` | Interface Streamlit |
| `finance_core/` | Modelos, banco, serviços, ferramentas LangChain e agente |
| `tests/` | Testes automatizados (pytest) |
| `requirements.txt` | Dependências de produção |
| `requirements-dev.txt` | Dependências de produção + testes |

