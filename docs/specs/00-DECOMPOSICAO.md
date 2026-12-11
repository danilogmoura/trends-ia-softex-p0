# Decomposição dos casos de uso

> Menor conjunto de UCs que torna verificável cada requisito do [PRD](../PRD.md), nos três
> níveis do curso. Régua e teto arquitetural: [AGENTS.md](../../AGENTS.md).

## Tabela (8 UCs)

| UseCase ID | Nome do Arquivo | Layer | Nivel | Title | Depends On |
| --- | --- | --- | --- | --- | --- |
| UC-001 | UC-001-contrato-e-validacao | Domain | Basico | Contrato da resposta e validação | [] |
| UC-002 | UC-002-fluxo-minimo-ponta-a-ponta | Application | Basico | Fluxo mínimo: stdin → LLM → JSON validado | [UC-001] |
| UC-003 | UC-003-falhas-previsiveis-e-reenvio | Application | Intermediario | Falhas previsíveis e reenvio limitado | [UC-002] |
| UC-004 | UC-004-entrega-a-terceiros | Entrega | Intermediario | Instruções e configuração para terceiros | [UC-003] |
| UC-005 | UC-005-parametros-por-ambiente | Config | Avancado | Parâmetros de geração por variável de ambiente | [UC-004] |
| UC-006 | UC-006-logs-sem-segredos | Application | Avancado | Logs de execução sem segredos | [UC-004] |
| UC-007 | UC-007-teste-offline-e-ambiente-limpo | Entrega | Avancado | Testes sem chamada real e validação em ambiente limpo | [UC-005, UC-006] |
| UC-008 | UC-008-casca-http-minima | Interface | Avancado | Casca HTTP mínima para o portal | [UC-007] |

## Estrutura sugerida do código (legível por iniciante)

```text
analisador_rotulos/
  config.py      # único leitor de os.environ/.env (guardião da credencial)
  contrato.py    # formato da resposta, validação, erro categorizado, serialização do JSON
  analise.py     # montar_mensagens, chamar_llm (único import de openai), analisar
  __main__.py    # CLI: lê stdin, chama analisar, escreve stdout/stderr
  servidor.py    # (UC-008) casca HTTP sobre a mesma função analisar
tests/           # um arquivo de teste por módulo
requirements.txt
```

Por que estes módulos e não menos nem mais: `config` e `contrato` guardam invariantes
(segredo e validação); `analise` isola a biblioteca `openai` e concentra o fluxo; `__main__` e
`servidor` são os dois consumidores. Um revisor iniciante lê o fluxo inteiro em
`__main__.py` → `analise.analisar` → `contrato.validar_resposta`.

## Guardião de cada invariante

| Invariante | Único guardião |
| --- | --- |
| Credencial só vem do ambiente e nunca aparece em texto | `config.carregar_config` |
| Nada é exibido sem validação; status, alerta e disclaimer obrigatórios | `contrato.validar_resposta` |
| Conteúdo do prompt (INDETERMINADO, proibição de "provavelmente seguro") | `analise.montar_mensagens` |
| Política de reenvio (a biblioteca não reenvia sozinha) | `analise.analisar` |
| `stdout` contém só o JSON validado | `__main__.main` |

## O que cada tag demonstra

- **`p0-basico`** (UC-001, UC-002): `echo "<ingredientes>" | python -m analisador_rotulos`
  devolve o JSON validado com painel, aditivos e aviso, usando a LLM do portal.
- **`p0-intermediario`** (UC-003, UC-004): entrada vazia, configuração errada, timeout,
  indisponibilidade e resposta inválida encerram com mensagem clara; um terceiro configura
  pelo README.
- **`p0-avancado`** (UC-005 a UC-008): parâmetros por env, logs sem segredos, `pytest` verde
  sem rede nem credencial, validação em ambiente limpo e a mesma análise via HTTP no portal.

## O que foi mantido junto, e por quê

- **Configuração, prompt, chamada, núcleo e CLI num só UC (UC-002):** o enunciado manda
  construir primeiro a menor chamada que funciona. Cada parte continua testável sozinha porque
  é uma função que recebe suas dependências por parâmetro.
- **Contrato antes do fluxo (UC-001):** a invariante "nada sem validação" vale desde o primeiro
  commit, então o validador nasce antes do fluxo que o usa.
- **Todas as falhas previsíveis num UC (UC-003):** é uma capacidade só do curso ("falhas
  previsíveis encerram de forma controlada"); cada categoria tem seu guardião acima.
- **Cortado por não passar na régua:** controle de verbosidade de log, parâmetro de
  raciocínio por env, bloqueio de socket nos testes, teste de versões do README e validação
  em dois sistemas operacionais.
