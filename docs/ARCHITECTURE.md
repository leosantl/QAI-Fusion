# ARCHITECTURE

## Camadas

Presentation → API → Application → Domain → Computational (engines) → Infrastructure → Provider
Integration (simuladores / provedores quânticos remotos).

## Visão geral

```mermaid
flowchart TB
    U[Usuário / Pesquisador] --> WEB[Next.js / React]
    WEB --> API[FastAPI]
    API --> AUTH[Autenticação e autorização]
    API --> EXP[Experiment Manager]
    API --> ORCH[Hybrid Orchestrator]
    EXP --> DB[(PostgreSQL)]
    EXP --> Q[Redis / Fila]
    Q --> W[Workers]
    W --> AI[AI Engine]
    W --> QML[Quantum ML Engine]
    W --> QC[Quantum Circuit Engine]
    W --> OPT[Optimization Engine]
    AI --> ART[(Object Storage)]
    QML --> ART
    QC --> SIM[Simuladores quânticos]
    QC --> HW[Provedores remotos autorizados]
    ORCH --> BENCH[Benchmark Engine]
    BENCH --> DB
    WEB --> DASH[Dashboard e relatórios]
```

## Princípios

- Clean Architecture, SOLID, baixo acoplamento entre camadas.
- Tipagem estática (Pydantic no backend, TypeScript no frontend), validação de entrada na
  borda da API, tratamento de erros centralizado.
- Logging estruturado, auditoria e testes automatizados fazem parte da definição de pronto de
  cada módulo, não um anexo posterior.
- Backend modular com workers separados para tarefas computacionais pesadas (treino, simulação,
  otimização); sem microsserviços prematuros.
- Execuções longas (treino, simulação, QAOA) são assíncronas: a API retorna um identificador de
  execução e o cliente acompanha o estado (`PENDING`, `QUEUED`, `RUNNING`, `COMPLETED`, `FAILED`,
  `CANCELLED`, `TIMEOUT`).

## Pipeline CI (planejado)

```mermaid
flowchart LR
    A[Git Push] --> B[Lint]
    B --> C[Type Check]
    C --> D[Unit Tests]
    D --> E[Integration Tests]
    E --> F[Security Scan]
    F --> G[Build]
    G --> H[Approval]
    H --> I[Deployment]
```

## Decisões arquiteturais

Ver [`docs/architecture/adr/`](./architecture/adr) para registros individuais (ADRs).
