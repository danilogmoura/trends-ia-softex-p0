---
description: "Implementar um UC seguindo o rito do AGENTS.md, com a menor mudança completa e proporcional"
argument-hint: "UC-00X"
---

Implemente o UC indicado (ex.: UC-001; se nenhum UC for informado ao rodar, pergunte qual antes de começar) conforme a spec correspondente em `docs/specs/` (arquivo `UC-00X-*.md`), um único UC por vez.

Rito obrigatório (`AGENTS.md`):

1. Leia a spec inteira, o `AGENTS.md` e a skill `.github/skills/implementacao` — a spec define o escopo; nada dela pode ser cortado pelo minimalismo, e nada além dela pode ser adicionado ("Fora de Escopo" do PRD é proibição).
2. Confirme que todos os UCs listados em "Depends On" estão com `Status: COMPLETED`. Se algum não estiver, pare e avise — não implemente dependências adiantadas.
3. Crie branch `feature/<uc>-<descricao>` a partir da main.
4. Implemente a menor mudança completa que satisfaça TODOS os Acceptance Criteria da spec, aplicando a régua de proporcionalidade do `AGENTS.md` a qualquer estrutura nova (módulo, pasta, config, abstração): critério do curso, invariante ou duplicação real — senão, não criar. Lógica nova não trivial ganha teste pytest junto (offline, sem chamada real ao LLM; mocks fiéis ao contrato do portal), escrito como **comportamento** (entrada simulada → resultado esperado), não como inspeção de forma. Respeite o teto arquitetural do `AGENTS.md`: o código será revisado por uma pessoa iniciante a intermediária, então funções simples, nomes claros em pt-BR e nenhum padrão de projeto que ela precise conhecer para entender o fluxo.
5. Atualize apenas o que a spec manda atualizar (`.env.example`, README, dependências) — consistência documentada é requisito, não bônus.
6. Rode a suíte completa e verifique cada critério de aceite um a um, citando a evidência (teste que prova, comando que rodou).
7. Antes do commit, aplique a skill `.github/skills/revisao` na mudança **e no seu fechamento sob conexão** (módulos relacionados, Interfaces e testes que os cobrem — o alcance é o que a skill define; o relatório deve trazer a linha `Alcance revisado:`), corrigindo achados Must fix / Should fix.
8. Gate de aprovação (obrigatório): apresente o relatório da revisão por extenso (o que a mudança faz, achados corrigidos, veredito) e PARE. Nenhum commit, PR ou merge sem aprovação explícita do usuário. Se ele pedir correções (ex.: "corrija 2 e 5"), corrija e apresente relatório novo.
9. Commit no padrão `tipo(escopo): descricao` (pt-BR), abra PR referenciando o UC, faça squash-merge e delete a branch.
10. Inclua a mudança do `Status` da spec para `COMPLETED` no próprio diff do PR (o squash commit na main já a carrega — não faça commit avulso na main). Ao fechar o último UC de um nivel, crie a tag do marco (`p0-basico` / `p0-intermediario` / `p0-avancado`) sobre o estado verificado.

Nunca: expor credencial em código/log/stdout; validar fora do guardião definido pela spec; contornar o núcleo a partir de uma Interface; adicionar cache/batch/retry extra ou qualquer item do Fora de Escopo do PRD; criar estrutura (módulo, camada, teste de forma, config) que não passe na régua de proporcionalidade.

Lembre das cinco dimensões com que a banca avalia o P0 — cada UC deve contribuir para elas: **aderência ao problema** (o LLM está justificado?), **qualidade técnica**, **reprodutibilidade**, **processo e autoria** (histórico, decisões, testes, uso de IA explicados) e **comunicação** (README/relatório/vídeo entendíveis sem o autor). Maturidade aqui é organização, segurança, teste, documentação e reprodutibilidade — não sofisticação.
