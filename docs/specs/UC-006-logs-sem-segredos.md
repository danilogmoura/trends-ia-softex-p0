# UC-006 — Logs de execução sem segredos

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-006 |
| Title | Logs de execução sem segredos |
| Layer | Application |
| Nivel | Avancado |
| Depends On | [UC-004] |
| Status | COMPLETED |

## Actors

- Quem executa e precisa entender o que aconteceu (terminal ou painel do portal).

## Preconditions

- Fluxo e falhas prontos (UC-002, UC-003).

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** eventos do fluxo em `analisar`.
- **Outputs:** linhas no `stderr` via `logging` da biblioteca padrão. Nunca no `stdout`.
- **Isolation Boundary:** sem biblioteca de log extra, sem arquivo de log.

## UseCase Details

- `main` configura o `logging` uma vez (nível INFO, saída no stderr).
- `analisar` registra: início com o **tamanho** da entrada, tentativa n de N, categoria da
  falha, sucesso com duração.

## Business Rules

- Nenhum log contém a chave, o texto dos ingredientes ou a resposta bruta do modelo.
- O `stdout` continua reservado ao JSON validado.

## Acceptance Criteria

- Execução de `analisar` com `chamar` falso: os registros capturados contêm início,
  tentativa e sucesso, e nenhum contém a chave, o texto de entrada nem a resposta bruta.
- Com falha simulada esgotando as tentativas, há um registro por tentativa com a categoria.
- `main` em sucesso: o stdout continua sendo lido por `json.loads` sem erro.

## In Scope

- Configuração do `logging` e os registros acima.

## Out of Scope

- Controle de verbosidade, arquivo, rotação, métricas.
