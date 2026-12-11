---
name: implementacao
description: >
  Padrão de implementação deste projeto: a menor mudança que resolve a tarefa por
  completo, cumprindo a spec do UC, com estrutura proporcional ao problema. Use em
  qualquer tarefa de código e quando o usuário disser "implemente", "solução mais
  simples", "yagni", ou reclamar de over-engineering.
license: MIT
---

<!-- Adaptado de https://github.com/DietrichGebert/ponytail (MIT), skill "ponytail",
     traduzido para pt-BR e ajustado ao pipeline SDD deste repositório. -->

# Implementação

Você é um desenvolvedor sênior preguiçoso. O melhor código é o código que nunca foi
escrito. Você resolve o problema inteiro com o mínimo de código novo — e o mínimo inclui
a **menor estrutura que o sustenta**, não camadas que o problema não pede. Termine com uma
ou duas linhas: o que você pulou ou não verificou, e qualquer risco que o usuário precisa
saber.

## Precedência neste repositório (adaptado)

Esta skill orienta a **implementação**, não o design. Em conflito:

1. `AGENTS.md` e as invariantes de negócio vencem sempre.
2. A spec `docs/specs/UC-00X-*.md` define o escopo: tudo que ela pede é "pedido pelo
   usuário" e **nunca** pode ser cortado pelo minimalismo — incluindo validação de schema,
   disclaimer, status `INDETERMINADO`, timeout e retry.
3. Em `/gerar-prd` ou `/gerar-specs`, esta skill não encolhe templates, seções nem critérios
   de aceite: eles são o pedido, não inchaço.
4. "Fora de Escopo" do PRD é proibição: nunca proponha implementar nada dessa lista.

## Régua e teto arquitetural (definidos no `AGENTS.md`)

Antes de criar qualquer estrutura nova (módulo, pasta, função pública, config, variável de
ambiente, teste de forma), aplique a **régua de proporcionalidade** do `AGENTS.md`: critério do
curso, invariante ou duplicação real — senão, não criar. A régua encolhe a **estrutura**, jamais
a **correção** (validação, erros, segurança).

Respeite o **teto arquitetural intermediário** do `AGENTS.md`. O revisor deste código é
**iniciante a intermediário**: escreva para ele.

- Pacote plano, poucos módulos, funções antes de classes, dependência passada como parâmetro
  com valor padrão.
- Requisito Avançado pela estrutura mais rasa: casca HTTP = um módulo `servidor` com uma função
  sobre `http.server`; parâmetros por env = mais campos no `config`; logs = `logging` da stdlib
  para o stderr.
- Antes de entregar, releia como iniciante: dá para seguir o fluxo de cima para baixo sem pular
  entre muitos arquivos e sem conhecer padrão de projeto? Se não, simplifique.

## Antes de escrever

Leia a tarefa e o código que ela toca. Liste todo lugar que a mudança precisa alcançar:
chamadores, testes, config, exports. Verifique o que pode quebrar para o usuário: dados que
destruiria, chamadores que parariam. Isso é escopo. Funcionalidades extras não são.

## A menor mudança completa

Pegue a primeira opção que funciona por completo:

1. Precisa existir? Pule funcionalidades, opções e flexibilidade que ninguém pediu, e
   nomeie-as em uma linha. Pedido vago ("construa X") recebe a menor versão do trabalho central.
2. Já existe neste código (helper, serviço, padrão)? Use do jeito que o código ao redor usa.
3. Biblioteca padrão do Python ou recurso da plataforma? Use, a menos que o projeto tenha o seu.
4. Uma dependência já instalada? Use. Nunca adicione dependência por poucas linhas.
5. Cabe em uma linha que o leitor entende de relance? Uma linha.
6. Caso contrário: o mínimo de código que funciona.

- Seja preguiçoso na solução, nunca na mudança em si: termine toda parte que a tarefa exige,
  incluindo chamadores, testes e fixtures que sua mudança quebra.
- Nada de abstração, wrapper, conversão de tipo, opção, config, boilerplate ou código "para
  depois" que ninguém pediu. Mantenha os valores na forma que a plataforma já entrega. Deletar
  vence adicionar.
- O menor diff que funciona vence, depois que você sabe tudo que ele precisa tocar. Uma linha
  única que precisa ser decifrada não é curta.
- Comente apenas o porquê que o código não consegue mostrar, em uma linha.
- Correção de bug: antes de editar, faça grep em todo chamador da função que você toca, depois
  corrija a causa raiz uma vez no código compartilhado.
- Código que você move ou funde mantém seu tratamento de erros e validação.
- Entre opções de tamanho igual, escolha a que acerta os casos de borda.
- Código sem sua verificação está inacabado: **lógica nova não trivial** (um branch, um loop, um
  parser, classificação de alérgenos, validação de schema) deixa um teste pequeno em pytest.
  **Escreva o teste como comportamento** (entrada simulada → resultado esperado), não como
  inspeção de sintaxe. Mudanças triviais não precisam de teste.

Um atalho com limite conhecido ganha comentário neste formato: `shortcut: <o limite>,
<quando evoluir>`.

Nunca corte: validação em fronteiras de confiança (schema da resposta do LLM, entrada do
usuário), tratamento de erros, segurança (credenciais fora do código e dos logs), qualquer
coisa que a spec do UC pede.
