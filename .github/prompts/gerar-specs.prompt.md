---
description: "Decompor o PRD em casos de uso (specs SDD) em docs/specs/, classificados por nível, com aprovação prévia"
---

Atue como um Engenheiro de Software Sênior praticando Spec-Driven Development (SDD).

Leia [docs/PRD.md](../../docs/PRD.md) e o [AGENTS.md](../../AGENTS.md) e decomponha o escopo no
**menor conjunto de casos de uso** que torna verificável cada requisito do PRD (um arquivo
Markdown por caso de uso em `docs/specs/`). O lema governa a decomposição: *maturidade significa
resolver bem um problema pequeno*.

Contexto do ambiente (detalhes no `AGENTS.md`, seção "Arquitetura e ambiente"): o MVP é um
**CLI local** que consome a LLM do portal via API compatível com OpenAI. O container do portal
é fechado (só acesso web), por isso o **último UC do nivel Avancado** é uma casca HTTP mínima
sobre o mesmo core — via de verificação, não produto novo.

### Regras de decomposição

A régua de proporcionalidade e o teto arquitetural do `AGENTS.md` **precedem** as regras
abaixo. Em conflito, vence a régua.

1. **Um UC = uma unidade testável com razão própria para mudar.** Se dois UCs candidatos
   sempre mudam juntos, ou um não é testável sem o outro, são um só.
2. **Básico = o menor fluxo que funciona.** O enunciado orienta: *"construa primeiro a menor
   chamada possível ao LLM; depois organize e acrescente os tratamentos de erro"*. O Básico
   cabe em 1–2 UCs (ex.: contrato/validação + fluxo ponta a ponta). A invariante "saída
   validada antes de exibir" vale desde o primeiro commit, então o validador vem antes ou junto
   do fluxo.
3. **Testabilidade sem fragmentação.** O curso orienta testar cada parte separadamente
   (entrada, credencial, solicitação, chamada, resposta, saída). Isso se cumpre com **funções
   separadas que recebem suas dependências por parâmetro** dentro do mesmo UC — não com um UC
   ou arquivo por parte.
4. **Nada para depois.** Nenhum UC, critério ou "ponto de extensão" justificado por um
   consumidor que só existirá num nivel futuro.
5. **Contratos mínimos.** Para cada UC, apenas a entrada e a saída necessárias.
6. **Guardião de cada invariante.** Em `Business Rules`, diga qual função/módulo é o único
   guardião de cada invariante (credencial, validação, prompt, política de reenvio, stdout).
7. **Ordem de dependência.** `Depends On` só com UCs de número menor e de nivel igual ou
   inferior. Sem ciclos.
8. **Alinhamento com o PRD.** Nada além do PRD; nada do Fora de Escopo. Todo requisito,
   regra de segurança e nivel do PRD coberto por ao menos um UC.
9. **Nível (critério oficial no `AGENTS.md`, seção "Níveis").** Um UC pertence a exatamente
   um nivel — o primeiro marco em que sua ausência impede o resultado esperado. UC que não
   altera nada verificável em nenhuma tag não deve existir (exceto a casca HTTP, cuja
   evidência é a execução no container). Ao implementar, conclua o nivel inteiro e crie a tag
   (`p0-basico`, `p0-intermediario`, `p0-avancado`).
10. **Critérios de aceite comportamentais.** Cada critério diz "dada esta entrada (com
    dependência simulada), espero este resultado observável" e nunca copia os bullets de
    `UseCase Details`. Teste de forma (ler código/imports) só quando não há prova
    comportamental possível — e o critério diz por quê.
11. **Estrutura sugerida legível por iniciante.** O revisor é iniciante a intermediário. Se a
    spec sugerir arquivos, use o pacote plano do `AGENTS.md` (poucos módulos, nomes em pt-BR).
12. **Idioma:** pt-BR. Em inglês só os nomes dos metadados e os títulos de seção do template.

### Formato obrigatório de cada arquivo

Nome: `docs/specs/UC-00X-nome-kebab-case.md` (ex.: `UC-002-fluxo-minimo-ponta-a-ponta.md`).

Metadados em **tabela Markdown de 2 colunas** no topo (não YAML):

| Campo | Valor |
| ------- | ------- |
| UseCase ID | UC-00X |
| Title | [Título curto e objetivo da capacidade] |
| Layer | [Interface / Application / Domain / Integration / Config / Entrega] — rótulo descritivo; **não** implica pasta, módulo ou camada no código |
| Nivel | [Basico / Intermediario / Avancado] |
| Depends On | [Lista de IDs anteriores, ex: [] ou [UC-001]] |
| Status | PENDING |

Ciclo de vida do `Status`: nasce `PENDING`, vira `COMPLETED` quando implementado e com os
`Acceptance Criteria` verificados (transição na implementação, não na geração).

## Actors

[Quem aciona ou interage com este caso de uso]

## Preconditions

[O que precisa estar pronto antes deste caso de uso]

## Contracts & Minimal Data

- **Inputs (apenas o essencial):** [Dados mínimos recebidos; o que NÃO deve ser passado]
- **Outputs:** [Retorno ou efeito esperado]
- **Isolation Boundary:** [De quais detalhes externos este UC permanece desacoplado]

## UseCase Details

[Descrição objetiva do comportamento esperado, em bullets]

## Business Rules

[Invariantes que nunca podem ser violadas e qual função/módulo as protege]

## Acceptance Criteria

[Condições verificáveis, preferencialmente comportamentais, cobrindo sucesso, falhas e
invariantes]

## In Scope

[O que faz parte deste caso de uso]

## Out of Scope

[O que fica de fora ou pertence a outro UC/nivel]

---

### Instrução final (fase de aprovação)

Antes de criar qualquer arquivo, apresente apenas:

1. Uma tabela com os UCs propostos: `UseCase ID`, `Nome do Arquivo`, `Layer`, `Nivel`,
   `Title`, `Depends On`.
2. Uma revisão curta (3 a 5 bullets): por que essa é a **contagem mínima**; onde cada
   invariante crítica está protegida; o que o avaliador demonstra em cada tag; o que foi
   deliberadamente mantido junto para evitar over-engineering.

Aguarde aprovação. Depois dela:

- Se `docs/specs/` já tiver specs, não sobrescreva sem confirmação: mostre as diferenças.
- Gere os arquivos no formato do template, um por UC, em ordem de dependência, e um
  `docs/specs/00-DECOMPOSICAO.md` curto com a tabela e a revisão.
- Não implemente código nesta fase.
