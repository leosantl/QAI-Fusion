# ROADMAP

## MVP — QAI Fusion Core (Hybrid Intelligence Laboratory)

Objetivo: comprovar a integração real entre IA clássica, circuitos quânticos simulados e
processamento híbrido.

| Prioridade | Funcionalidade | Status |
|---|---|---|
| P0 | Login, projetos, dashboard, upload e validação de datasets | Feito (backend + frontend) |
| P0 | Algoritmos clássicos e treinamento | Feito |
| P0 | Circuitos quânticos e simulador local | Feito |
| P0 | VQC ou Quantum Kernel funcional | Feito (Quantum Kernel) |
| P0 | Max-Cut com QAOA em pequena escala | Feito |
| P0 | Orquestrador e histórico persistido | Feito |
| P0 | Comparação de resultados e testes ponta a ponta | Feito — suíte Playwright versionada em `tests/e2e/` cobrindo o fluxo completo (exceto exportação de relatório) |
| P1 | Relatórios PDF, CSV e JSON | Pendente |
| P2 | Hardware quântico remoto autorizado | Bloqueado (credenciais) |
| P3 | Marketplace de algoritmos e recursos comerciais avançados | Pendente |

Fluxo de aceitação: usuário autentica → cria projeto → importa dataset → executa algoritmo
clássico → cria circuito → executa simulação → executa experimento híbrido → compara resultados →
consulta histórico → exporta relatório. Automatizado de ponta a ponta (navegador real, API real)
em `tests/e2e/specs/acceptance.spec.ts`, exceto o último passo (exportar relatório), que ainda não
existe como funcionalidade.

## Evolução pós-MVP

- **Consolidação científica:** mais algoritmos, benchmarks, análise estatística e circuitos.
- **Hardware real:** provedores, credenciais, jobs, filas, ruído, comparação com simuladores.
- **Inteligência híbrida avançada:** seleção experimental de algoritmos, modelos adaptativos,
  pesquisa em reinforcement learning quântico.
- **Produto comercial:** multi-tenancy, planos, limites de execução, gestão de custos, APIs
  comerciais, auditoria empresarial.

Os prazos não são fixados aqui como garantias; o progresso real é rastreado em
`PROJECT_STATUS.md` e `CHANGELOG.md`.
