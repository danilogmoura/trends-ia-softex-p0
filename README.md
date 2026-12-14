# Analisador de Rótulos de Alimentos (P0)

Protótipo educacional que recebe o texto de ingredientes de um alimento industrializado e
devolve, usando um único LLM:

- um **painel de alertas** de restrição alimentar — cada ingrediente marcado como
  `RESTRITO`, `LIVRE` ou `INDETERMINADO`;
- a **tradução dos aditivos** (códigos INS) para linguagem simples;
- um aviso de que a análise não substitui orientação médica.

> *"Maturidade significa resolver bem um problema pequeno."* — lema do P0.

## Por que usar um LLM

A banca avalia primeiro se **o LLM está justificado** — se uma regra fixa resolveria, a IA é
enfeite. Neste problema ela não resolve, por quatro motivos concretos:

- **Sinonímia e polimorfismo:** o mesmo alérgeno aparece como *soro de leite em pó*,
  *proteína láctea*, *caseinato de cálcio* ou *derivado de caseína*; o mesmo aditivo, como
  nome químico (*ácido fosfórico*), classe genérica (*acidulante*), código normativo
  (*INS 338*) ou nome comercial. Enumerar todas as variantes num dicionário é inviável —
  a lista nunca fecha.
- **Alérgeno oculto em subproduto:** uma busca por "leite" não captura *soro de leite*;
  uma busca por "glúten" não captura *malte de cevada*. O risco mora justamente onde a
  palavra proibida **não** aparece — e é aí que omitir silenciosamente viola a regra de
  negócio mais importante do projeto.
- **Origem ambígua exige status, não suposição:** *lecitina* sozinha não declara se vem de
  soja (alergênica) ou girassol (não). Um sistema de regras teria de chutar; o LLM recebe a
  instrução de devolver `INDETERMINADO` com alerta de atenção — nunca "provavelmente seguro".
- **Ruído de rótulo:** texto copiado de embalagem vem com quebras, abreviações e pontuação
  irregular, o que derruba um parser sintático. Linguagem natural tolera essa variação.

O caso extremo — origem realmente indeterminável a partir do rótulo — é tratado como estado
explícito (`INDETERMINADO`) e não como falha: a incerteza vira informação para o usuário.

**Limite de escopo:** a ferramenta é um decodificador **informacional**. Ela não emite
conselho médico, prescrição alimentar nem avaliação de segurança individual; a decisão final
de consumir permanece humana. Todo resultado carrega o disclaimer obrigatório.

## Visão geral

O projeto está **completo nos três níveis do curso** (Básico → Intermediário → Avançado),
cada um marcado por uma tag Git sobre o estado verificado:

| Marco | O que entrega |
| --- | --- |
| `p0-basico` | fluxo ponta a ponta: `stdin → LLM → JSON validado` no terminal. |
| `p0-intermediario` | falhas previsíveis tratadas com mensagem clara + entrega a terceiros (README, `.env.example`). |
| `p0-avancado` | parâmetros por ambiente, logs sem segredos, suíte offline, validação em ambiente limpo e a casca HTTP no portal. |

No estado atual: o CLI completo (`stdin → LLM → JSON validado`) atende também por HTTP numa
casca mínima — `POST /analisar` devolve **o mesmo JSON** que o `stdout` do CLI, serializado
pela mesma função. A imagem Docker é construída localmente (~309 MB, sem `.env`) e enviada ao
portal com `docker save`. São **124 testes** que rodam offline, sem `.env`, sem credencial e
sem rede.

Para rodar os testes localmente (**não precisa de `.env` nem de rede** — ver
[Testes sem chamada real](#testes-sem-chamada-real)):
```bash
python -m venv .venv && .venv/bin/pip install -r requirements.txt
.venv/bin/python -m pytest tests/
```

## Ambiente e versões

- **Python:** 3.12 ou mais novo (validado em ambiente limpo com Python 3.14).
- **Bibliotecas:** exatamente as versões fixadas em [requirements.txt](requirements.txt) —
  `openai==3.66.0`, `python-dotenv==1.2.4`, `pytest==9.2.0`. As demais dependências são
  transitivas da `openai` e vêm junto no `pip install`.

## Como rodar (passo a passo)

Pré-requisito: Python 3.12 instalado no computador.

Rode todos os comandos **a partir da raiz do repositório** (a pasta que contém
`analisador_rotulos/`), depois de clonar. Fora dela, o pacote não é encontrado. No Windows, troque
`.venv/bin/python` por `.venv\Scripts\python.exe`.

1. Criar o ambiente virtual:

   ```bash
   python -m venv .venv
   ```

2. Instalar as dependências declaradas:

   ```bash
   .venv/bin/pip install -r requirements.txt
   ```

3. Copiar o modelo de configuração e preencher com os valores do seu ambiente:

   ```bash
   cp .env.example .env
   ```

   Edite o `.env` e informe ao menos `LLM_BASE_URL` e `LLM_MODEL`. O `LLM_API_KEY` é opcional:
   o servidor do portal não valida credencial — ausente, a config envia o placeholder
   `not-needed`, exigido apenas pela biblioteca `openai` para construir o cliente. Nunca
   versione o `.env` (ele já está no `.gitignore`).

4. Enviar o texto dos ingredientes pelo stdin e executar:

   ```bash
   echo "leite em pó, sal, ácido ascórbico (INS 300)" | .venv/bin/python -m analisador_rotulos
   ```

   O `stdout` traz **somente** o JSON validado pelo contrato; mensagens e erros vão para o
   `stderr`. Use o comando acima exatamente como está, trocando só o texto entre aspas.

   Em `stderr` também aparecem os **logs de execução** (nível INFO): o tamanho da entrada, cada
   tentativa, a categoria de cada falha e a duração do sucesso. Eles nunca contêm a chave, o texto
   dos ingredientes nem a resposta bruta do modelo — por isso podem ser compartilhados com segurança.

## Exemplo real de entrada e saída

Entrada usada na execução (texto de rótulo):

```
leite em pó, sal, ácido ascórbico (INS 300)
```

Saída real capturada do `stdout` (JSON validado, formatado aqui só para leitura):

```json
{
  "ingredientes": [
    {
      "nome": "leite em pó",
      "status": "RESTRITO",
      "alerta": "Contém leite em pó, ingrediente derivado de leite; deve ser evitado por pessoas com alergia à proteína do leite, intolerância à lactose ou restrição alimentar relacionada a lácteos."
    },
    { "nome": "sal", "status": "LIVRE", "alerta": "" },
    { "nome": "ácido ascórbico (INS 300)", "status": "LIVRE", "alerta": "" }
  ],
  "aditivos": [
    {
      "codigo": "INS 300",
      "nome": "Ácido ascórbico",
      "funcao": "Antioxidante e conservante"
    }
  ],
  "disclaimer": "Esta é uma análise automática de ingredientes e aditivos informados; não substitui orientação médica ou nutricional nem a leitura do rótulo oficial do produto."
}
```

### Exemplo de falha (entrada vazia)

A mesma interface, com entrada sem texto — capturado em execução real:

```bash
$ echo "   " | .venv/bin/python -m analisador_rotulos
Nenhum ingrediente foi enviado. Digite o texto do rótulo.   # → stderr
$ echo $?
1
```

O `stdout` fica **vazio** (nada não validado sai pelo canal de dados), o processo termina com
código `1` e nenhuma exceção aparece na tela. As demais falhas previsíveis seguem o mesmo
padrão — cada mensagem está na tabela [Falhas tratadas e suas mensagens](#falhas-tratadas-e-suas-mensagens).

## Variáveis de ambiente

Todas são lidas por `carregar_config` (único ponto do projeto que lê o ambiente). Os nomes vêm
de `analisador_rotulos/config.py` (`VARIAVEIS_CONFIG`); um teste garante que o `.env.example`
lista exatamente essas variáveis.

| Variável | Obrigatória? | Para que serve | Padrão se omitida |
| --- | --- | --- | --- |
| `LLM_BASE_URL` | Sim | Endereço da API compatível com OpenAI do portal (precisa começar com `http://` ou `https://`). O cliente não verifica o certificado TLS: a LLM interna usa certificado autogerado (guia da plataforma). | — |
| `LLM_MODEL` | Sim | Nome do modelo a usar no portal. | — |
| `LLM_API_KEY` | Não | Chave de acesso. O servidor do portal não a valida; ausente, vai o placeholder `not-needed`. | `not-needed` |
| `LLM_TIMEOUT_SEGUNDOS` | Não | Segundos de espera máxima por chamada ao LLM (inteiro > 0). | `120` |
| `LLM_MAX_TENTATIVAS` | Não | Máximo de tentativas para falhas reenviáveis (inteiro > 0). | `3` |
| `LLM_TEMPERATURE` | Não | Temperatura da geração, número entre 0 e 2. | `1.0` |
| `LLM_MAX_TOKENS` | Não | Limite de tokens da resposta (inteiro > 0). | portal usa o próprio limite |
| `PORTA` | Não | Porta **interna** em que o servidor HTTP escuta (só `python -m analisador_rotulos.servidor`). A porta pública nunca é fixada: o portal sorteia uma a cada redeploy. | `8080` |

## Falhas tratadas e suas mensagens

Toda falha previsível sai como mensagem legível em pt-BR no `stderr`, com código de saída `1` e
sem traceback. A coluna "reenvio" indica se o programa tenta de novo automaticamente (até
`LLM_MAX_TENTATIVAS`, sem espera entre tentativas).

| Categoria | Quando acontece | Mensagem exibida | Reenvio? |
| --- | --- | --- | --- |
| `entrada-vazia` | Nenhum texto enviado no stdin (só espaços/quebras). | `Nenhum ingrediente foi enviado. Digite o texto do rótulo.` | Não |
| `config-invalida` | Variável obrigatória ausente, `LLM_BASE_URL` sem `http(s)://`, timeout/tentativas que não são inteiro > 0, ou temperatura fora de 0–2 / max_tokens que não é inteiro > 0. | Cita a variável, ex.: `variável de ambiente obrigatória ausente: LLM_MODEL`. | Não |
| `credencial-invalida` | Portal responde 401/403. | `O portal recusou a credencial. Confira LLM_API_KEY no seu ambiente.` | Não |
| `timeout` | Portal demora além de `LLM_TIMEOUT_SEGUNDOS` em todas as tentativas. | `O portal demorou demais para responder. Tente novamente. (tentativas esgotadas: N)` | Sim |
| `indisponivel` | Falha de conexão, 429 ou 5xx em todas as tentativas. | `Não foi possível falar com o portal. Tente novamente em instantes. (tentativas esgotadas: N)` | Sim |
| `resposta-invalida` | Resposta do LLM fora do contrato em todas as tentativas. | Motivo da validação, ex.: `JSON malformado ... (tentativas esgotadas: N)` | Sim |

## Testes sem chamada real

Toda a suíte roda **offline**: nenhum teste chama o LLM do portal. As dependências são sempre
simuladas — `chamar` falso, cliente OpenAI falso, stdin falso e variáveis de ambiente controladas
pelo pytest (`monkeypatch`).

O isolamento é garantido por `tests/conftest.py`, uma fixture automática (executa antes de cada
teste) que:

1. remove do processo todas as variáveis `LLM_*` do ambiente de quem roda;
2. aponta a busca de `.env` para um diretório vazio, impedindo a leitura do `.env` local.

Prova disso: com um `.env` de valores falsos na raiz do repositório, `pytest` passa inteiro, e o
teste `test_variavel_obrigatoria_ausente_erro_cita_o_nome` confirma que `carregar_config()` sem
variáveis definidas falha citando a variável ausente — ou seja, os valores do `.env` da raiz não
foram lidos. O teste `test_isolamento_config_real_falha_antes_de_qualquer_chamada` fecha o ciclo:
ele exige que `carregar_config()` **falhe** mesmo com um `.env` real e funcional na raiz — se a
fixture for apagada, ele falha (verificado por mutação em 2026-12-11).

```bash
.venv/bin/python -m pytest tests/   # verde sem .env, sem credencial, sem rede
```

## Validação em ambiente limpo (UC-007)

Executada em 2026-12-11 num diretório novo, **sem `.env`**, seguindo só este README:

1. Copia do repositório sem `.env`, sem `.venv` e sem `scripts` locais (equivale a um
   `git clone` da branch).
2. Venv nova com Python 3.14 + `pip install -r requirements.txt` — instala exatamente as
   versões fixadas acima.
3. `python -m pytest tests/` — **124 testes passaram e 1 pulou** (o que verifica o `.env`
   no Git precisa de `git`, ausente nesse container), sem `.env`, sem credencial e sem
   nenhuma chamada de rede ao portal. No diretório de trabalho, com `.env` real na raiz, a
   suíte completa tem 125 verdes (o teste de isolamento só é coletado quando há arquivo).
   *(Registro feito em 2026-12-11, quando a suíte tinha 104 casos; os 21 testes do servidor
   HTTP entraram depois, no UC-008, e a validação foi repetida com eles — mesma metodologia,
   mesmos resultados.)*
4. Com variáveis `LLM_*` falsas exportadas no shell, a suíte continua verde — prova de que
   os testes não leem o ambiente de quem roda.
5. Com um `.env` de valores falsos na raiz, a suíte continua verde — os testes ignoram o
   arquivo (critério de aceite 1).
6. Fluxo real pelo caminho do README (`echo ... | python -m analisador_rotulos`) com config
   apontando para um endereço sem servidor: falha previsível tratada em mensagem clara no
   stderr, código de saída `1`, stdout vazio — o pipeline ponta a ponta funciona no ambiente
   limpo. A chamada bem-sucedida ao portal real foi revalidada na mesma data (2026-12-11):
   entrada de exemplo → JSON validado no stdout (3 ingredientes com status explícito, aditivo
   decodificado, disclaimer presente), logs no stderr, exit `0` — capturada em
   `/tmp/uc007_ok.json` na máquina de validação.

- **O que deu errado:** nada bloqueou instalação nem suíte. Dois achados durante a validação:
  (a) o comando de teste do README usa `.venv/bin/python`, caminho de Linux/macOS; no Windows
  é `.venv\Scripts\python.exe` (já anotado no passo a passo); (b) seis testes antigos de `main`
  passavam lendo o `.env` real de quem executa — dependência externa que violava a fronteira de
  isolamento deste UC.
- **O que foi corrigido:** esses seis testes agora simulam a config explicitamente
  (`monkeypatch.setattr(__main__, "carregar_config", ...)`), como os demais testes de `main`
  já faziam; `requirements.txt` passou de faixas (`>=`) para versões fixas (`==`) para tornar a
  instalação reproduzível; e a fixture de `tests/conftest.py` garante o isolamento em todos.

## Rodando no portal (UC-008)

O portal de containers só aceita imagem enviada da sua máquina (ele não compila Dockerfile) e
só expõe a aplicação por HTTP. A casca `analisador_rotulos/servidor.py` existe para isso: um
endpoint só, `POST /analisar`, com o mesmo núcleo do CLI — zero lógica nova.

Passo a passo do deploy:

```bash
# 1. Build local (a imagem resultante tem ~309 MB — o limite do portal é 1024 MB).
docker build -t <seu-identificador>:latest .

# 2. Compactar para upload.
docker save --output app.tar <seu-identificador>:latest

# 3. No dashboard do portal: enviar o .tar, informar a porta interna 8080 e as variáveis
#    de ambiente do formulário — LLM_BASE_URL, LLM_MODEL, LLM_API_KEY e PORTA=8080.
#    Nunca coloque segredos na imagem: ela não contém .env (conferido abaixo).

# 4. Iniciar e acessar pela porta pública aleatória exibida no dashboard:
curl -X POST http://<host>:<porta-publica>/analisar \
     -H 'Content-Type: application/json' \
     -d '{"ingredientes": "leite em pó, sal"}'
```

O corpo da requisição vai **no POST** (não na URL): a request line do gateway do portal é
limitada a ~4 KB; texto maior que isso no corpo é aceito normalmente.

### Testando pelo Postman

O Postman monta a requisição inteira a partir de um comando curl: copie o bloco abaixo, cole em
**Import → Raw text** e clique Import (ou monte à mão: POST, aba Body → raw → JSON). Troque
apenas `<host>` e `<porta-publica>` pelos valores exibidos no dashboard — eles mudam a cada
redeploy, então não vale fixá-los em lugar nenhum:

```bash
curl -X POST http://<host>:<porta-publica>/analisar \
     -H 'Content-Type: application/json' \
     -d '{"ingredientes": "leite em pó, sal, ácido ascórbico (INS 300)"}'
```

Um ajuste antes do primeiro Send: em **Settings → Request timeout in ms**, defina `300000`
(5 minutos). Com o raciocínio do modelo desligado a resposta costuma vir em segundos, mas logo
depois de iniciar o container a LLM interna pode demorar mais para esquentar — sem esse timeout
o Postman corta a conexão antes da resposta chegar.

Para exercitar os erros, basta mudar o corpo ou o método: `{}` devolve `400` com categoria
`corpo-malformado`; GET na mesma URL devolve `404` com `rota-inexistente`. Nenhum desses testes
expõe credencial: a chave fica nas variáveis de ambiente do container, nunca na requisição.

### Evidências da casca HTTP

**Ambiente local (2026-12-11)** — imagem construída exatamente como acima (`docker run` com
as variáveis reais) e servidor rodando direto no WSL. Capturas em `artifacts/` (fora do Git):

- Requisição válida → `HTTP 200` em ~3–4 s, corpo = JSON validado pelo contrato
  (3 ingredientes com status explícito, aditivo decodificado, disclaimer presente).
- Falha controlada — corpo vazio → `HTTP 400` com `{"categoria": "corpo-malformado", ...}`.
- Container sem `LLM_API_KEY` (placeholder enviado à API real) → `HTTP 500` com
  `{"categoria": "credencial-invalida", ...}` — prova de que a imagem funciona sem segredo
  embutido e trata a recusa do servidor.
- Rota errada → `HTTP 404` com `{"categoria": "rota-inexistente", ...}`.
- Imagem limpa — `docker history` sem `.env`; listagem de `/app` dentro do container traz
  só `analisador_rotulos/` e `requirements.txt`.

**Portal (2026-12-13)** — a mesma imagem, publicada no dashboard com a LLM interna do curso
(modelo quantizado Qwen3.5), testada pela porta pública aleatória:

- POST válido → `HTTP 200` com JSON validado; corpo vazio → `HTTP 400`; GET → `HTTP 404`.
- Logo após o boot, 3× `indisponivel` em ~40 s (a LLM interna leva 1–2 min para subir) —
  tratadas como falha previsível, sem traceback, visíveis no log do dashboard.
- Latência antes/depois do controle de raciocínio e o timeout recomendado ao preencher o
  formulário estão explicados em **Configurações descobertas no deploy**, abaixo.

## Configurações descobertas no deploy (portal)

Três decisões que só o teste real contra o portal revelou — cada uma já está no código,
com justificativa no comentário do local:

1. **TLS sem verificação de certificado** (`analise.py::_cliente`). A LLM interna do
   portal usa certificado autogerado; o guia da plataforma manda desativar a verificação
   no cliente HTTP. Sem isso, toda chamada ao servidor interno falharia em handshake. O
   tráfego continua criptografado — apenas a identidade do servidor não é validada, o
   que é aceitável no ambiente fechado e monitorado do curso.
2. **Thinking desligado por dois campos juntos** (`extra_body` em `chamar_llm`). Cada
   backend entende um campo e ignora o estranho: `enable_thinking=false` funciona na API
   cloud atual (medição 2026-12-13: com ele, `reasoning_content` some da resposta); no
   servidor-alvo Ollama/Qwen3.5 quem desliga é `reasoning_effort="none"` (a camada
   OpenAI expõe o thinking como `reasoning_content`, e o valor `"none"` é o documentado).
   Enviar os dois torna a chamada correta nos dois servidores sem configuração extra.
   No portal real, a mesma análise caiu de ~223 s para ~5 s com o campo correto — o custo
   era o raciocínio embutido, não o carregamento do modelo.
3. **Timeout maior no formulário do portal** (`LLM_TIMEOUT_SEGUNDOS=240`). No deploy
   real com o modelo interno frio, a primeira análise levou ~223 s (a segunda, ~44 s) —
   acima do padrão de 120 s, que devolveu `504 timeout`. O reenvio imediato de falhas
   `indisponivel` também se provou no portal: o primeiro POST após o boot caiu nas 3
   tentativas em ~0,3 s (LLM ainda subindo, como o guia avisa) e o seguinte funcionou.

## Limitações conhecidas

- **A validação garante forma, não veracidade.** O contrato assegura que todo ingrediente sai
  com status válido, alerta quando necessário e disclaimer — mas não sabe se o status está
  *semânticamente* certo. Em teste real pelo portal (2026-12-13), o termo *soro de leite*
  recebeu `LIVRE` do modelo quantizado interno: derivação láctea não reconhecida naquele rótulo.
  A resposta passou validada porque "LIVRE" é um status legítimo; o erro estava no significado.
- **Como se mitiga:** o prompt agora enuncia o princípio *"derivado herda o alérgeno de origem,
  nunca LIVRE pela ausência da palavra-chave"* (com exemplos soro/caseinato/lactose → leite).
  No mesmo caso reexecutado após o ajuste, a classificação saiu correta (`RESTRITO`). Reforço:
  isso move a probabilidade, não elimina a classe de erro — sinonímia de rótulos não fecha em
  lista, e medir qualidade em lote exigiria conjunto de referência, cortado do P0 como fase
  futura por decisão registrada na spec do UC-007.
- **Por isso o disclaimer existe:** a ferramenta é informacional e termina toda análise lembrando
  que não substitui a leitura do rótulo oficial nem orientação médica. O intervalo entre "o
  modelo acertou" e "pode confiar cegamente" é assumido como limite do protótipo, não escondido.

## Como o projeto é organizado

| Caminho | Para que serve |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Regras do projeto: lema, régua de proporcionalidade, níveis, invariantes. |
| [docs/PRD.md](docs/PRD.md) | O que o produto faz e por quê (requisitos de negócio). |
| [docs/specs/](docs/specs/00-DECOMPOSICAO.md) | Os 8 casos de uso, em ordem de implementação. |
| [docs/referencias/](docs/referencias/enunciado-oficial-p0.md) | Enunciado oficial do P0 (transcrição). |
| `analisador_rotulos/` | Código do analisador (config, contrato, análise, ponto de entrada, servidor HTTP). |
| `Dockerfile` / `.dockerignore` | Imagem mínima para o portal (UC-008): build local, `docker save`, upload. |
| `.github/prompts/` | Prompts do processo: brainstorm → PRD → specs → implementação. |
| `.github/skills/` | Como implementar (`implementacao`) e revisar (`revisao`). |

**Dependências entre os módulos** (todas apontam para o domínio; nenhuma aponta para as
interfaces): `contrato.py` não conhece nenhum outro módulo — é a folha estável onde moram a
validação, o erro categorizado e a serialização. `config.py` importa só o tipo de erro.
`analise.py` importa esses dois e é o **único** lugar que conhece a biblioteca `openai`.
`__main__.py` e `servidor.py` são entradas paralelas: chamam a mesma `analisar` e o mesmo
`serializar`, sem que um importe o outro. A consequência prática, testável: trocar o LLM toca
um arquivo; testar sem rede é injetar um parâmetro; CLI e HTTP não divergem porque compartilham
a saída. O ponto de concentração é `config.py` (importado por três) — aceitável neste tamanho,
porque ele próprio não depende de ninguém além do contrato.

## Processo

1. `brainstorm-cetico` — sabatina da ideia.
2. `gerar-prd` — gera `docs/PRD.md`.
3. `gerar-specs` — quebra o PRD em casos de uso em `docs/specs/`.
4. `implementar-uc` — implementa um caso de uso por vez, com revisão antes do merge.

Os níveis do curso (`p0-basico`, `p0-intermediario`, `p0-avancado`) são marcos do mesmo
código, marcados por tag ao final de cada nível.
