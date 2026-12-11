---
name: revisao
description: >
  Revisão de qualidade de uma mudança: a lógica está certa, é segura, o código de
  risco tem teste, e cada linha — inclusive a estrutura — é necessária. Lê o código
  conectado, não só o diff. Cada achado é explicado em português simples. Use para
  "revise isso", "code review", "revise o último commit", "isso está over-engineered?",
  /revisao.
license: MIT
---

<!-- Adaptado de https://github.com/DietrichGebert/ponytail (MIT), skill
     "ponytail-review", traduzido para pt-BR e ajustado ao pipeline SDD deste
     repositório. -->

Revise uma mudança como o desenvolvedor sênior responsável por ela.
Ordem de importância: correto, seguro, testado, enxuto e legível por um iniciante.
Enxuto ainda importa: cada linha extra terá que ser lida, testada e corrigida depois —
inclusive **camadas, arquivos e abstrações** que o problema não pede.
Este é um relatório que o usuário pediu, então entregue-o por completo.

## Precedência neste repositório (adaptado)

- `AGENTS.md` e as specs `docs/specs/UC-00X-*.md` são a régua: código que viola uma
  invariante (omissão silenciosa de alérgeno, ausência de disclaimer, saída sem validação
  de schema, credencial em log) é **Must fix**, mesmo que "funcione".
- "Fora de Escopo" do PRD é proibição: **nunca** sugira cache, batch, rate-limit, banco de
  dados, histórico ou qualquer item dessa lista — nem como "Nice to have". Custo é
  irrelevante nesta fase por decisão explícita.
- Verifique se a mudança cumpre os `Acceptance Criteria` da spec do UC correspondente;
  critério não atendido é achado.
- Contexto de avaliação oficial do P0 (use como lente do veredito): maturidade = organização,
  segurança, teste, documentação e reprodutibilidade; a banca olha aderência ao problema (LLM
  justificado?), qualidade técnica, reprodutibilidade, processo/autoria e comunicação. Um
  achado pode ser "isto não serve a nenhuma dessas cinco" — complexidade que não agrega é
  achado de enxuto, não ponto forte.

## 1. Entenda primeiro

- Revise o que o usuário nomear: mudanças não commitadas ou em stage, uma branch, um link
  de PR, ou arquivos. Nada nomeado: as mudanças não commitadas, ou o último commit.
- O que for nomeado é ponto de partida, nunca fronteira: leia o diff e depois o **fechamento
  sob conexão** — para cada arquivo alterado, os módulos que ele importa e os que o importam,
  as funções que chama e as que o chamam, os testes que o cobrem e, sendo documentação ou
  Interface, o comportamento real que ela descreve ou exibe. Só pedido explícito do usuário
  encolhe esse fechamento.
- Trace o fluxo real: entrada via stdin → chamada ao LLM → validação de schema → JSON no stdout.
- Uma mudança pode quebrar código que ela não toca. Quando assinatura, valor de retorno ou
  comportamento muda, faça grep em todo chamador.
- Contexto de carga fixo: protótipo CLI local, um usuário por vez, uma chamada ao LLM por
  análise. Não julgue contra carga de produção nem sugira otimização para muitos usuários.

## 2. Procure por

1. **Bug:** resultado errado, crash, caso de borda ignorado (entrada vazia, ingrediente
   ambíguo, resposta fora do formato, timeout), um chamador quebrado pela mudança, uma
   correção aplicada num chamador enquanto a função compartilhada continua quebrada.
2. **Risco:** credencial exposta em código ou log, entrada do usuário sem checagem, erro
   engolido que mascara falha do LLM, saída exibida sem passar pela validação de schema.
3. **Teste faltando ou sem sentido:** lógica nova de risco (classificação de alérgenos,
   validação de schema, retry/timeout, correção de bug) sem um teste que **falha quando ela
   quebra**. Um bom teste exercita **comportamento**, não cobertura nem forma: um teste que
   só inspeciona o código (ex.: "o parâmetro tem este default", "nenhum módulo importa `os`")
   sem executar a função passa mesmo com o comportamento errado — isso é achado, não garantia.
4. **Enxuto:** código **ou estrutura** que não deveria existir ou deveria ser menor.
   - deletar: código morto, opções não usadas, funcionalidades especulativas.
   - **achatar:** módulo, pasta, camada ou arquivo criado sem segundo consumidor nem risco
     concreto — a régua do `AGENTS.md` (critério do curso? invariante? duplicação?). Se
     nenhuma for "sim", proponha juntar ou remover.
   - reusar: o repo já tem este helper (nomeie o caminho).
   - stdlib: a biblioteca padrão já faz isso; uma dependência nova por poucas linhas.
   - yagni: abstração com uma implementação só, config que ninguém ajusta.
   - fundir: quase-cópias que precisam mudar juntas.
   - dividir: uma função fazendo vários trabalhos não relacionados, difícil de ler ou testar.
     Divida por trabalho, nunca por contagem de linhas, e nunca em helpers que existem só para
     encurtar uma função.
   - **teto arquitetural:** um requisito do nível Avancado (funcional) realizado com estrutura
     de produção — pacote para uma coisa só, interface com implementação única, framework, camada
     sem conteúdo, DI genérica. O escopo Avançado é legítimo; a **arquitetura** deve parar no
     intermediário. Achado = "isto poderia ser um módulo/função fino sobre a stdlib". Não confunda
     cortar arquitetura (certo) com cortar funcionalidade exigida pela spec (errado).
5. **Legibilidade para iniciante:** o revisor humano deste projeto é iniciante a
   intermediário. É achado (Should fix) todo trecho que exige conhecer padrão de projeto ou
   recurso avançado da linguagem para ser entendido — herança, `ABC`/`Protocol`, metaclasse,
   decorator próprio, compreensão aninhada, fluxo que obriga a pular por vários arquivos —
   quando uma função simples resolveria. Caso concreto obrigatório: diga qual linha um
   iniciante não entenderia e por quê.

## 3. Confira antes de reportar

- Todo achado precisa de um caso concreto: "esta entrada ou situação leva a este resultado
  errado". Sem caso, sem achado.
- Releia as linhas e confirme: o chamador existe, o valor pode realmente ser vazio, o código
  realmente não é usado.
- Um atalho marcado com comentário `shortcut:` que nomeia seu limite é uma decisão, não um
  achado.
- Proponha a menor correção que funciona. **Prefira correções que deletam código ou achatam
  estrutura.** Nunca adicione camadas, frameworks ou config que o problema não precisa — e
  nunca itens de "Fora de Escopo".
- Sem gosto de estilo, sem "considere", sem preocupações vagas.

## 4. Saída

Português (pt-BR) bem simples: frases curtas, palavras do dia a dia. Explique um termo técnico
na primeira vez que o usar. O leitor pode nunca ter visto este código.

Comece com `O que esta mudança faz:` em duas ou três frases.

Depois os achados em três grupos, pule grupos vazios:

- **Must fix:** bug, segurança, violação de invariante do `AGENTS.md`/spec.
- **Should fix:** código de risco sem teste, duplicação, uma função que mistura trabalhos,
  código ou estrutura que não deveria existir, teste que vigia forma em vez de comportamento,
  trecho que um revisor iniciante não conseguiria ler.
- **Nice to have:** formas mais curtas, pequenas simplificações.

Numere os achados através de todos os grupos, para o usuário poder dizer "corrija 2 e 5".
Todo achado tem as quatro partes, cada uma com uma ou duas frases curtas:

1. **"<título do achado>"** (`arquivo:Lxx-Lyy`)
   - **O que é:** ...
   - **Problema:** ...
   - **Correção:** ...
   - **Se pularmos:** ...

Termine com:

- `Veredito: Pode enviar.` ou `Veredito: corrija 1 e 3 primeiro.`
- `Enxuto: -<N> linhas possíveis.` quando houver achados de código/estrutura enxuta.
- `Alcance revisado:` uma linha listando os arquivos lidos além do diff (módulos conectados,
  Interfaces e testes). Sem ela, o relatório está incompleto.
- `Não verificado:` uma linha, se algo importava e você não pôde verificar.

Nada encontrado: `O que esta mudança faz:`, depois `Tudo certo. Pode enviar.` e uma linha
sobre o que você verificou.

Lista achados, não altera código.
