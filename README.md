# Analisador de Rótulos de Alimentos (P0)

Protótipo educacional que recebe o texto de ingredientes de um alimento industrializado e
devolve, usando um único LLM:

- um **painel de alertas** de restrição alimentar — cada ingrediente marcado como
  `RESTRITO`, `LIVRE` ou `INDETERMINADO`;
- a **tradução dos aditivos** (códigos INS) para linguagem simples;
- um aviso de que a análise não substitui orientação médica.

> *"Maturidade significa resolver bem um problema pequeno."* — lema do P0.

## Situação

UC-006 implementado: além do fluxo ponta a ponta (`stdin → LLM → JSON validado`) com as falhas
previsíveis tratadas em mensagem clara no stderr (sem traceback) e da entrega a terceiros, o
programa agora registra o andamento da execução em `stderr` via `logging` da biblioteca padrão —
início com o tamanho da entrada, cada tentativa, a categoria de cada falha e o sucesso com a
duração. Nenhum log contém a chave, o texto dos ingredientes ou a resposta bruta do modelo; o
`stdout` continua reservado ao JSON validado.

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
   o servidor interno não valida credencial — ausente, a config envia o placeholder `not-needed`,
   exigido apenas pela biblioteca `openai`. Nunca versione o `.env` (ele já está no `.gitignore`).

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

## Variáveis de ambiente

Todas são lidas por `carregar_config` (único ponto do projeto que lê o ambiente). Os nomes vêm
de `analisador_rotulos/config.py` (`VARIAVEIS_CONFIG`); um teste garante que o `.env.example`
lista exatamente essas variáveis.

| Variável | Obrigatória? | Para que serve | Padrão se omitida |
| --- | --- | --- | --- |
| `LLM_BASE_URL` | Sim | Endereço da API compatível com OpenAI do portal (precisa começar com `http://` ou `https://`). | — |
| `LLM_MODEL` | Sim | Nome do modelo a usar no portal. | — |
| `LLM_API_KEY` | Não | Chave de acesso. O servidor interno não a valida; ausente, vai o placeholder `not-needed`. | `not-needed` |
| `LLM_TIMEOUT_SEGUNDOS` | Não | Segundos de espera máxima por chamada ao LLM (inteiro > 0). | `120` |
| `LLM_MAX_TENTATIVAS` | Não | Máximo de tentativas para falhas reenviáveis (inteiro > 0). | `3` |
| `LLM_TEMPERATURE` | Não | Temperatura da geração, número entre 0 e 2. | `1.0` |
| `LLM_MAX_TOKENS` | Não | Limite de tokens da resposta (inteiro > 0). | portal usa o próprio limite |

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
3. `python -m pytest tests/` — **103 testes passaram e 1 pulou** (o que verifica o `.env`
   no Git precisa de `git`, ausente nesse container), sem `.env`, sem credencial e sem
   nenhuma chamada de rede ao portal. No diretório de trabalho, com `.env` real na raiz, a
   suíte completa tem 104 verdes (o teste de isolamento só é coletado quando há arquivo).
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

## Como o projeto é organizado

| Caminho | Para que serve |
| --- | --- |
| [AGENTS.md](AGENTS.md) | Regras do projeto: lema, régua de proporcionalidade, níveis, invariantes. |
| [docs/PRD.md](docs/PRD.md) | O que o produto faz e por quê (requisitos de negócio). |
| [docs/specs/](docs/specs/00-DECOMPOSICAO.md) | Os 8 casos de uso, em ordem de implementação. |
| [docs/referencias/](docs/referencias/enunciado-oficial-p0.md) | Enunciado oficial do P0 (transcrição). |
| `analisador_rotulos/` | Código do analisador (config, contrato, análise, ponto de entrada). |
| `.github/prompts/` | Prompts do processo: brainstorm → PRD → specs → implementação. |
| `.github/skills/` | Como implementar (`implementacao`) e revisar (`revisao`). |

## Processo

1. `brainstorm-cetico` — sabatina da ideia.
2. `gerar-prd` — gera `docs/PRD.md`.
3. `gerar-specs` — quebra o PRD em casos de uso em `docs/specs/`.
4. `implementar-uc` — implementa um caso de uso por vez, com revisão antes do merge.

Os níveis do curso (`p0-basico`, `p0-intermediario`, `p0-avancado`) são marcos do mesmo
código, marcados por tag ao final de cada nível.
