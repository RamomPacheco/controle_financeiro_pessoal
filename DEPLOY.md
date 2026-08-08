# Deploy: front-end no HostGator + back-end na VPS Hostinger

Arquitetura: o **front-end** (Next.js) é exportado como site 100% estático (HTML/CSS/JS puro — nada de Node rodando no HostGator) e sobe pro `public_html/` da hospedagem compartilhada. O **back-end** (Django) roda em Docker numa VPS, atrás de Nginx com HTTPS.

```
seudominio.com          → HostGator (arquivos estáticos)
api.seudominio.com      → VPS Hostinger (Django + Postgres em Docker)
```

Pré-requisito: o domínio precisa estar configurado pra você poder criar um registro DNS tipo A apontando `api.seudominio.com` pro IP da VPS. Se o domínio foi comprado/registrado junto com o HostGator, isso se faz na "Zone Editor" do cPanel; se foi noutro registrador, no painel de DNS de lá.

---

## Parte 1 — VPS Hostinger (back-end)

### 1.1 Acesso inicial e Docker

```bash
ssh root@SEU_IP_DA_VPS
```

Instale o Docker (script oficial, cobre Ubuntu/Debian):

```bash
curl -fsSL https://get.docker.com | sh
systemctl enable --now docker
```

### 1.2 Clonar o repositório

```bash
apt-get update && apt-get install -y git
mkdir -p /opt/apps && cd /opt/apps
git clone https://github.com/RamomPacheco/controle_financeiro_pessoal.git
cd controle_financeiro_pessoal
```

Guarde esse caminho (`/opt/apps/controle_financeiro_pessoal`) — vai precisar dele no secret `VPS_PROJECT_PATH` da Parte 4.

### 1.3 Configurar as variáveis de ambiente

```bash
cp .env.prod.example .env
cp backend/.env.prod.example backend/.env
```

Edite os dois:

- **`.env`** (raiz): `POSTGRES_PASSWORD` — escolha uma senha forte.
- **`backend/.env`**:
  - `DATABASE_URL`: mesma senha do passo acima, no formato `postgres://finance:SENHA@db:5432/finance` (o host é `db`, não `localhost` — é o nome do serviço no compose).
  - `DJANGO_SECRET_KEY`: gere com `python3 -c "import secrets; print(secrets.token_urlsafe(50))"`.
  - `DJANGO_ALLOWED_HOSTS=api.seudominio.com`
  - `CORS_ALLOWED_ORIGINS=https://seudominio.com,https://www.seudominio.com`
  - `CSRF_TRUSTED_ORIGINS=https://seudominio.com,https://www.seudominio.com`
  - `DJANGO_SECURE_SSL_REDIRECT=false` **por enquanto** — só volte pra `true` depois que o HTTPS estiver funcionando (passo 1.6), senão o Nginx entra num loop de redirecionamento antes do certificado existir.
  - `REFRESH_COOKIE_DOMAIN=.seudominio.com` — domínio pai compartilhado entre front e API, com ponto na frente, pro cookie httpOnly do login funcionar entre os dois subdomínios.

### 1.4 Subir os containers

Antes, confira espaço em disco — o build do backend + a imagem do Postgres somam uns 4GB, e o `docker compose up --build` falha com "no space left on device" no meio da extração das camadas se não houver isso livre:

```bash
df -h /
```

```bash
docker compose -f docker-compose.prod.yml up -d --build
docker compose -f docker-compose.prod.yml logs -f backend
```

O `entrypoint.sh` roda `migrate` e `collectstatic` sozinho a cada subida. Espere ver `Listening at: http://0.0.0.0:8000` e confirme:

```bash
curl -i http://127.0.0.1:8000/api/accounts/
```

Deve responder `200`. Se quiser, popule dados de exemplo:

```bash
docker compose -f docker-compose.prod.yml exec backend python manage.py seed_demo_data
docker compose -f docker-compose.prod.yml exec backend python manage.py createsuperuser
```

`Ctrl+C` pra sair dos logs (não derruba os containers, eles têm `restart: unless-stopped`).

### 1.5 Nginx como proxy reverso

```bash
apt-get install -y nginx
cp deploy/nginx/api.conf /etc/nginx/sites-available/api.seudominio.com
```

Edite `/etc/nginx/sites-available/api.seudominio.com` e troque `api.seudominio.com` pelo seu domínio real (duas ocorrências). Depois:

```bash
ln -s /etc/nginx/sites-available/api.seudominio.com /etc/nginx/sites-enabled/
nginx -t && systemctl reload nginx
```

### 1.6 HTTPS com Certbot

Antes disso, confirme que o DNS de `api.seudominio.com` já está apontando pro IP da VPS (`dig api.seudominio.com` deve devolver o IP certo — propagação pode levar de minutos a algumas horas).

```bash
apt-get install -y certbot python3-certbot-nginx
certbot --nginx -d api.seudominio.com
```

Ele edita o `api.conf` sozinho, adiciona o bloco `listen 443 ssl` e configura renovação automática (`systemctl status certbot.timer` pra conferir). Depois que isso funcionar, volte no `backend/.env` e mude `DJANGO_SECURE_SSL_REDIRECT=true`, então:

```bash
docker compose -f docker-compose.prod.yml up -d backend
```

### 1.7 Firewall (recomendado)

```bash
ufw allow OpenSSH
ufw allow "Nginx Full"
ufw enable
```

Isso garante que só as portas 22 (SSH), 80 e 443 ficam expostas — a porta 8000 do Django já só escuta em `127.0.0.1` (veja `docker-compose.prod.yml`), então nem precisa de regra pra ela.

**Checkpoint**: `https://api.seudominio.com/api/accounts/` deve responder `200` com cadeado válido no navegador.

---

## Parte 2 — HostGator (front-end)

### 2.1 Ajustar a URL da API

Antes do primeiro build, edite [`frontend/.env.production`](frontend/.env.production) com o domínio real:

```
NEXT_PUBLIC_API_URL=https://api.seudominio.com/api
```

Esse arquivo é commitado (não tem segredo, é só a URL pública da API) — o GitHub Actions da Parte 4 já vai usar ele.

### 2.2 Primeiro upload manual (sem esperar o CI)

Localmente:

```bash
cd frontend
npm install
npm run build
```

Isso gera `frontend/out/` — puro HTML/CSS/JS. No cPanel do HostGator:

1. **Gerenciador de Arquivos** → entre em `public_html/`.
2. Se já tiver algo lá (página padrão do HostGator, `cgi-bin/`, etc.), limpe antes de subir o app novo.
3. Faça upload de **todo o conteúdo** de `frontend/out/` (não a pasta `out` em si, o conteúdo dela) direto pra dentro de `public_html/`. Mais fácil: compacte `out/` num `.zip`, envie, e use "Extrair" no próprio Gerenciador de Arquivos.

Teste: `https://seudominio.com` deve carregar o Dashboard.

### 2.3 Checklist específico de hospedagem estática

- O front faz roteamento client-side, mas cada rota também precisa existir como arquivo (`accounts/index.html`, etc.) pra funcionar em acesso direto/refresh — o `trailingSlash: true` do [`next.config.ts`](frontend/next.config.ts) já cuida disso.
- Página 404: o Apache do cPanel não sabe da rota `_not-found` do Next por padrão. Se quiser uma 404 customizada, configure em cPanel → **Páginas de Erro** apontando pra `/404.html` (o build já gera esse arquivo).
- HTTPS no domínio principal: HostGator geralmente já oferece **AutoSSL** grátis em cPanel → **SSL/TLS Status** → "Run AutoSSL". Ative antes de divulgar o site.

---

## Parte 3 — Verificação de ponta a ponta

1. Abra `https://seudominio.com` — Dashboard carrega com dados reais (não a mensagem de erro de conexão).
2. Abra o DevTools → aba Network → confirme que as chamadas vão pra `https://api.seudominio.com/api/...` e voltam `200`, sem erro de CORS no console.
3. Crie uma conta/categoria/transação de teste pelas páginas CRUD e confirme que aparece no Dashboard.
4. `https://api.seudominio.com/admin/` deve pedir login (Django admin) — cria confiança de que o backend está saudável e te dá uma UI de emergência pra mexer nos dados sem depender do front.

---

## Parte 4 — Automatizar com GitHub Actions (opcional, mas já preparado)

Dois workflows prontos:

- [`.github/workflows/deploy-frontend.yml`](.github/workflows/deploy-frontend.yml) — builda e sobe `frontend/out/` via FTP no `public_html/` a cada push em `main` que toque `frontend/**`.
- [`.github/workflows/deploy-backend.yml`](.github/workflows/deploy-backend.yml) — entra na VPS via SSH, dá `git pull` e reconstrói o container do backend a cada push em `main` que toque `backend/**`.

### 4.1 Secrets do repositório (Settings → Secrets and variables → Actions)

**Para o frontend (FTP do HostGator)** — pegue em cPanel → **Contas FTP** (crie uma conta FTP dedicada em vez de usar a principal, é mais seguro):

| Secret | Valor |
|---|---|
| `HOSTGATOR_FTP_SERVER` | host FTP do HostGator (geralmente `ftp.seudominio.com` ou o IP do servidor) |
| `HOSTGATOR_FTP_USERNAME` | usuário da conta FTP |
| `HOSTGATOR_FTP_PASSWORD` | senha da conta FTP |
| `HOSTGATOR_FTP_TARGET_DIR` | opcional — caminho relativo ao diretório raiz do FTP (padrão `./public_html/`) |

**Para o backend (SSH na VPS)** — gere um par de chaves dedicado pro deploy, não use sua chave pessoal:

```bash
ssh-keygen -t ed25519 -f deploy_key -N ""
# cole deploy_key.pub em ~/.ssh/authorized_keys da VPS (usuário root ou um usuário deploy dedicado)
```

| Secret | Valor |
|---|---|
| `VPS_HOST` | IP da VPS Hostinger |
| `VPS_USER` | `root` (ou o usuário dedicado que você criar) |
| `VPS_SSH_KEY` | conteúdo de `deploy_key` (a chave **privada**) |
| `VPS_PROJECT_PATH` | `/opt/apps/controle_financeiro_pessoal` (caminho do passo 1.2) |

Depois disso, todo `git push` pra `main` já dispara o deploy correspondente automaticamente. Pra rodar manualmente sem esperar um push, use a aba **Actions** → escolha o workflow → **Run workflow**.

---

## Parte 5 — Bot do Telegram (opcional)

Permite consultar saldo, lançar transações e gerenciar assinaturas mensais
direto pelo chat, via webhook oficial do Telegram (sem serviço extra, roda
dentro do próprio backend Django).

1. Fale com **@BotFather** no Telegram, `/newbot`, escolha um nome — ele te dá
   um **token**.
2. Fale com **@userinfobot** (ou similar) pra descobrir o seu **chat_id**
   numérico.
3. Gere um segredo aleatório pro webhook:
   ```bash
   python3 -c "import secrets; print(secrets.token_urlsafe(32))"
   ```
4. Preencha no `backend/.env` da VPS:
   ```
   TELEGRAM_BOT_TOKEN=<token do BotFather>
   TELEGRAM_WEBHOOK_SECRET=<segredo gerado>
   TELEGRAM_ALLOWED_CHAT_ID=<seu chat_id>
   ```
5. Suba o backend com as novas envs (`docker compose -f docker-compose.prod.yml up -d --build backend`) e registre o webhook:
   ```bash
   docker compose -f docker-compose.prod.yml exec backend python manage.py telegram_set_webhook https://api.seudominio.com
   ```
6. Mande `/ajuda` pro bot no Telegram — ele deve responder com a lista de comandos.

O webhook exige HTTPS, então não dá pra testar em `localhost` sem um túnel
(ex.: `ngrok http 8000`) apontando o `telegram_set_webhook` pra URL do túnel.

---

## Manutenção

- **Atualizar o backend manualmente** (sem CI): `ssh` na VPS, `cd` no projeto, `git pull`, `docker compose -f docker-compose.prod.yml up -d --build backend`.
- **Ver logs**: `docker compose -f docker-compose.prod.yml logs -f backend`.
- **Backup do banco**: `docker compose -f docker-compose.prod.yml exec db pg_dump -U finance finance > backup-$(date +%F).sql`.
- **Renovação do certificado HTTPS**: automática via `certbot.timer`; confirme de vez em quando com `certbot renew --dry-run`.
