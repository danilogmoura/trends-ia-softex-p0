# Enunciado oficial do P0 — transcrição do essencial (autossuficiente)

Este arquivo traz **para dentro deste repositório** o trecho do enunciado oficial do P0
necessário para calibrar a proporcionalidade. Não dependa do repo irmão nem do Moodle em
tempo de leitura: o conteúdo relevante está transcrito aqui. Fonte original: Moodle
(ead.hardware.org.br), atividade "P0 — Primeiro fluxo com LLM". Transcrito em 2026-12-10.

## O lema e a definição de maturidade

> "No P0, maturidade significa resolver bem um problema pequeno."

> "Não acrescente funcionalidades apenas para tornar o projeto aparentemente mais complexo.
> Neste projeto, maturidade significa organização, segurança, teste, documentação e
> reprodutibilidade."

> Critério geral de sucesso: "O P0 será considerado bem-sucedido quando você demonstrar que
> consegue transformar um problema pequeno em uma solução funcional, segura, testada,
> documentada e reproduzível. O objetivo não é entregar a aplicação mais complexa."

## Como será avaliado (cinco dimensões)

1. **Aderência ao problema** — a solução atende ao problema? O uso de LLM está justificado?
2. **Qualidade técnica** — funciona, organizado, trata os erros previsíveis?
3. **Reprodutibilidade** — outra pessoa configura e executa só pela documentação?
4. **Processo e autoria** — histórico mostra evolução? decisões/testes/uso de IA explicados?
5. **Comunicação** — README + relatório + vídeo permitem entender sem o autor?

## Limites oficiais do escopo do P0

**Dentro:** Python · execução local · um único LLM · entrada/saída textual · Git/GitHub ·
tratamento básico de erros · testes · documentação.

**Fora do obrigatório:** aplicação web · interface gráfica · aplicativo móvel · autenticação
de usuários · banco de dados · RAG · agentes autônomos · múltiplos agentes · comparação entre
múltiplos modelos · implantação em nuvem · treinamento/ajuste de modelos.

## Orientações para uma boa execução (não são rubrica binária)

> "Teste cada parte separadamente: captura da entrada; carregamento da credencial; preparação
> da solicitação; chamada ao modelo; interpretação da resposta; apresentação da saída."

Peso correto: isso é **orientação de qualidade técnica**, não critério obrigatório da rubrica.
Pede **testabilidade** de cada parte — cumprível tanto por um módulo por parte quanto por
funções injetáveis e isoladas dentro de poucos arquivos. Separar em módulos é forma válida,
não obrigação literal, e não é passe livre para camadas além disso.

Outras orientações literais:
- "Comece escrevendo o problema antes de escrever o código."
- "Verifique se o problema realmente envolve interpretação ou geração de linguagem. Caso uma
  regra fixa resolva toda a tarefa de forma mais simples, escolha outro problema ou explique
  por que o uso de um LLM ainda é justificável."
- "Construa primeiro a menor chamada possível à interface programática do LLM. Depois que ela
  funcionar, organize o código e acrescente os tratamentos de erro."
- "Faça commits durante o desenvolvimento. Evite publicar todo o projeto em um único commit."
- "Uma limitação real, quando bem explicada, é uma evidência de aprendizagem."

## Cuidados importantes (literais)

- **Não publique credenciais.** Adicionar ao `.gitignore` depois que a chave já foi publicada
  não remove o segredo do histórico — revogue imediatamente.
- **Não incorpore código sem compreensão.** Revisar, testar e entender tudo que incorporar.
- **Não esconda falhas conhecidas.**
- **Não produza documentação vaga.** O README não pode dizer "instale as bibliotecas
  necessárias"; outra pessoa precisa seguir os passos sem pedir ajuda.
- **Não exponha dados nos registros.** Logs só com o necessário para investigar comportamento.

## Princípios de proporcionalidade (material de apoio do curso)

- "Menos complexidade significa menos custo, menor latência e 100% auditabilidade."
- "Recomendar código tradicional / não implementar demonstra imensa maturidade de engenharia."
- Prompt segue quatro pilares: contexto · tarefa · restrições · formato da resposta.
- Testar por cenários: rotineiro, limite (ambiguidade/lacuna) e alucinação potencial.
- Avaliação objetiva, não adjetiva ("indica os documentos A e B, não inventa prazo").
