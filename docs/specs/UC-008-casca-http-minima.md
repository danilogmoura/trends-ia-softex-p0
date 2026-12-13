# UC-008 — Casca HTTP mínima para o portal

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-008 |
| Title | Casca HTTP mínima para o portal |
| Layer | Interface |
| Nivel | Avancado |
| Depends On | [UC-007] |
| Status | COMPLETED |

> Requisito vindo do portal fechado (só acesso web, sem shell), não do P0 — ver `AGENTS.md`,
> "Arquitetura e ambiente". Por isso é o mínimo: um módulo `servidor.py`, uma função de
> tratamento, `http.server` da biblioteca padrão.

## Actors

- Avaliador que acessa o container do portal por `http://<host>:<porta-publica>`.

## Preconditions

- CLI completo e testado (UC-001 a UC-007).

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** `POST /analisar` com corpo JSON `{"ingredientes": "<texto>"}`;
  porta interna pela variável `PORTA`.
- **Outputs:** 200 com o **mesmo JSON** que o CLI produz; em falha, JSON
  `{"categoria": "...", "mensagem": "..."}` com a mesma mensagem do CLI.
- **Isolation Boundary:** só traduz requisição → `analisar` → resposta. Não valida conteúdo,
  não monta prompt, não reenvia.

## UseCase Details

- Ler o corpo, extrair `ingredientes`, carregar a config e chamar a mesma `analisar` do CLI.
- Serializar com a mesma função do contrato (UC-001) usada pelo CLI.
- Status: 400 para `entrada-vazia` ou corpo malformado; 504 para `timeout`; 502 para
  `indisponivel` e `resposta-invalida`; 500 para os demais.
- `Dockerfile` mínimo; `.dockerignore` excluindo `.env`; imagem enviada com `docker save`.

## Business Rules

- Zero lógica nova: mesma entrada e mesma resposta do modelo ⇒ mesmo JSON no CLI e no HTTP.
- Credenciais só pelas variáveis de ambiente do portal; nada sensível dentro da imagem.
- Um endpoint só; porta pública nunca fixada no código.

## Acceptance Criteria

- Servidor local em porta livre, com `chamar` falso: `POST` válido → 200 e corpo igual ao
  stdout do CLI para a mesma resposta simulada.
- Corpo com `ingredientes` vazio → 400 com a mesma mensagem do CLI; corpo que não é JSON → 400.
- Falha simulada de timeout esgotada → 504 com a categoria `timeout`.
- Texto maior que 4 KB enviado no corpo é aceito.
- Imagem construída localmente ≤ 1024 MB e sem `.env` (conferido com `docker history`/listagem
  dos arquivos da imagem).
- Evidência registrada no README: uma requisição válida e uma falha controlada pela porta
  pública do portal.

## In Scope

- `servidor.py`, `Dockerfile`, `.dockerignore`, testes locais e evidência no portal.

## Out of Scope

- `/health`, `/ready`, warmup, vários endpoints, workers, streaming, páginas web, TLS,
  autenticação (Fora de Escopo).
