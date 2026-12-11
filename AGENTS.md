# AGENTS.md

Este arquivo orienta agentes de IA neste repositório. O lema do P0 governa tudo:
**"maturidade significa resolver bem um problema pequeno"**. Toda estrutura (módulo, camada,
UC, teste, config, documento) precisa justificar-se antes de existir.

## Visão do Projeto

Protótipo educacional (Spec-Driven Development) que analisa o texto de ingredientes de
um alimento industrializado e devolve, via um único LLM:

1. Painel de alertas de restrição alimentar (alérgenos explícitos e derivados ocultos),
   com status `RESTRITO` / `LIVRE` / `INDETERMINADO`.
2. Decodificação funcional de aditivos (códigos INS → linguagem simples).

**Natureza:** protótipo de capacitação, não produto de mercado. Sucesso = validar o
pipeline LLM ponta a ponta. Idioma dos artefatos: pt-BR.

## O que é "resolver bem" no P0 (definição oficial)

Maturidade no P0 = **organização, segurança, teste, documentação e reprodutibilidade** — não
quantidade de IA nem sofisticação. A banca avalia por cinco dimensões: *aderência ao problema
(o LLM está justificado?), qualidade técnica, reprodutibilidade, processo e autoria,
comunicação*. Escopo obrigatório do P0: Python, execução local, **um único LLM**, entrada/saída
textual, Git/GitHub, tratamento básico de erros, testes, documentação. Aplicação web, GUI, banco,
RAG, múltiplos agentes, nuvem e fine-tuning estão fora do escopo obrigatório.

O curso **orienta** que cada parte (entrada, credencial, solicitação, chamada, resposta, saída)
seja **testável separadamente** — ver [enunciado-oficial-p0.md](docs/referencias/enunciado-oficial-p0.md).
Isso pede *testabilidade* (funções separadas que recebem suas dependências por parâmetro), não
um arquivo por parte. O curso também orienta: *"construa primeiro a menor chamada possível ao
LLM; depois organize o código e acrescente os tratamentos de erro"*.

## Régua de proporcionalidade (regra de ouro — precede as demais)

Antes de criar **módulo, pasta, camada, caso de uso, teste, variável de ambiente, documento ou
seção de spec**, responda **sim** a pelo menos uma:

1. Algum critério do curso exige isto de forma verificável?
2. Sem isto, uma invariante pode ser violada na prática (alérgeno omitido, saída não
   validada exibida, credencial em log, `os.environ` lido fora do guardião)?
3. Isto funde duplicação que hoje mudaria em dois lugares e divergiria?

Se as três forem "não", **não criar**. Consequências diretas:

- **Básico é o menor fluxo que funciona.** Terminal → LLM → resposta validada, em poucos
  arquivos. Um módulo próprio só nasce por **risco concreto** (segredo, validação) ou
  **segundo consumidor que já existe hoje** — em qualquer nível, nunca por estética.
- **Teste comportamento, não forma.** Prove exercitando a função (entrada simulada →
  resultado esperado). Teste que só lê o código (AST, imports) só quando não há prova
  comportamental possível — e a spec diz por quê.
- **Um UC por unidade testável com razão própria para mudar.** Não fatie o fluxo em
  micro-UCs que só fazem sentido juntos.
- **Nada "para depois".** Sem interface/factory/config/abstração com implementação única,
  sem "ponto de extensão" para um consumidor que ainda não existe.
- **Uma regra, um lugar.** Esta régua vive aqui; skills e prompts **referenciam** este arquivo
  em vez de copiá-lo.

Quando abrir um módulo: (a) **fronteira de risco** — mora ali uma invariante (`config`:
segredo; `contrato`: validação); (b) **dois consumidores reais hoje** (CLI + HTTP no Avançado);
(c) **isolar a biblioteca externa** (`openai` importado num só lugar). Nenhum gatilho → função
no módulo vizinho. Teste rápido: apague a abstração mentalmente; se nada quebra e nenhum
risco volta, ela não devia existir.

A régua encolhe a **estrutura**. Ela **nunca** corta: validação em fronteira de
confiança, tratamento de erros, segurança de credenciais, nem qualquer item do escopo
do curso.

## Nível funcional × teto arquitetural (não confundir)

- **Nível funcional (o quê):** o estágio do curso que exige a capacidade — Basico,
  Intermediario ou Avancado. Um requisito Avançado (parâmetros por env, logs sem segredos,
  teste offline, casca HTTP) **precisa existir**; a régua não o corta.
- **Teto arquitetural (como):** no máximo **intermediário**, em qualquer nível funcional.

**Por que o teto importa:** o código será revisado por uma pessoa **iniciante a, no máximo,
intermediária** em programação. Código que ela não consegue ler não pode ser avaliado — e
"comunicação" e "qualidade técnica" são dimensões da banca. Critério objetivo: **um revisor
iniciante segue o fluxo stdin → LLM → validação → stdout abrindo poucos arquivos, de cima para
baixo, sem conhecer padrões de projeto.**

Na prática:

- Um pacote **plano** (sem subpastas), cerca de 5 módulos com nomes em pt-BR que dizem o que
  fazem (`config`, `contrato`, `analise`, `__main__`, e `servidor` no Avançado).
- **Funções** antes de classes. `dataclass` simples para dados é ok; herança, `ABC`/`Protocol`,
  metaclasse, decorator próprio, gerador "esperto", framework e contêiner de injeção não.
- "Injeção de dependência" = **parâmetro de função com valor padrão** (ex.:
  `analisar(texto, config, chamar=chamar_llm)`). Nada além disso.
- Biblioteca padrão + as dependências já declaradas. Nenhuma lib nova por poucas linhas.
- Nomes completos em vez de abreviações; comentário curto explicando o **porquê** quando o
  código não mostra sozinho.
- Testes em `tests/`, um arquivo por módulo, cada teste com nome que descreve o
  comportamento (`test_entrada_vazia_nao_chama_llm`).

Sinais de que passou do teto: pasta para uma coisa só, interface com implementação única,
função que só repassa para outra, abstração genérica sem segundo uso. Nesse caso, achate.

## Fonte da Verdade (ordem de leitura)

- `docs/PRD.md` — requisitos de negócio (não inventar além dele).
- `docs/specs/00-DECOMPOSICAO.md` e `docs/specs/UC-00X-*.md` — casos de uso, com `Depends On`.
- `docs/referencias/enunciado-oficial-p0.md` — enunciado oficial do P0 (transcrição).
- Este arquivo — níveis, invariantes e regras do portal.
- Prompts em `.github/prompts/`, skills em `.github/skills/`.

Implemente um UC por vez, na ordem das dependências, e atualize o `Status` da spec ao
concluir.

## Níveis (marcos sucessivos do MESMO artefato)

- **Basico** — primeiro fluxo funcional: entrada no terminal → LLM → resposta validada;
  credenciais fora do código; dependências declaradas; repo público.
- **Intermediario** — organização e erros: entrada vazia bloqueada; falhas previsíveis
  (config, credencial, timeout, indisponibilidade, resposta inválida) tratadas com mensagem
  compreensível; reenvio limitado; `.env.example`, `.gitignore`, instruções, branch + PR.
- **Avancado** — entrega reproduzível: parâmetros ajustáveis por env; logs sem segredos;
  versão de Python e libs documentada; ao menos um teste local sem chamada real; validação em
  ambiente limpo; por último, a casca HTTP mínima (única via de exercitar o core no portal).

Tags fixas: `p0-basico`, `p0-intermediario`, `p0-avancado`. Competências C01–C04 em
profundidade crescente (exercita → aprofunda → consolida), nunca novas. Vocabulário:
"nivel", nunca "etapa".

## Invariantes e Regras de Negócio (nunca violar)

- Todo ingrediente recebe status explícito; termo ambíguo ⇒ `INDETERMINADO` com alerta de
  atenção. Proibido omitir alérgeno possível ou afirmar "provavelmente seguro".
- Disclaimer obrigatório em toda análise.
- Saída sempre validada contra o schema antes de ser exibida — desde o primeiro commit.
- Timeout configurável + reenvio com tentativas limitadas.
- Custo irrelevante nesta fase: sempre chama o LLM; sem cache, batch ou rate-limit.

## Fora de Escopo (proibido implementar)

Interface web (páginas/GUI)/mobile · OCR/câmera/código de barras · banco de
dados/histórico/contas · RAG/múltiplos agentes · cache/batch/limite de custo · métricas
comerciais/monetização.

## Arquitetura e ambiente

- **CLI (core)** — superfície primária. Entrada por `stdin`; `stdout` = JSON puro; `stderr`
  = logs/mensagens.
- **LLM do portal** — API compatível com OpenAI; `base_url` e modelo vêm de variáveis de
  ambiente; **nenhuma credencial é necessária**: o servidor não valida chave e a variável
  `LLM_API_KEY` é opcional (a lib `openai` exige um valor não vazio só para construir o
  cliente, então o guardião de config injeta o placeholder `not-needed` quando ausente —
  validado contra o servidor em 2026-12-10); a primeira chamada pode ser lenta (timeout
  generoso por padrão). O servidor tem raciocínio ("thinking") ligado por padrão; `chamar_llm`
  o desliga com `enable_thinking=False` fixo (medição 2026-12-11: ~2,4s → ~1,0s), que vira
  variável de ambiente só se surgir segundo uso comprovado.
- **Casca HTTP mínima (último UC do Avancado)** — mesma função core, mesmo JSON, zero lógica
  nova. **Origem do requisito:** o enunciado do P0 lista "aplicação web" como fora do escopo
  obrigatório; a casca existe porque o container do portal é fechado (só acesso web por host +
  porta pública aleatória, sem shell). Regras do portal: imagem construída localmente e enviada
  com `docker save` (≤ 1024 MB); portas e env vars definidas no formulário; texto enviado no
  corpo do POST (a linha de requisição é limitada a ~4 KB). Um endpoint só; warmup, `/health`,
  `/ready`, workers e streaming são Fora de Escopo.
- Credenciais sempre fora do código, via `.env` (12-factor); logs jamais imprimem chave.

## Commits e Pull Requests

- Formato `tipo(escopo): descricao` (pt-BR); tipos `feat|fix|docs|style|refactor|test|chore`.
- Branch `feature/<uc>-<descricao>` + PR referenciando o UC; squash-merge; apagar branch.
- Mudança de `Status` da spec vai no diff do PR (sem commit avulso na main).
