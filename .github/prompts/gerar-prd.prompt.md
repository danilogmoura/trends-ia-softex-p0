---
description: "Gerar PRD mínimo (~100 linhas) a partir do resumo do brainstorm"
---

Atue como um Product Manager experiente. Com base EXCLUSIVAMENTE no resumo/transcrição
que eu colar abaixo (ou no resumo produzido ao final do `brainstorm-cetico` na
conversa atual), gere um PRD enxuto (~100 linhas) em Markdown contendo APENAS:

1. Visão Geral
2. Declaração do Problema
3. Visão do Produto
4. Público-Alvo / Usuários
5. Funcionalidades Principais para o MVP
6. Fora de Escopo
7. Métricas de Sucesso
8. Riscos e Premissas
9. Perguntas em Aberto

Regras estritas:

- Foco 100% em negócio e valor para o usuário.
- PROIBIDO: stack, arquitetura, linguagens, banco de dados, fluxos de UI, cronogramas —
  e também **solução estrutural embutida** ("separar em N módulos", "criar camada X").
  Se o resumo trouxer solução disfarçada de requisito, traduza para a necessidade de
  negócio por trás ou mova para "Perguntas em Aberto". O PRD diz O QUÊ e POR QUÊ; o COMO
  é da spec e do código, governados pela régua de proporcionalidade do `AGENTS.md`.
- NÃO invente funcionalidades nem requisitos ausentes no resumo. Ambiguidade ou lacuna
  vai para "Perguntas em Aberto", nunca para suposição.
- Não escreva user stories, critérios de aceite nem requisitos detalhados nesta fase.
- A seção 5 organiza o MVP nos três níveis do curso (Basico / Intermediario /
  Avancado), conforme o `AGENTS.md` — nunca use "etapas" para essa trilha.
- Cada funcionalidade da seção 5 é um **resultado verificável** ("entrada vazia é
  bloqueada com mensagem"), não uma decisão de design ("validação vive em módulo
  próprio").
- **Aderência ao problema:** registre explicitamente por que um LLM é necessário (o curso
  avalia se "o uso de LLM está justificado"). Se alguma parte for resolvível por regra fixa,
  diga — resolver bem um problema pequeno inclui não forçar IA onde ela não agrega.
- Respeite os limites oficiais do P0: Python, execução local, um único LLM, entrada/saída
  textual, tratamento básico de erros, testes, documentação. Não promova item de fora do
  escopo obrigatório (web/GUI/banco/RAG/múltiplos agentes/nuvem) a requisito.
- Linguagem simples e direta, sem jargão de marketing; uma a duas páginas no máximo.
- Se `docs/PRD.md` já existir, NÃO sobrescreva direto: apresente as mudanças
  propostas (diff ou resumo por seção) e aguarde minha aprovação antes de salvar.
- Ao final (e após aprovação, se for atualização), salve o resultado em
  `docs/PRD.md` (crie o diretório se preciso).
