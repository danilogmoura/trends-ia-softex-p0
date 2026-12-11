# UC-007 — Testes sem chamada real e validação em ambiente limpo

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-007 |
| Title | Testes sem chamada real e validação em ambiente limpo |
| Layer | Entrega |
| Nivel | Avancado |
| Depends On | [UC-005, UC-006] |
| Status | COMPLETED |

## Actors

- Pessoa que clona o repositório sem credencial e roda `pytest`.

## Preconditions

- Funcionalidades de UC-001 a UC-006 prontas, com seus testes.

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** o repositório clonado; nenhuma credencial real.
- **Outputs:** `pytest` verde sem rede e sem `.env`; seção do README com a validação em
  ambiente limpo.
- **Isolation Boundary:** os testes nunca dependem do `.env` nem das variáveis `LLM_*` de quem
  executa.

## UseCase Details

- Todos os testes usam `chamar`/cliente falsos; nenhum chama a LLM real.
- Uma fixture automática em `tests/conftest.py` remove as variáveis `LLM_*` e impede a
  leitura do `.env` local durante os testes.
- README documenta a versão do Python e as versões das bibliotecas usadas
  (`requirements.txt` com versões fixas).
- Validação em ambiente limpo: clone novo, venv nova, seguir só o README; registrar no README
  o que foi feito, o que deu errado e o que foi corrigido.

## Business Rules

- A suíte roda inteira sem rede e sem credencial.

## Acceptance Criteria

- Com um `.env` contendo valores falsos na raiz, `pytest` passa e nenhum teste lê esses
  valores (prova: um teste confirma que `carregar_config` sem variáveis definidas falha com a
  mensagem de variável ausente).
- `pytest` passa num clone novo, em venv nova, sem `.env` (registrado no README).
- O README informa versão do Python e das bibliotecas, iguais às do `requirements.txt`.

## In Scope

- Fixture de isolamento, versões documentadas, registro da validação em ambiente limpo.

## Out of Scope

- Conjunto de rótulos de referência para avaliação de qualidade (fase futura); meta de
  cobertura.
