# UC-003 — Falhas previsíveis e reenvio limitado

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-003 |
| Title | Falhas previsíveis e reenvio limitado |
| Layer | Application |
| Nivel | Intermediario |
| Depends On | [UC-002] |
| Status | COMPLETED |

## Actors

- Usuário no terminal, que recebe uma mensagem clara em vez de um traceback.

## Preconditions

- Fluxo mínimo funcionando (UC-002).

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** texto possivelmente vazio; `LLM_TIMEOUT_SEGUNDOS` e
  `LLM_MAX_TENTATIVAS` (opcionais, com padrão documentado).
- **Outputs:** `ErroAnalise` com uma destas categorias e mensagem em pt-BR que diz o que
  fazer: `entrada-vazia`, `config-invalida`, `credencial-invalida`, `timeout`,
  `indisponivel`, `resposta-invalida`.
- **Isolation Boundary:** `chamar_llm` traduz as exceções da `openai` para `ErroAnalise`;
  nenhuma exceção da biblioteca chega ao `main`.

## UseCase Details

- **Entrada vazia** (só espaços/quebras): bloqueada em `analisar` antes de chamar o LLM.
- **Configuração:** variável ausente, `LLM_BASE_URL` sem `http(s)://`, timeout ou tentativas
  que não sejam inteiro > 0 → `config-invalida` citando a variável.
- **Comunicação:** timeout → `timeout`; falha de conexão, 429 ou 5xx → `indisponivel`;
  401/403 → `credencial-invalida`.
- **Reenvio:** `analisar` repete a mesma solicitação até `LLM_MAX_TENTATIVAS` para
  `timeout`, `indisponivel` e `resposta-invalida`; esgotado, devolve o último erro dizendo
  que as tentativas acabaram. Reenvio imediato, sem espera entre tentativas.

## Business Rules

- `analisar` é o único dono da política de reenvio; o cliente continua com `max_retries=0`.
- `entrada-vazia`, `config-invalida` e `credencial-invalida` **nunca** são reenviadas.
- Nenhuma mensagem contém a chave, cabeçalho de autenticação ou traceback.
- Resposta não validada nunca é exibida, nem depois de esgotar as tentativas.

## Acceptance Criteria

- Entrada só com espaços e quebras → `entrada-vazia` e o `chamar` falso foi chamado **zero**
  vezes.
- `LLM_TIMEOUT_SEGUNDOS=abc` → `config-invalida` citando a variável, zero chamadas.
- `chamar` falso que sempre lança timeout, com limite 3 → exatamente 3 chamadas e mensagem
  final de tentativas esgotadas.
- `chamar` falso que devolve JSON inválido e depois válido → sucesso na 2ª chamada.
- Credencial rejeitada (401) → `credencial-invalida` após 1 chamada.
- `chamar_llm` com cliente falso que lança cada exceção da `openai` → a categoria esperada.
- Para cada categoria, `main` escreve a mensagem no stderr, stdout vazio, saída `1`.

## In Scope

- Bloqueio de entrada vazia, validação dos valores de configuração, tradução de exceções,
  reenvio limitado e mensagens.

## Out of Scope

- Espera progressiva entre tentativas, cache, limite de custo (Fora de Escopo).
