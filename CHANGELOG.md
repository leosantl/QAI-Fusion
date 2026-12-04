# CHANGELOG

Formato baseado em [Keep a Changelog](https://keepachangelog.com/).

## [Unreleased]

### Added

- Estrutura inicial do repositório (apps/, engines/, packages/, docs/, infrastructure/, tests/).
- Documentação base: README.md, PROJECT_STATUS.md, ROADMAP.md, CHANGELOG.md, .env.example.
- ADR 0001: monólito modular com workers (sem microsserviços prematuros).
- Backend FastAPI: app factory, configuração via `pydantic-settings`, `GET /health`, modelos de
  domínio (Organization, User, Project, Dataset, DatasetVersion, Experiment, ExperimentRun,
  Metric, Artifact, QuantumCircuit, CircuitExecution, Report, AuditLog) e migration inicial do
  Alembic (14 tabelas, verificada em PostgreSQL 16 real).
- Autenticação: `POST /auth/register|login|refresh|logout`, `GET /auth/me` com JWT
  (access/refresh) e hashing bcrypt — 7 testes.
- Projects & Datasets API: CRUD de projetos, upload de dataset com validação real de CSV
  (pandas), checksum, versionamento, abstração de armazenamento de objetos
  (`LocalObjectStorage`/`MinioObjectStorage`) — 8 testes.
- AI Engine: 7 algoritmos clássicos reais via scikit-learn (regressão linear/logística, random
  forest, SVM, k-means, MLP, gradient boosting), treino/avaliação/predição persistidos como
  `ExperimentRun` + `Artifact` (modelo serializado) — `GET /ai/algorithms`, `POST /ai/train`,
  `POST /ai/predict`, `GET /ai/models` — 6 testes sobre o dataset Wine real.
- Quantum Computing Engine: construtor de circuitos (gate set H/X/Y/Z/CX/CZ/RX/RY/RZ/SWAP,
  templates bell/ghz/superposition/parametrized) e simulação real via Qiskit Aer —
  `GET /quantum/backends`, `POST /quantum/circuits`, `POST /quantum/circuits/{id}/execute` — 8
  testes verificando a física (correlação Bell/GHZ, distribuição de superposição).
  Quantum Machine Learning: kernel quântico via `ZZFeatureMap` + fidelidade exata por
  `Statevector`, comparado a kernels clássicos (linear e RBF) sobre o mesmo split —
  `POST /qml/compare-kernels` — 3 testes (QAI-EXP-002).
- Optimization Engine: QAOA real (circuito parametrizado + otimizador COBYLA) para Max-Cut,
  sempre comparado a uma solução exata por força bruta — `POST /optimization/maxcut` — 3 testes,
  incluindo verificação do ótimo conhecido em um ciclo ímpar de 5 nós (QAI-EXP-003).
- Hybrid Orchestrator: modos `classical`/`quantum`/`hybrid`/`benchmark` que agrupam execuções de
  motores diferentes sob um único `Experiment` compartilhado (`experiment_service.
  get_or_create_experiment`, reutilizado pelos módulos AI/QML/Optimization/Hybrid) —
  `POST /hybrid/run` — 6 testes. O resumo comparativo (`comparison_summary`) lista métricas lado
  a lado e aponta a maior acurácia observada *nesta amostra*, com nota explícita de que isso não
  implica vantagem geral de nenhum backend (QAI-EXP-004).
- Docker Compose (`docker-compose.yml`) com `postgres`, `minio` e `api`, cada um com healthcheck;
  `apps/api/Dockerfile` (editable installs dos 4 engines) + `docker-entrypoint.sh` (roda `alembic
  upgrade head` antes de iniciar o uvicorn). Verificado de ponta a ponta com `docker compose up
  --build`: migration automática, registro, criação de projeto, upload de dataset para o MinIO
  real dentro do container e treino de um modelo, tudo através dos containers. Usa a imagem
  `elestio/minio` (espelho do MinIO upstream) porque `minio/minio` não é mais distribuída
  gratuitamente no Docker Hub — verificado contra `MinioObjectStorage` antes de adotá-la.
- `GET /datasets?project_id=` para listar os datasets de um projeto (faltava para o frontend
  conseguir mostrar/selecionar datasets existentes) — 2 testes novos.
- Frontend Next.js (`apps/web`, App Router + TypeScript + Tailwind CSS + TanStack Query): login,
  registro, dashboard de projetos, visão geral do projeto (upload e listagem de datasets), AI Lab
  (seleção de dataset/algoritmo, treino, histórico de execuções) e Quantum Lab (templates de
  circuito, execução no simulador, histograma de contagens). 100% ligado à API real, sem dados
  mockados. Fluxo completo verificado com um navegador real via Playwright antes de ser declarado
  pronto: registro → projeto → upload de dataset → treino de modelo → execução de circuito
  quântico, com screenshots confirmando resultados reais (inclusive a correlação Bell 00/11
  ~50/50).
- Hybrid Lab (frontend): página que chama `POST /hybrid/run` para os 4 modos do Hybrid
  Orchestrator, mostra as execuções lado a lado e o `comparison_summary` (incluindo a nota de que
  não implica vantagem geral de nenhum backend) — completa a cobertura de UI dos módulos já
  testados no backend.
- Suíte de testes end-to-end (`tests/e2e/`, Playwright) versionada no repositório, automatizando o
  fluxo de aceitação completo do prompt mestre: registro → login → criar projeto → importar
  dataset → treinar algoritmo clássico → construir e executar circuito quântico → executar
  experimento híbrido → comparar resultados → consultar histórico. Roda contra a API e o
  PostgreSQL reais (sem mocks), com usuário/organização únicos por execução. Não cobre exportação
  de relatório, que ainda não existe como funcionalidade (ver PROJECT_STATUS.md).
- Correção de um bug real de hidratação no `AuthProvider` (`apps/web/src/lib/auth-context.tsx`),
  descoberto ao automatizar o fluxo e2e: o estado `isLoading` dependia de `localStorage` (sem
  acesso durante SSR), causando um mismatch de hidratação em toda navegação completa de página
  para uma rota autenticada. Corrigido fazendo `isLoading` iniciar sempre `true` e resolvendo o
  token apenas dentro de um `useEffect`.
