# ADR 0001 — Monólito modular com workers, sem microsserviços prematuros

## Status

Aceito

## Contexto

O QAI Fusion precisa orquestrar IA clássica, circuitos quânticos simulados, QML e otimização,
com execuções potencialmente longas (treino, simulação, QAOA). O documento de especificação do
produto recomenda explicitamente evitar microsserviços prematuros.

## Decisão

Adotar um backend único (FastAPI) com módulos de domínio bem separados (`domain`, `application`,
`infrastructure`) e workers assíncronos (Celery + Redis) para tarefas computacionais pesadas.
Cada "engine" (AI, Quantum, QML, Optimization, Hybrid) vive como pacote Python isolado em
`engines/`, importado pelos workers — não como serviço de rede separado.

## Consequências

- Deploy e depuração mais simples no estágio de MVP.
- Acoplamento mantido baixo via interfaces de domínio, permitindo extrair um engine para um
  serviço próprio no futuro, se a carga justificar.
- Execuções longas não bloqueiam a API: a fila Redis + workers Celery absorvem o trabalho e a
  API expõe apenas o estado da execução.
