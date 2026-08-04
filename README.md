# Controle financeiro pessoal

Aplicação de controle financeiro pessoal com **Django** (API REST) no backend, **Next.js** (App Router, TypeScript, Tailwind CSS + shadcn/ui) no frontend, e **PostgreSQL** como banco de dados.

> Este projeto migrou de um monólito Streamlit + SQLite. O código antigo continua acessível no histórico do git via `git show pre-django-migration:...` ou `git checkout pre-django-migration`.

## Requisitos

- Python 3.12+ com [uv](https://docs.astral.sh/uv/)
- Node.js 20+
- Docker (para o PostgreSQL local)

## Estrutura principal

| Caminho | Descrição |
|---------|-----------|
| `backend/` | Projeto Django (API REST com Django REST Framework) |
| `frontend/` | Projeto Next.js (interface) |
| `docker-compose.yml` | Sobe o PostgreSQL local |
| `.env.example` | Variáveis de ambiente de backend e frontend |

## Rodando localmente

1. Suba o banco:

   ```bash
   docker compose up -d db
   ```

2. Backend:

   ```bash
   cd backend
   cp ../.env.example .env   # ajuste DATABASE_URL/DJANGO_SECRET_KEY se necessário
   uv sync
   uv run manage.py migrate
   uv run manage.py createsuperuser   # opcional, para acessar /admin/
   uv run manage.py runserver
   ```

   API disponível em `http://localhost:8000/api/`, admin em `http://localhost:8000/admin/`.

3. Frontend (em outro terminal):

   ```bash
   cd frontend
   cp ../.env.example .env.local   # mantém só NEXT_PUBLIC_API_URL
   npm install
   npm run dev
   ```

   Interface disponível em `http://localhost:3000`.

## Dados de exemplo

```bash
cd backend
uv run manage.py seed_demo_data
```

## Testes

```bash
cd backend
uv run pytest
```

## Deploy em produção

Guia completo (front-end estático no HostGator + back-end Django em Docker na VPS Hostinger) em [DEPLOY.md](DEPLOY.md).
