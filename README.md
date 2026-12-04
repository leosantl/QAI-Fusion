# QAI Fusion — Quantum Artificial Intelligence Fusion Platform

QAI Fusion é um ambiente unificado para pesquisadores e desenvolvedores criarem modelos de IA
clássica, executarem circuitos quânticos simulados, aplicarem Quantum Machine Learning e
otimização híbrida, com rastreamento de experimentos, benchmarks e relatórios reproduzíveis.

**Premissa técnica:** o MVP roda em infraestrutura convencional, usando simuladores quânticos
(Qiskit Aer). Integração com hardware quântico real é opcional, depende de credenciais e
autorização, e nunca é apresentada como equivalente a uma execução simulada.

Veja o estado real de implementação em [`PROJECT_STATUS.md`](./PROJECT_STATUS.md) e o plano em
[`ROADMAP.md`](./ROADMAP.md). Decisões de arquitetura ficam em [`docs/architecture/adr/`](./docs/architecture/adr).

## Ambientes do produto

- **Artificial Intelligence Lab** — treino/avaliação/inferência de modelos clássicos.
- **Quantum Computing Lab** — circuit builder, simulador local, medições.
- **Hybrid Intelligence Lab** — orquestrador clássico/quântico/híbrido/benchmark.
- **Scientific Research Lab** — experimentos, benchmarks e relatórios.

## Stack

| Camada | Tecnologias |
|---|---|
| Frontend | Next.js (App Router), React, TypeScript, Tailwind CSS, TanStack Query |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| IA clássica | scikit-learn |
| Computação quântica | Qiskit, Qiskit Aer |
| Infraestrutura | PostgreSQL, MinIO, Docker Compose (Redis/Celery ainda não wireados — ver `PROJECT_STATUS.md`) |

## Pré-requisitos

- Docker e Docker Compose
- Para desenvolvimento local sem containers: Python 3.12 e Node.js 20+

## Instalação e execução

### Opção 1 — stack completa via Docker Compose

```bash
cp .env.example .env   # opcional: ajusta credenciais; os defaults já funcionam
docker compose up --build
```

Isso sobe PostgreSQL, MinIO e a API (com `alembic upgrade head` executado automaticamente no
início do container, via `apps/api/docker-entrypoint.sh`). A API fica disponível em
`http://localhost:8000/api/v1` (docs interativas em `/docs`).

### Opção 2 — API local sem Docker (banco e storage via Docker)

```bash
cp .env.example .env
docker compose up -d postgres minio
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

### Frontend

Em outro terminal, com a API já rodando (por qualquer uma das opções acima):

```bash
cd apps/web
cp .env.example .env.local   # aponta para http://localhost:8000/api/v1 por padrão
npm install
npm run dev
```

O frontend fica disponível em `http://localhost:3000` (registro de conta → dashboard →
projeto → upload de dataset → AI Lab → Quantum Lab).

## Testes

```bash
cd apps/api && pytest        # backend: 43 testes (requer PostgreSQL local — ver docker compose up -d postgres)
cd apps/web && npm run lint && npm run build   # frontend: lint + type-check + build
cd tests/e2e && npm install && npx playwright test   # e2e: fluxo de aceitação completo (ver tests/e2e/README.md)
```

## Estrutura do repositório

```
qai-fusion/
├── apps/
│   ├── web/         # Next.js (login, dashboard, projetos, AI Lab, Quantum Lab, Hybrid Lab)
│   └── api/         # FastAPI
├── engines/
│   ├── ai-engine/
│   ├── quantum-engine/
│   ├── qml-engine/
│   └── optimization-engine/
│       # orquestração híbrida (Hybrid Orchestrator) vive em
│       # apps/api/app/application/services/hybrid_service.py,
│       # combinando estes 4 engines — não é um engine separado
├── packages/        # schemas e config compartilhados
├── datasets/         # amostras e manifests
├── docs/             # documentação técnica e científica
├── infrastructure/   # docker, nginx, scripts
└── tests/
    └── e2e/          # Playwright — fluxo de aceitação completo (ver tests/e2e/README.md)
```

## Status e honestidade científica

Este projeto não declara uma funcionalidade concluída sem implementação e teste, não apresenta
simulação como execução em hardware real, e não afirma vantagem quântica sem evidência
experimental. Consulte `PROJECT_STATUS.md` para o estado atual de cada módulo.
