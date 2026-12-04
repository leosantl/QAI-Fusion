# PROJECT_STATUS

Última atualização: 2026-12-04

Status possíveis: `IMPLEMENTADO` (código funcional integrado) · `TESTADO` (verificação executada
com resultado registrado) · `PARCIAL` (parte da funcionalidade existe) · `PENDENTE` (não
implementado) · `BLOQUEADO` (depende de acesso/credencial/decisão externa).

## Fundação

| Item | Status | Observações |
|---|---|---|
| Estrutura de repositório | IMPLEMENTADO | apps/, engines/, packages/, docs/, infrastructure/, tests/ |
| Documentação base (README, ARCHITECTURE, ROADMAP, CHANGELOG) | IMPLEMENTADO | este conjunto de arquivos |
| Docker Compose (postgres, redis, minio, api, worker, web) | PENDENTE | |
| Backend FastAPI (app factory, config, health check) | TESTADO | `GET /health` verificado |
| Banco de dados (modelos + migration inicial) | TESTADO | 14 tabelas migradas em PostgreSQL 16 local real |
| Autenticação (registro/login/refresh/me) | TESTADO | 7 testes automatizados (bcrypt + JWT) |

## Módulos funcionais (MVP — QAI Fusion Core)

| Módulo | Status | Observações |
|---|---|---|
| Projects & Datasets API | TESTADO | CRUD de projetos, upload/validação CSV real, versionamento — 8 testes |
| AI Engine (algoritmos clássicos) | TESTADO | 7 algoritmos (scikit-learn) reais sobre o dataset Wine — 6 testes |
| Quantum Computing Engine (circuitos + simulador) | PENDENTE | |
| Quantum Machine Learning (Quantum Kernel / VQC) | PENDENTE | |
| Optimization Engine (QAOA Max-Cut) | PENDENTE | |
| Hybrid Orchestrator | PENDENTE | |
| Benchmarks e relatórios | PENDENTE | |
| Frontend (dashboard, AI lab, Quantum lab) | PENDENTE | |
| Testes automatizados | PARCIAL | 21 testes de backend (pytest) passando contra PostgreSQL real; faltam testes de engines quânticos, e2e e frontend |

## Simplificações conscientes (documentadas, não escondidas)

- **Execução síncrona do treino/predição:** `POST /ai/train` roda dentro da própria requisição
  HTTP, não enfileirado via Celery/Redis ainda. Os estados de execução (`PENDING`, `RUNNING`,
  `COMPLETED`, `FAILED`) já existem no modelo de dados; a fila assíncrona real chega junto da
  tarefa de Docker/worker.
- **Catálogo de algoritmos como código, não tabela:** não há uma tabela `algorithms` no banco —
  o catálogo vive em `engines/ai-engine/ai_engine/registry.py` e é servido via `GET
  /ai/algorithms`. Evita uma tabela sem rota de escrita até existir um caso de uso real para
  algoritmos definidos em runtime.

## Hardware quântico real

BLOQUEADO — depende de credenciais e autorização de um provedor (ex. IBM Quantum). Fora do escopo
do MVP; interface de backend será preparada para permitir a integração futura sem exigi-la agora.

## Próximos passos imediatos

1. Quantum Engine com Qiskit Aer (Bell/GHZ reais, simulados).
2. Quantum Machine Learning (Quantum Kernel / VQC) sobre o Wine Dataset.
3. Optimization Engine (QAOA Max-Cut vs. solução clássica exata).
4. Hybrid Orchestrator + histórico de execuções comparável.
5. Docker Compose (api, worker, web, postgres, redis, minio) com healthchecks.
6. Frontend Next.js consumindo a API real.
