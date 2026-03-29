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

## Estrutura principal

| Caminho | Descrição |
|---------|-----------|
| `dashboard.py` | Interface Streamlit |
| `finance_core/` | Modelos, banco, serviços, ferramentas LangChain e agente |
| `requirements.txt` | Dependências |

## O que não sobe para o Git

O `.gitignore` exclui `.venv`, `.env`, `data/` e ficheiros `*.db` (dados pessoais). Use sempre `.env.example` como referência.
