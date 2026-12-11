# UC-005 — Parâmetros de geração por variável de ambiente

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-005 |
| Title | Parâmetros de geração por variável de ambiente |
| Layer | Config |
| Nivel | Avancado |
| Depends On | [UC-004] |
| Status | COMPLETED |

## Actors

- Quem executa e quer ajustar a geração sem editar código.

## Preconditions

- Configuração e cliente prontos (UC-002, UC-003).

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** `LLM_TEMPERATURE` (número entre 0 e 2) e `LLM_MAX_TOKENS`
  (inteiro > 0), opcionais, com padrão documentado.
- **Outputs:** dois campos a mais na config, usados só por `chamar_llm`.
- **Isolation Boundary:** prompt, validação e `analisar` não conhecem estes valores.

## UseCase Details

- `carregar_config` lê e valida os dois valores; `chamar_llm` os envia na chamada.
- Valor inválido → `config-invalida` citando a variável, antes de qualquer chamada.
- `.env.example` e README ganham as duas variáveis com seus padrões.

## Business Rules

- Ajustar a geração nunca exige editar prompt, validação ou `analisar`.

## Acceptance Criteria

- Sem as variáveis, o cliente falso recebe os valores padrão documentados.
- Com `LLM_TEMPERATURE=0.7` e `LLM_MAX_TOKENS=800`, o cliente falso recebe exatamente esses
  valores.
- `LLM_TEMPERATURE=5` → `config-invalida` citando a variável, zero chamadas.

## In Scope

- Leitura, validação e envio dos dois parâmetros; documentação.

## Out of Scope

- Timeout e tentativas (já no UC-003); qualquer outro parâmetro sem necessidade comprovada.
