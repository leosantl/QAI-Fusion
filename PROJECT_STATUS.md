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
| Docker Compose (postgres, minio, api) | TESTADO | `docker compose up --build` verificado de ponta a ponta: migration automática, registro/login, upload para MinIO real e treino de modelo, todos dentro dos containers. `worker`/`redis`/`web` ainda pendentes (ver Simplificações). |
| Backend FastAPI (app factory, config, health check) | TESTADO | `GET /health` verificado |
| Banco de dados (modelos + migration inicial) | TESTADO | 14 tabelas migradas em PostgreSQL 16 local real |
| Autenticação (registro/login/refresh/me) | TESTADO | 7 testes automatizados (bcrypt + JWT) |

## Módulos funcionais (MVP — QAI Fusion Core)

| Módulo | Status | Observações |
|---|---|---|
| Projects & Datasets API | TESTADO | CRUD de projetos, upload/validação CSV real, versionamento — 8 testes |
| AI Engine (algoritmos clássicos) | TESTADO | 7 algoritmos (scikit-learn) reais sobre o dataset Wine — 6 testes |
| Quantum Computing Engine (circuitos + simulador) | TESTADO | Qiskit Aer real; Bell/GHZ/superposição/parametrizado — 8 testes verificando física (correlação, distribuição) |
| Quantum Machine Learning (Quantum Kernel) | TESTADO | ZZFeatureMap + fidelidade exata via Statevector, comparado a kernels clássicos (linear/RBF) — 3 testes |
| Optimization Engine (QAOA Max-Cut) | TESTADO | QAOA real (COBYLA) comparado a solução exata por força bruta — 3 testes |
| Hybrid Orchestrator | TESTADO | 4 modos (classical/quantum/hybrid/benchmark), experimento compartilhado, comparação factual sem declarar vencedor — 6 testes |
| Benchmarks e relatórios (exportação PDF/CSV/JSON) | PENDENTE | |
| Frontend (login, dashboard, projetos, AI Lab, Quantum Lab, Hybrid Lab) | TESTADO | Next.js (App Router) + TanStack Query, 100% ligado à API real (sem dados mockados). Fluxo completo verificado com Playwright em um navegador real, agora como suíte automatizada versionada (ver linha de Testes abaixo). |
| Testes automatizados | TESTADO | 43 testes de backend (pytest) + lint/build do frontend + suíte e2e Playwright versionada em `tests/e2e/` cobrindo o fluxo de aceitação completo (login → projeto → dataset → treino clássico → circuito quântico → experimento híbrido → comparação → histórico), exceto exportação de relatório (ainda não implementada) |

## Simplificações conscientes (documentadas, não escondidas)

- **Execução síncrona do treino/predição:** `POST /ai/train`, `/quantum/circuits/{id}/execute`,
  `/qml/compare-kernels`, `/optimization/maxcut` e `/hybrid/run` rodam dentro da própria
  requisição HTTP, não enfileirados via Celery/Redis ainda. Os estados de execução (`PENDING`,
  `RUNNING`, `COMPLETED`, `FAILED`, `CANCELLED`) já existem no modelo de dados; a fila assíncrona
  real chega junto da tarefa de Docker/worker.
- **Catálogo de algoritmos como código, não tabela:** não há uma tabela `algorithms` no banco —
  o catálogo vive em `engines/ai-engine/ai_engine/registry.py` e é servido via `GET
  /ai/algorithms`. Evita uma tabela sem rota de escrita até existir um caso de uso real para
  algoritmos definidos em runtime.
- **Quantum Kernel em vez de VQC completo:** o módulo QML implementa um kernel quântico
  (ZZFeatureMap + fidelidade exata) consumido por um SVM de kernel pré-computado, em vez de um
  Variational Quantum Classifier com laço de otimização próprio. O prompt mestre permite
  explicitamente "VQC ou Quantum Kernel funcional" — ambos são válidos; o kernel foi escolhido por
  ter superfície de falha menor e ser mais direto de verificar (fidelidade exata via Statevector,
  sem ruído de shots).
- **Fidelidade exata via Statevector, não contagem de shots:** o kernel quântico calcula overlap
  de estados exatamente (sem amostragem), documentado explicitamente no campo `extra.note` da
  resposta da API. Mais rápido e determinístico para o MVP; uma versão futura com `shots` finitos
  e ruído de hardware real pode ser adicionada sem mudar a interface.
- **Hybrid Orchestrator nunca declara "vantagem quântica":** `comparison_summary` apenas lista
  métricas lado a lado e aponta qual execução teve a maior acurácia *nesta amostra e
  configuração*, com uma nota explícita de que isso não implica superioridade geral de nenhum
  backend — alinhado à regra do prompt mestre de nunca afirmar vantagem quântica sem evidência.
- **Docker Compose sem `worker`/`redis`:** nenhum container seria real — não há código de fila
  (Celery) consumindo-os ainda (ver primeiro item desta lista), então adicioná-los ao
  `docker-compose.yml` seria infraestrutura decorativa. Eles entram junto da implementação real da
  fila assíncrona.
- **Imagem MinIO via `elestio/minio`, não `minio/minio`:** o Docker Hub parou de distribuir
  `minio/minio` gratuitamente (exige login desde 2024). `elestio/minio` é um espelho do mesmo
  binário MinIO upstream, verificado aqui (versão `RELEASE.2025-09-07T16-13-09Z`) com leitura e
  escrita reais através de `MinioObjectStorage` antes de ser adotado — documentado no próprio
  `docker-compose.yml`.
- **Suíte e2e cobre o fluxo de aceitação, não exportação de relatório:** `tests/e2e/` automatiza
  login → projeto → dataset → treino clássico → circuito quântico → experimento híbrido →
  comparação → histórico, contra a API e o Postgres reais (não contra mocks), mas não inclui
  exportação de relatório porque essa funcionalidade ainda não existe (ver "Próximos passos").
- **Correção de hidratação no `AuthProvider`:** o estado inicial de `isLoading` não pode depender
  de `localStorage` (indisponível durante SSR) sem causar um mismatch de hidratação a cada
  navegação de página completa para uma rota autenticada — corrigido fazendo `isLoading` começar
  sempre `true` e resolvendo o token apenas dentro de um `useEffect` (cliente). Esse bug só ficou
  visível ao automatizar o fluxo e2e com `page.goto` (navegação completa), que o teste manual
  anterior não exercitava da mesma forma.
- **Quantum Lab sem histórico persistido na UI:** a API não expõe `GET /quantum/circuits` (lista
  por projeto), só criação e busca por id — então o Quantum Lab mostra o resultado da última
  execução na sessão do navegador, não um histórico entre recarregamentos. Treino de IA já tem
  histórico real (`GET /ai/models`) porque esse endpoint existe.

## Hardware quântico real

BLOQUEADO — depende de credenciais e autorização de um provedor (ex. IBM Quantum). Fora do escopo
do MVP; interface de backend (`BackendType.QUANTUM_HARDWARE`, `GET /quantum/backends`) já modela a
distinção e indica `available: false` para hardware real, mas nenhuma chamada remota é feita.

## Próximos passos imediatos

1. Geração de relatórios (PDF/CSV/JSON) do histórico de experimentos — e então estender
   `tests/e2e/` para cobrir esse passo final do fluxo de aceitação.
2. `GET /quantum/circuits?project_id=` para o Quantum Lab mostrar histórico persistido, como o AI
   Lab já faz.
3. Fila assíncrona real (Celery + Redis) para treino/execução, com os serviços `worker` e `redis`
   adicionados ao `docker-compose.yml` nesse momento.
