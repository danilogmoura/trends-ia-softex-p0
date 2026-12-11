# PRD — Analisador de Rótulos de Alimentos

> Cada funcionalidade é descrita pelo **resultado verificável**, nunca por uma solução
> estrutural (módulos, camadas, arquivos). O "como" é decisão da spec e do código, governada
> pela régua de proporcionalidade do AGENTS.md.

## 1. Visão Geral

Produto educacional que transforma o texto de ingredientes de um alimento em análise
acessível: alertas de restrição alimentar (alérgenos explícitos e derivados ocultos) e
tradução funcional de aditivos. Objetivo: validar, ponta a ponta, um fluxo de interpretação
assistido por IA. Não é produto de mercado.

## 2. Declaração do Problema

Rótulos usam jargão, códigos de aditivos e subprodutos que mascaram alérgenos. Leitura
puramente mecânica falha diante de nomes variantes, termos ambíguos e da necessidade de
explicar a função de cada componente em linguagem natural.

**Por que um LLM (aderência ao problema):** uma lista fixa de palavras resolve o caso fácil
("leite", "trigo"), mas falha nos três pontos que dão valor ao produto: reconhecer derivados
e nomes variantes que não estão na lista ("caseína", "soro de leite em pó", "aroma natural"),
perceber quando um termo é ambíguo e explicar em linguagem simples a função de cada aditivo.
Isso é interpretação e geração de linguagem. O que uma regra fixa resolve bem continua
sendo regra fixa: conferir o formato da resposta, exigir status em todo ingrediente e o aviso
obrigatório. **Se o modelo errar:** o risco é omitir um alérgeno; por isso termo ambíguo vira
`INDETERMINADO` com alerta, e a resposta é conferida antes de ser exibida.

## 3. Visão do Produto

Recebe o texto de ingredientes e devolve, de forma clara e responsável: um painel de
alertas (restrito/livre/indeterminado por item) e a decodificação de aditivos em termos
leigos. Sucesso = validar o fluxo e a qualidade/segurança das respostas, não adoção.
Avaliação sistemática de qualidade fica para fase futura; nesta fase, verificação por
testes convencionais.

## 4. Público-Alvo / Usuários

- **Avaliadores/participantes** (primário): usam e verificam o fluxo por testes.
- **Consumidor com restrição alimentar** (persona): orienta tom, clareza e regras de
  segurança da resposta.
- Superfícies: uso local via terminal; HTTP apenas como verificação no container (Avancado),
  não produto remoto. GUI descartada.

## 5. Funcionalidades Principais para o MVP

Entregável mínimo: fluxo completo local, nos três níveis. Cada item é um **resultado
verificável**; a estrutura que o atende é decidida na spec pela régua de proporcionalidade.

**Nível Básico (MVP inegociável)**
- Receber o texto de ingredientes colado pelo usuário.
- Produzir uma análise única e completa (painel de alertas + tradução de aditivos).
- Entregar resposta estruturada e **validada antes de ser exibida**.
- Gerir credenciais de acesso fora do código.
- Repositório público com dependências declaradas.

**Regras de segurança transversais (desde o MVP)**
- Aviso obrigatório: a análise não substitui orientação médica nem verificação oficial.
- Classificar todo ingrediente entre restrito/livre/**indeterminado**; termo ambíguo gera
  alerta, nunca omissão silenciosa nem garantia falsa.

**Nível Intermediário**
- Tratar falhas esperadas com mensagem compreensível: entrada vazia, credencial
  ausente/inválida, config inválida, tempo limite excedido, indisponibilidade, resposta
  fora do formato.
- Reenvio com tentativas limitadas e tempo limite configurável.
- Outra pessoa consegue configurar e executar seguindo as instruções, com um modelo de
  configuração sem credencial real e nenhum segredo versionado.

**Nível Avançado**
- Ajustar externamente (por env) os parâmetros da análise, sem tocar no núcleo.
- Registrar operações sem expor dados sensíveis.
- Executar ao menos um teste local sem depender do serviço externo.
- Validar a execução em ambiente limpo (nova venv / outra máquina / terceiro pelo README).

**Verificação no ambiente Docker (último item do Nível Avançado)**
- Expor a mesma capacidade por uma casca HTTP mínima que reutiliza o core do CLI e devolve
  o mesmo JSON — via de verificação no container fechado, não produto novo. Implementada
  por último, antes da tag `p0-avancado`.

## 6. Fora de Escopo

Interface web (páginas/GUI)/mobile (a casca HTTP de verificação é API JSON sem páginas) ·
câmera/OCR/código de barras · banco de dados/histórico/contas · RAG/múltiplos agentes ·
cache/lote/limite de custo · métricas comerciais/monetização.

## 7. Métricas de Sucesso

- Fluxo completo funciona ponta a ponta no primeiro entregável local.
- Comportamento crítico coberto por testes convencionais, incluindo termos ambíguos.
- Nenhuma resposta omite silenciosamente um alérgeno possível.
- Três níveis como trilha clara, cada recurso no estágio correto.
- (Futuro, fora dos níveis) conjunto de rótulos de referência para avaliação mensurável.

## 8. Riscos e Premissas

**Riscos**
- Falsa sensação de segurança em itens críticos → mitigado por `INDETERMINADO`, alerta e
  aviso obrigatório.
- Respostas fora do formato quebram a experiência → mitigado por validação e erro explícito.
- Vazamento de credencial → mitigado por gestão de chaves e proibição de registrá-las.
- Escopo crescer além do objetivo → mitigado pela régua de proporcionalidade (AGENTS.md) e
  pelos três níveis fixos.

**Premissas**
- Custo irrelevante nesta fase; toda análise aciona o serviço de IA.
- Valor está no aprendizado e na validação do fluxo.
- Verificação por testes convencionais nesta fase.
- Texto de ingredientes fornecido em forma legível; a ferramenta não interpreta imagens.

## 9. Perguntas em Aberto

- Qual lista de alérgenos serve de referência para o painel (ex.: a lista de rotulagem
  obrigatória da ANVISA) — ou o painel cobre qualquer restrição que o modelo reconheça?
- Qual o tamanho máximo de texto esperado numa análise?
- Como tratar texto de ingredientes em outro idioma (analisar, recusar ou marcar tudo como
  `INDETERMINADO`)?
- O avaliador precisa de um conjunto pequeno de rótulos de exemplo versionado para
  demonstração, mesmo sem avaliação sistemática nesta fase?
