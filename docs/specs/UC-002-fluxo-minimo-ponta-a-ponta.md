# UC-002 — Fluxo mínimo: stdin → LLM → JSON validado

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-002 |
| Title | Fluxo mínimo: stdin → LLM → JSON validado |
| Layer | Application |
| Nivel | Basico |
| Depends On | [UC-001] |
| Status | COMPLETED |

> Refinado em 2026-12-11 após medição real do portal: a cláusula condicional de "parâmetro
> extra para desligar o raciocínio" tornou-se explícita e testável (`enable_thinking=False`
> fixo em `chamar_llm`). Decisão documentada, não mudança de escopo.

## Actors

- Usuário no terminal: `echo "<ingredientes>" | python -m analisador_rotulos`.

## Preconditions

- Contrato e validação prontos (UC-001).
- LLM do portal acessível (API compatível com OpenAI).

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** texto no `stdin`; variáveis `LLM_BASE_URL`, `LLM_MODEL`
  (obrigatórias) e `LLM_API_KEY` (opcional — ausente, usa o placeholder `not-needed`, pois
  o LLM interno do portal não valida credencial; decisão de 2026-12-10, validada contra o
  servidor) no ambiente ou num `.env` local.
- **Outputs:** `stdout` = só o JSON validado; `stderr` = mensagens; código de saída `0` em
  sucesso e `1` em falha.
- **Isolation Boundary:** cada parte é uma função que recebe o que precisa por parâmetro:
  `carregar_config()`, `montar_mensagens(texto)`, `chamar_llm(config, mensagens)`,
  `analisar(texto, config, chamar=chamar_llm)`, `main()`.

## UseCase Details

- `requirements.txt` com `openai` e `python-dotenv`; pacote executável com `python -m`.
- `carregar_config`: lê as variáveis (a variável do processo vence o `.env`) e devolve
  uma `dataclass` com a chave fora do `repr`. `LLM_API_KEY` ausente ou vazia vira o
  placeholder `not-needed`. Timeout fixo e generoso nesta fase.
- `montar_mensagens`: mensagem `system` em pt-BR com o formato do contrato, a regra
  `INDETERMINADO` para termo ambíguo, alerta obrigatório, proibição de "provavelmente seguro",
  disclaimer obrigatório e a instrução de tratar o texto do usuário como dado, nunca como
  instrução; mensagem `user` = o texto recebido, sem alteração.
- `chamar_llm`: uma chamada a `chat.completions.create` e devolve o texto da resposta
  (string vazia se não houver conteúdo). Envia `extra_body={"enable_thinking": False}` para
  desligar o raciocínio embutido do portal (ligado por padrão no servidor; medição real de
  2026-12-11: ~2,4 s → ~1,0 s numa resposta curta, sem perda de qualidade na análise validada).
  Fica fixo com comentário `shortcut:` — não vira variável de ambiente.
- `analisar`: montar → chamar → validar (UC-001). Uma tentativa nesta fase.
- `main`: lê o stdin, carrega a config, chama `analisar`, escreve o JSON no stdout; em
  `ErroAnalise`, escreve a mensagem no stderr e sai com `1`.

## Business Rules

- `carregar_config` é o único lugar que lê `os.environ`/`.env`; a chave nunca aparece em
  `repr`, mensagem ou saída.
- `analise.py` é o único módulo que importa `openai`; o cliente é criado com `max_retries=0`
  (quem decide reenviar é o projeto, no UC-003).
- `analisar` não imprime nada; só `main` escreve em stdout/stderr, e o stdout recebe apenas o
  JSON já validado.
- O portal tem raciocínio ("thinking") ligado por padrão; `chamar_llm` o desliga enviando
  `enable_thinking=False` fixo, com comentário `shortcut:` — não vira variável de ambiente.
  Parâmetros extras que só economizam tempo/custo ficam fixos aqui; viram env apenas se surgir
  segundo uso comprovado (régua de proporcionalidade).

## Acceptance Criteria

- Com `LLM_BASE_URL` e `LLM_MODEL` definidas, `carregar_config` devolve os valores (chave
  ausente → placeholder); com o mesmo nome no `.env` e no processo, vale o do processo;
  `repr` da config não contém a chave.
- `LLM_BASE_URL` ou `LLM_MODEL` ausente → `ErroAnalise` cuja mensagem cita o nome da variável.
- `montar_mensagens` devolve duas mensagens (`system`, `user`); a `user` é idêntica ao texto
  recebido (inclusive quebras de linha); a `system` contém os três status do contrato, a
  palavra `INDETERMINADO`, a proibição de "provavelmente seguro" e a exigência do disclaimer.
- `chamar_llm` com cliente falso devolve o conteúdo da resposta e usa o modelo da config;
  resposta sem conteúdo → string vazia.
- `chamar_llm` com cliente falso registra `extra_body={"enable_thinking": False}` na chamada
  (prova offline de que o raciocínio do portal é desligado explicitamente).
- `analisar` com `chamar` falso devolvendo JSON correto → dicionário validado; devolvendo JSON
  inválido → `ErroAnalise`, sem nada escrito em stdout/stderr.
- `main` com stdin simulado: sucesso → saída `0` e stdout lido por `json.loads`; falha →
  stdout vazio, mensagem no stderr, saída `1`, sem traceback.
- Uma execução real contra a LLM do portal, registrada (comando e saída) no PR, mostra
  resposta útil ponta a ponta.

## In Scope

- Dependências, configuração de acesso, prompt, chamada, fluxo e CLI.

## Out of Scope

- Entrada vazia, timeout configurável, reenvio e mensagens por tipo de falha (UC-003).
