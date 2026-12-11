# UC-004 — Instruções e configuração para terceiros

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-004 |
| Title | Instruções e configuração para terceiros |
| Layer | Entrega |
| Nivel | Intermediario |
| Depends On | [UC-003] |
| Status | COMPLETED |

## Actors

- Pessoa que nunca viu o projeto, clona o repositório e segue só o README.

## Preconditions

- Fluxo e tratamento de falhas prontos (UC-002, UC-003).

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** nada em execução — são arquivos de entrega.
- **Outputs:** `README.md` atualizado, `.env.example`, `.gitignore`.
- **Isolation Boundary:** documentar sem expor credencial; nenhuma funcionalidade nova.

## UseCase Details

- README com passos exatos: criar venv, `pip install -r requirements.txt`, copiar
  `.env.example` para `.env`, executar; exemplos reais de entrada e saída (capturados de
  execução, não inventados); tabela das falhas tratadas e da mensagem de cada uma.
- `.env.example` com todas as variáveis que `carregar_config` lê, sem valor real.
- `.gitignore` cobrindo `.env`, `.venv/`, `__pycache__/` e caches de teste.

## Business Rules

- `.env.example` lista exatamente as variáveis lidas por `carregar_config`.
- Nenhuma credencial real em documento, exemplo ou histórico do repositório.

## Acceptance Criteria

- Um teste compara os nomes `LLM_*` do `.env.example` com a lista de variáveis exposta por
  `config` e falha se divergirem (teste de consistência entre dois arquivos: não há
  comportamento a exercitar, por isso a prova é por leitura).
- `git ls-files` não lista `.env`; nenhum arquivo versionado contém a chave real.
- O README não usa frases vagas como "instale as dependências necessárias": cada passo é um
  comando copiável.

## In Scope

- README, `.env.example`, `.gitignore`, exemplos reais, rito de branch + PR.

## Out of Scope

- Validação do README numa máquina limpa (UC-007).
