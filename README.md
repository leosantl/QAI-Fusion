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
| Frontend | Next.js, React, TypeScript, Tailwind CSS, shadcn/ui, TanStack Query |
| Backend | Python, FastAPI, Pydantic, SQLAlchemy, Alembic |
| IA clássica | scikit-learn |
| Computação quântica | Qiskit, Qiskit Aer |
| Infraestrutura | PostgreSQL, Redis, Celery, Docker Compose, MinIO |

## Pré-requisitos

- Docker e Docker Compose
- Para desenvolvimento local sem containers: Python 3.11+ e Node.js 20+

## Instalação e execução (desenvolvimento)

```bash
cp .env.example .env
docker compose up -d postgres redis minio
cd apps/api
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
alembic upgrade head
uvicorn app.main:app --reload
```

Em outro terminal, para o frontend:

```bash
cd apps/web
npm install
npm run dev
```

A API fica disponível em `http://localhost:8000/api/v1` (docs interativas em `/docs`), e o
frontend em `http://localhost:3000`.

## Testes

```bash
cd apps/api && pytest
```

## Estrutura do repositório

```
qai-fusion/
├── apps/
│   ├── web/        # Next.js
│   └── api/         # FastAPI
├── engines/
│   ├── ai-engine/
│   ├── quantum-engine/
│   ├── qml-engine/
│   ├── optimization-engine/
│   └── hybrid-engine/
├── packages/        # schemas e config compartilhados
├── datasets/         # amostras e manifests
├── docs/             # documentação técnica e científica
├── infrastructure/   # docker, nginx, scripts
└── tests/            # integração, e2e, científicos
```

## Status e honestidade científica

Este projeto não declara uma funcionalidade concluída sem implementação e teste, não apresenta
simulação como execução em hardware real, e não afirma vantagem quântica sem evidência
experimental. Consulte `PROJECT_STATUS.md` para o estado atual de cada módulo.
