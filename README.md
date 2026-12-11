# Analisador de Rótulos de Alimentos (P0)

Protótipo educacional que recebe o texto de ingredientes de um alimento industrializado e
devolve, usando um único LLM:

- um **painel de alertas** de restrição alimentar — cada ingrediente marcado como
  `RESTRITO`, `LIVRE` ou `INDETERMINADO`;
- a **tradução dos aditivos** (códigos INS) para linguagem simples;
- um aviso de que a análise não substitui orientação médica.

> *"Maturidade significa resolver bem um problema pequeno."* — lema do P0.

## Situação

UC-002 implementado: o fluxo mínimo funciona — `echo "<ingredientes>" | python -m
analisador_rotulos` lê o stdin, chama o LLM do portal uma vez e imprime no stdout só o JSON
validado pelo contrato (UC-001). Configuração por variáveis de ambiente: só `LLM_BASE_URL` e
`LLM_MODEL` são necessárias — o servidor interno não usa credencial (`LLM_API_KEY` é opcional;
ausente, a config envia o placeholder `not-needed`, exigido apenas pela biblioteca `openai`).
Fluxo testado offline com `pytest` e ponta a ponta contra o portal. As instruções de
instalação, configuração e execução entram neste README no UC-004 (Entrega a terceiros).

Para rodar os testes localmente:

```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/
```

## Como o projeto é organizado

| Caminho | Para que serve |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Regras do projeto: lema, régua de proporcionalidade, níveis, invariantes. |
| [docs/PRD.md](docs/PRD.md) | O que o produto faz e por quê (requisitos de negócio). |
| [docs/specs/](docs/specs/00-DECOMPOSICAO.md) | Os 8 casos de uso, em ordem de implementação. |
| [docs/referencias/](docs/referencias/enunciado-oficial-p0.md) | Enunciado oficial do P0 (transcrição). |
| `.github/prompts/` | Prompts do processo: brainstorm → PRD → specs → implementação. |
| `.github/skills/` | Como implementar (`implementacao`) e revisar (`revisao`). |

## Processo

1. `brainstorm-cetico` — sabatina da ideia.
2. `gerar-prd` — gera `docs/PRD.md`.
3. `gerar-specs` — quebra o PRD em casos de uso em `docs/specs/`.
4. `implementar-uc` — implementa um caso de uso por vez, com revisão antes do merge.

Os níveis do curso (`p0-basico`, `p0-intermediario`, `p0-avancado`) são marcos do mesmo
código, marcados por tag ao final de cada nível.
