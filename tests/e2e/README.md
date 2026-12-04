# E2E — fluxo de aceitação completo

Suíte Playwright que automatiza o fluxo de aceitação descrito no prompt mestre e no
`ROADMAP.md`: **login → criar projeto → importar dataset → treinar algoritmo clássico →
construir e executar circuito quântico → executar experimento híbrido → comparar resultados →
checar histórico**.

Roda contra serviços reais (API FastAPI real + PostgreSQL real + navegador Chromium real) — sem
dados mockados. Não cobre exportação de relatório (PDF/CSV/JSON): essa funcionalidade ainda não
existe (ver `PROJECT_STATUS.md`, item "Benchmarks e relatórios — PENDENTE").

## Pré-requisitos

- PostgreSQL acessível conforme `apps/api/.env` (`docker compose up -d postgres` ou uma instância
  local).
- `apps/api/.venv` com as dependências instaladas (`cd apps/api && python -m venv .venv &&
  source .venv/bin/activate && pip install -r requirements.txt && alembic upgrade head`).
- Dependências do frontend instaladas (`cd apps/web && npm install`).

O `playwright.config.ts` sobe a própria API (porta 8100) e o próprio frontend (porta 3100) como
processos de teste — isolados das portas de desenvolvimento padrão (8000/3000) — e injeta
`CORS_ALLOWED_ORIGINS=http://localhost:3100` na API de teste. Os dois processos usam o mesmo
banco de dados configurado em `apps/api/.env`; cada execução cria um usuário/organização com
e-mail único (timestamp + random), então execuções repetidas não colidem.

## Executar

```bash
cd tests/e2e
npm install
npx playwright test
```

Usa o Chromium já instalado no ambiente (`/opt/pw-browsers/chromium` por padrão; sobrescreva com
`PLAYWRIGHT_CHROMIUM_PATH` se necessário). Para instalar as dependências sem baixar outro
Chromium: `PLAYWRIGHT_SKIP_BROWSER_DOWNLOAD=1 npm install`.
