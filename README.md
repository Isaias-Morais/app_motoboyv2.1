# 🚀 App Motoboy V2

Aplicação full-stack (**FastAPI + PostgreSQL + Frontend PWA**) para ajudar motoboys a controlarem **ganhos reais**, **custos por km**, **abastecimentos**, **manutenções** e **lucro líquido diário/mensal**.

---

## 🧱 Tecnologias e Arquitetura

- **Backend:** Python 3.12+, FastAPI, SQLAlchemy 2, Alembic, Pydantic Settings, PyJWT, Argon2 (`argon2-cffi`), SlowAPI, Uvicorn
- **Banco de Dados:** PostgreSQL 16 (suporte a SQLite apenas em testes isolados/E2E)
- **Frontend:** HTML5, CSS3, JavaScript puro, PWA com Service Worker e configuração de API por ambiente (`frontend/config.js`)
- **Qualidade e CI:** `pytest`, `ruff`, Playwright (Chromium), GitHub Actions, Docker & Docker Compose

Estrutura atual do repositório:

```text
backend/
  alembic/          # Migrações versionadas do banco de dados
  app/
    core/           # Settings (pydantic-settings) e logging JSON com request_id
    database/       # Base declarativa, engine (pool/SSL fail-fast), session e get_db
    models/         # Modelos ORM com FKs, checks, índices compostos e timestamps
    repository/     # Camada de acesso a dados e agregações SQL
    routers/        # Endpoints FastAPI REST
    schermas/       # Schemas Pydantic (validação de entrada e saída)
    security/       # Argon2/bcrypt legado, PyJWT, auth Bearer e rate limit
    service/        # Regras de negócio, atomicidade e cronologia de hodômetro
    main.py         # Lifespan, CORS, headers de segurança, /health e /ready
  tests/            # Suíte automatizada pytest isolada
frontend/           # Aplicação web/PWA estática
e2e/                # Testes ponta a ponta com Playwright
```

---

## 🧮 Lógica de Cálculo Financeiro

Os cálculos usam precisão `Decimal` com arredondamento `ROUND_HALF_UP`:

- **Resumo diário (`GET /dashboard/resumo`) — rateio estimado (média móvel de 30 dias):**
  - `custo_por_km = gastos dos últimos 30 dias / km rodados nos últimos 30 dias`
  - `lucro_liquido = ganho_bruto_dia - (km_dia × custo_por_km)`
- **Relatório por período (`GET /dashboard/relatorio`) — caixa realizado (máx. 366 dias):**
  - Agregado diretamente em SQL (`SUM`/`COUNT`/`CASE`)
  - `lucro_liquido = soma dos ganhos - (soma de abastecimentos + soma de manutenções)`

---

## 🩺 Observabilidade e Healthchecks

- **Logs estruturados JSON** com `request_id` (`X-Request-ID`), método, rota, status HTTP e duração (`duration_ms`).
- **`GET /health`** *(liveness)*: retorna `200 {"status": "ok"}`.
- **`GET /ready`** *(readiness)*: executa `SELECT 1` no banco; retorna `200 {"status": "ready"}` ou `503` se o banco estiver indisponível.

---

## ▶️ Como Executar Localmente (Sem Docker)

**Pré-requisitos:** Python `>=3.12`, PostgreSQL `>=16` e Node.js `>=20` (para E2E).

1. Clone e acesse o repositório:

```bash
git clone https://github.com/Isaias-Morais/app_motoboyv2.1.git
cd app_motoboyv2.1
```

2. Crie um banco vazio no PostgreSQL (recomendado separar um banco para testes):

```sql
CREATE DATABASE app_motoboy_teste;
```

3. Crie e ative o ambiente virtual:

- **Linux / macOS:**
```bash
python3 -m venv .venv
source .venv/bin/activate
```
- **Windows (PowerShell):**
```powershell
python -m venv .venv
.venv\Scripts\Activate.ps1
```

4. Instale as dependências:

```bash
pip install -r requirements-dev.txt
```

5. Gere uma `SECRET_KEY` forte (`>= 32` bytes):

```bash
python -c "import secrets; print(secrets.token_urlsafe(48))"
```

6. Copie `.env.example` para `.env` e ajuste os valores (`SECRET_KEY` gerada acima, `DATABASE_URL` e `CORS_ALLOWED_ORIGINS`):

- Em desenvolvimento local, se o PostgreSQL não usa SSL, remova `?sslmode=require` do final da `DATABASE_URL` (em `ENVIRONMENT=production`, o SSL é obrigatório).
- Se a senha do banco contiver caracteres especiais (`@`, `#`, `:`), codifique em formato URL (ex.: `@` → `%40`).

7. Aplique as migrações do banco:

```bash
python -m alembic upgrade head
```

> Use `python -m` para evitar erros de `PATH` no Windows quando a pasta `Scripts` não estiver configurada. Em bancos PostgreSQL antigos com tabelas criadas antes das migrações Alembic, faça backup e confira constraints/`token_version` antes de rodar `python -m alembic stamp head`.

8. Inicie a API:

```bash
python -m uvicorn backend.app.main:app --reload
```

9. Em outro terminal, sirva o frontend:

```bash
python -m http.server 4173 --directory frontend
```

Acesse `http://127.0.0.1:4173/login.html`. Em desenvolvimento, a documentação interativa fica em `http://127.0.0.1:8000/docs` (desabilitada em `ENVIRONMENT=production`).

---

## 🐳 Executar com Docker Compose

```bash
docker compose up --build
```

O `docker-compose.yml` sobe:
- `db`: PostgreSQL 16 com healthcheck
- `migrate`: executa `alembic upgrade head`
- `api`: API FastAPI em `http://127.0.0.1:8000` (healthcheck em `/ready`)
- `frontend`: arquivos estáticos via Nginx em `http://127.0.0.1:4173`

---

## 🚀 Deploy em Produção

1. **Variáveis de ambiente obrigatórias na API** (nunca versione `.env`):
   - `ENVIRONMENT=production` (desabilita `/docs`, `/redoc`, `/openapi.json` e a regex de `localhost` no CORS)
   - `DATABASE_URL=postgresql+psycopg://USUARIO:SENHA@HOST:5432/BANCO?sslmode=require` (`sslmode=require`, `verify-ca` ou `verify-full` é exigido)
   - `SECRET_KEY` aleatória com pelo menos 32 bytes (sem placeholders)
   - `CORS_ALLOWED_ORIGINS=https://seu-frontend.com` (apenas origens HTTPS, sem barra final)
2. **Banco e container da API:**
   - Execute `alembic upgrade head` como etapa de release/pre-deploy antes de subir a API.
   - Suba a API com o `Dockerfile` da raiz (usuário não-root, porta `8000`).
   - Configure healthchecks do provedor em `GET /health` (liveness) e `GET /ready` (readiness).
3. **Frontend (HTTPS obrigatório):**
   - Fora de `localhost`/`127.0.0.1`, `frontend/config.js` exige a URL HTTPS da API via meta tag nos HTMLs:
     ```html
     <meta name="app-api-base-url" content="https://api.seudominio.com">
     ```
     ou definindo `window.APP_API_BASE_URL` antes de carregar `config.js`.
4. **Proxy reverso e múltiplas réplicas:**
   - Atrás de proxy reverso (Nginx, Cloudflare, Render, Railway), configure `--proxy-headers --forwarded-allow-ips=<IP_DO_PROXY>` no `uvicorn` para preservar o IP real do cliente no rate limiting.
   - O rate limiting (`slowapi`) atual usa memória local por processo; ao escalar para mais de uma réplica/worker, configure Redis via `storage_uri` no `Limiter`.

---

## ✅ Testes e Qualidade

### Lint e testes unitários/integração do backend

```bash
python -m ruff check backend
python -m pytest -v
```

### Testes E2E (Playwright)

Requer Node.js `>=20`:

```bash
npm install
npx playwright install chromium
npm run test:e2e
```

> No Windows PowerShell, se a política de execução bloquear `npm.ps1`, use `npm.cmd install`, `npx.cmd playwright install chromium` e `npm.cmd run test:e2e`.

O Playwright sobe automaticamente o frontend estático e uma API isolada em SQLite temporário (aplicando `alembic upgrade head`), removendo o banco temporário ao final.

---

## 📄 Licença

Distribuído sob a licença MIT. Veja [LICENSE](LICENSE).

## 👊 Autor

Desenvolvido por **Isaias Morais**.
