# UC-001 — Contrato da resposta e validação

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-001 |
| Title | Contrato da resposta e validação |
| Layer | Domain |
| Nivel | Basico |
| Depends On | [] |
| Status | COMPLETED |

## Actors

- Função `analisar` (UC-002), que entrega aqui o texto bruto devolvido pelo LLM.

## Preconditions

- Nenhuma. É lógica pura, testável sem LLM, sem rede e sem configuração.

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** o texto bruto devolvido pelo modelo (string).
- **Outputs:** um dicionário validado com apenas os campos do contrato, ou o erro
  categorizado `ErroAnalise` (atributos `categoria` e `mensagem`) com categoria
  `resposta-invalida` e o motivo.
- **Isolation Boundary:** sem I/O, sem `os.environ`, sem `openai`.

Formato do contrato:

```json
{
  "ingredientes": [{"nome": "...", "status": "RESTRITO|LIVRE|INDETERMINADO", "alerta": "..."}],
  "aditivos": [{"codigo": "INS ...", "nome": "...", "funcao": "..."}],
  "disclaimer": "..."
}
```

## UseCase Details

- Remover cerca markdown (```` ```json ````) que envolva o JSON e fazer o parse.
- Conferir campos obrigatórios e tipos; `status` dentro dos três valores; `alerta` não vazio
  quando o status é `RESTRITO` ou `INDETERMINADO`; `disclaimer` não vazio.
- Devolver um dicionário novo só com os campos do contrato (campos extras são descartados,
  para que nada não validado seja exibido).
- Oferecer a função de serialização usada por todo consumidor (`json.dumps` com
  `ensure_ascii=False`), para CLI e HTTP não divergirem.

## Business Rules

- `validar_resposta` é o **único validador**: nenhuma saída é exibida sem passar por aqui.
- A validação nunca inventa nem preenche dado ausente; campo faltando torna a resposta
  inválida.
- As constantes do contrato (lista de status) são a fonte usada também pelo prompt (UC-002).

## Acceptance Criteria

- JSON completo e correto → dicionário com `ingredientes`, `aditivos` e `disclaimer`.
- Tabela de casos inválidos, um motivo por linha (texto vazio, JSON malformado, campo
  ausente, status fora dos três valores, alerta vazio em `RESTRITO`/`INDETERMINADO`,
  disclaimer vazio) → `ErroAnalise` com categoria `resposta-invalida` em todos.
- JSON dentro de cerca markdown é aceito; JSON precedido de prosa é rejeitado.
- Chave extra no JSON não aparece no dicionário devolvido.

## In Scope

- Constantes do contrato, `validar_resposta`, `ErroAnalise`, função de serialização.

## Out of Scope

- Decidir reenviar (UC-003); montar o prompt e chamar o LLM (UC-002).
