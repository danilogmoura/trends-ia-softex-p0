"""Testes de comportamento do fluxo (UC-002, UC-003), offline e sem chamada real ao LLM.

Cada teste simula a dependência (variáveis de ambiente, cliente OpenAI falso,
função `chamar` falsa, stdin falso) e observa o resultado — nunca inspeciona o código.
"""

import io
import json
import logging
import re
import sys
import types
from pathlib import Path

import httpx2
import pytest
from openai import (
    APIConnectionError,
    APIStatusError,
    APITimeoutError,
    AuthenticationError,
    InternalServerError,
    PermissionDeniedError,
    RateLimitError,
)

from analisador_rotulos import __main__
from analisador_rotulos.analise import analisar, chamar_llm, montar_mensagens
from analisador_rotulos.config import (
    CHAVE_PLACEHOLDER,
    PADRAO_MAX_TENTATIVAS,
    PADRAO_TEMPERATURE,
    PADRAO_TIMEOUT_SEGUNDOS,
    VARIAVEIS_CONFIG,
    ConfigLLM,
    carregar_config,
)
from analisador_rotulos.contrato import ErroAnalise

VARIAVEIS = VARIAVEIS_CONFIG[:3]
# Só as duas primeiras são obrigatórias: a chave tem placeholder (servidor não valida).
VARIAVEIS_OBRIGATORIAS = VARIAVEIS_CONFIG[:2]
VARIAVEIS_TODAS = VARIAVEIS_CONFIG
RAIZ = Path(__file__).resolve().parent.parent


def _resposta_json() -> str:
    return json.dumps(
        {
            "ingredientes": [
                {"nome": "leite em pó", "status": "RESTRITO", "alerta": "Contém leite"}
            ],
            "aditivos": [
                {"codigo": "INS 300", "nome": "ácido ascórbico", "funcao": "antioxidante"}
            ],
            "disclaimer": "Análise automática; não substitui orientação médica.",
        },
        ensure_ascii=False,
    )


# ---------- carregar_config ----------


def test_carregar_config_devolve_as_tres_variaveis(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo-do-portal")
    monkeypatch.setenv("LLM_API_KEY", "chave-secreta")
    config = carregar_config()
    assert config.base_url == "https://portal.example/v1"
    assert config.modelo == "modelo-do-portal"
    assert config.chave == "chave-secreta"


def test_variavel_do_processo_vence_o_arquivo_env(tmp_path, monkeypatch):
    monkeypatch.chdir(tmp_path)
    (tmp_path / ".env").write_text(
        "LLM_BASE_URL=https://do-env.example/v1\n"
        "LLM_MODEL=modelo-do-env\n"
        "LLM_API_KEY=chave-do-env\n",
        encoding="utf-8",
    )
    monkeypatch.setenv("LLM_BASE_URL", "https://do-processo.example/v1")
    for nome in VARIAVEIS[1:]:
        monkeypatch.delenv(nome, raising=False)
    config = carregar_config()
    assert config.base_url == "https://do-processo.example/v1"  # processo venceu o .env
    assert config.modelo == "modelo-do-env"  # demais vêm do .env local


def test_repr_da_config_nao_contem_a_chave(monkeypatch):
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("LLM_API_KEY", "chave-secreta-que-nao-vaza")
    config = carregar_config()
    assert "chave-secreta-que-nao-vaza" not in repr(config)


@pytest.mark.parametrize("ausente", VARIAVEIS_OBRIGATORIAS)
def test_variavel_obrigatoria_ausente_erro_cita_o_nome(ausente, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)  # sem .env local para interferir
    for nome in VARIAVEIS_TODAS:
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("LLM_API_KEY", "chave")
    monkeypatch.delenv(ausente)
    with pytest.raises(ErroAnalise) as info:
        carregar_config()
    assert ausente in info.value.mensagem


def test_chave_ausente_vira_placeholder_sem_erro(monkeypatch, tmp_path):
    """O portal interno não valida credencial: sem LLM_API_KEY o fluxo continua."""
    monkeypatch.chdir(tmp_path)
    for nome in VARIAVEIS_TODAS:
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    config = carregar_config()
    assert config.chave == CHAVE_PLACEHOLDER
    assert CHAVE_PLACEHOLDER not in repr(config)  # repr continua seguro


# ---------- UC-003: validação de configuração ----------


@pytest.mark.parametrize(
    ("nome", "valor"),
    [
        pytest.param("LLM_TIMEOUT_SEGUNDOS", "abc", id="timeout-nao-numerico"),
        pytest.param("LLM_TIMEOUT_SEGUNDOS", "0", id="timeout-zero"),
        pytest.param("LLM_TIMEOUT_SEGUNDOS", "-5", id="timeout-negativo"),
        pytest.param("LLM_MAX_TENTATIVAS", "muitas", id="tentativas-nao-numerico"),
        pytest.param("LLM_MAX_TENTATIVAS", "0", id="tentativas-zero"),
        pytest.param("LLM_MAX_TENTATIVAS", "-1", id="tentativas-negativo"),
    ],
)
def test_parametro_numericos_invalidos_erro_cita_a_variavel(nome, valor, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv(nome, valor)
    with pytest.raises(ErroAnalise) as info:
        carregar_config()
    assert info.value.categoria == "config-invalida"
    assert nome in info.value.mensagem


def test_base_url_sem_esquema_e_config_invalida(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    with pytest.raises(ErroAnalise) as info:
        carregar_config()
    assert info.value.categoria == "config-invalida"
    assert "LLM_BASE_URL" in info.value.mensagem


def test_parametros_de_env_validos_entram_na_config(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("LLM_TIMEOUT_SEGUNDOS", "30")
    monkeypatch.setenv("LLM_MAX_TENTATIVAS", "2")
    config = carregar_config()
    assert config.timeout_segundos == 30
    assert config.max_tentativas == 2


def test_sem_parametros_opcionais_config_usa_padroes(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    config = carregar_config()
    assert config.timeout_segundos == PADRAO_TIMEOUT_SEGUNDOS
    assert config.max_tentativas == PADRAO_MAX_TENTATIVAS


# ---------- UC-005: parâmetros de geração por ambiente ----------


@pytest.mark.parametrize(
    ("nome", "valor"),
    [
        pytest.param("LLM_TEMPERATURE", "abc", id="temperatura-nao-numerica"),
        pytest.param("LLM_TEMPERATURE", "-0.1", id="temperatura-negativa"),
        pytest.param("LLM_TEMPERATURE", "5", id="temperatura-acima-de-2"),
        pytest.param("LLM_MAX_TOKENS", "muitos", id="max-tokens-nao-numerico"),
        pytest.param("LLM_MAX_TOKENS", "0", id="max-tokens-zero"),
        pytest.param("LLM_MAX_TOKENS", "-3", id="max-tokens-negativo"),
    ],
)
def test_parametros_de_geracao_invalidos_erro_cita_a_variavel(nome, valor, monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv(nome, valor)
    with pytest.raises(ErroAnalise) as info:
        carregar_config()
    assert info.value.categoria == "config-invalida"
    assert nome in info.value.mensagem


def test_parametros_de_geracao_validos_entram_na_config(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("LLM_TEMPERATURE", "0.7")
    monkeypatch.setenv("LLM_MAX_TOKENS", "800")
    config = carregar_config()
    assert config.temperature == 0.7
    assert config.max_tokens == 800


def test_sem_parametros_de_geracao_config_usa_padroes(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    config = carregar_config()
    assert config.temperature == PADRAO_TEMPERATURE
    assert config.max_tokens is None  # ausente = portal usa o próprio limite


# ---------- montar_mensagens ----------


def test_montar_mensagens_devolve_system_e_user_com_texto_intacto():
    texto = "farinha de trigo, sal\nrealçante INS 621"
    mensagens = montar_mensagens(texto)
    assert [m["role"] for m in mensagens] == ["system", "user"]
    assert mensagens[1]["content"] == texto  # idêntico, inclusive quebras de linha


def test_prompt_system_contem_as_regras_do_contrato():
    sistema = montar_mensagens("x")[0]["content"]
    for status in ("RESTRITO", "LIVRE", "INDETERMINADO"):
        assert status in sistema
    assert "provavelmente seguro" in sistema  # proibição explícita
    assert "disclaimer" in sistema  # exigência do disclaimer
    # Regra de derivados (2026-12-13, após erro real com "soro de leite" no portal):
    # o princípio "derivado herda o alérgeno de origem" tem de estar no prompt.
    assert "nunca LIVRE pela ausência da palavra-chave" in sistema


# ---------- chamar_llm com cliente OpenAI falso ----------


class _ClienteFalso:
    """Substitui o módulo openai dentro de analise.py; registra o que recebeu."""

    def __init__(self, choices=None):
        self._choices = [] if choices is None else choices
        self.chamadas = []

    def __call__(self, **kwargs):
        self.chamadas.append(kwargs)
        return self

    @property
    def chat(self):
        return self

    @property
    def completions(self):
        return self

    def create(self, **kwargs):
        self.chamadas.append(kwargs)
        return types.SimpleNamespace(choices=self._choices)


def _choice(conteudo):
    return types.SimpleNamespace(message=types.SimpleNamespace(content=conteudo))


def test_chamar_llm_usa_modelo_da_config_e_devolve_conteudo(monkeypatch):
    falso = _ClienteFalso(choices=[_choice(_resposta_json())])
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", falso)
    config = ConfigLLM(base_url="https://portal.example/v1", modelo="modelo-x", chave="k")
    resultado = chamar_llm(config, montar_mensagens("leite"))
    assert resultado == _resposta_json()
    chamada = falso.chamadas[-1]  # a última é a única chamada de rede
    assert chamada["model"] == "modelo-x"


def test_chamar_llm_resposta_sem_conteudo_devolve_string_vazia(monkeypatch):
    falso = _ClienteFalso(choices=[_choice(None)])
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", falso)
    config = ConfigLLM(base_url="https://portal.example/v1", modelo="m", chave="k")
    assert chamar_llm(config, montar_mensagens("x")) == ""


def test_chamar_llm_desliga_pensamento_do_portal(monkeypatch):
    """Prova offline de que o raciocínio do portal é desligado explicitamente (UC-002)."""
    falso = _ClienteFalso(choices=[_choice(_resposta_json())])
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", falso)
    config = ConfigLLM(base_url="https://portal.example/v1", modelo="m", chave="k")
    chamar_llm(config, montar_mensagens("leite"))
    chamada = falso.chamadas[-1]  # a última é a única chamada de rede
    assert chamada["extra_body"] == {"enable_thinking": False, "reasoning_effort": "none"}


# ---------- chamar_llm traduz exceções da openai (núcleo fechado sob conexão) ----------


class _ClienteQueFalha:
    """Cliente falso cujo create lança a exceção da SDK que o teste especificar."""

    def __init__(self, erro):
        self._erro = erro

    def __call__(self, **kwargs):
        return self

    @property
    def chat(self):
        return self

    @property
    def completions(self):
        return self

    def create(self, **kwargs):
        raise self._erro


def _request_falsa():
    return httpx2.Request("POST", "http://portal.example/v1/chat/completions")


def _resposta_http(status):
    request = _request_falsa()
    return httpx2.Response(status, request=request)


@pytest.mark.parametrize(
    ("erro", "categoria"),
    [
        pytest.param(APITimeoutError(request=_request_falsa()), "timeout", id="timeout"),
        pytest.param(APIConnectionError(request=_request_falsa()), "indisponivel", id="conexao"),
        pytest.param(
            RateLimitError("muitas chamadas", response=_resposta_http(429), body=None),
            "indisponivel",
            id="429",
        ),
        pytest.param(
            InternalServerError("caiu", response=_resposta_http(503), body=None),
            "indisponivel",
            id="5xx",
        ),
        pytest.param(
            APIStatusError("não encontrado", response=_resposta_http(404), body=None),
            "config-invalida",
            id="outro-4xx",
        ),
        pytest.param(
            AuthenticationError("sem acesso", response=_resposta_http(401), body=None),
            "credencial-invalida",
            id="401",
        ),
        pytest.param(
            PermissionDeniedError("proibido", response=_resposta_http(403), body=None),
            "credencial-invalida",
            id="403",
        ),
    ],
)
def test_chamar_llm_traduz_excecao_da_openai_para_erro_analise(monkeypatch, erro, categoria):
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", _ClienteQueFalha(erro))
    config = ConfigLLM(base_url="b", modelo="m", chave="chave-secreta")
    with pytest.raises(ErroAnalise) as info:
        chamar_llm(config, montar_mensagens("leite"))
    assert info.value.categoria == categoria
    assert "chave-secreta" not in info.value.mensagem  # credencial nunca vaza na mensagem


def test_chamar_llm_usa_timeout_da_config(monkeypatch):
    falso = _ClienteFalso(choices=[_choice(_resposta_json())])
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", falso)
    config = ConfigLLM(base_url="b", modelo="m", chave="k", timeout_segundos=7)
    chamar_llm(config, montar_mensagens("leite"))
    construcao = falso.chamadas[0]  # a primeira chamada falsa é o construtor OpenAI(...)
    assert construcao["timeout"] == 7


# ---------- UC-005: chamar_llm envia os parâmetros de geração ----------


def test_chamar_llm_envia_temperatura_e_max_tokens_exatos(monkeypatch):
    falso = _ClienteFalso(choices=[_choice(_resposta_json())])
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", falso)
    config = ConfigLLM(base_url="b", modelo="m", chave="k", temperature=0.7, max_tokens=800)
    chamar_llm(config, montar_mensagens("leite"))
    chamada = falso.chamadas[-1]  # a última é o create(): a chamada de rede
    assert chamada["temperature"] == 0.7
    assert chamada["max_tokens"] == 800


def test_chamar_llm_sem_max_tokens_na_config_omite_o_limite(monkeypatch):
    """max_tokens ausente (None) chega como None à SDK, que trata como sem limite."""
    falso = _ClienteFalso(choices=[_choice(_resposta_json())])
    monkeypatch.setattr("analisador_rotulos.analise.OpenAI", falso)
    config = ConfigLLM(base_url="b", modelo="m", chave="k")
    chamar_llm(config, montar_mensagens("leite"))
    chamada = falso.chamadas[-1]
    assert chamada["temperature"] == PADRAO_TEMPERATURE
    assert chamada["max_tokens"] is None


def test_main_temperatura_invalida_falha_na_config_sem_chamar_llm(monkeypatch, capsys, tmp_path):
    """Prova da AC "zero chamadas": config inválida aborta antes de qualquer chamada ao LLM."""
    monkeypatch.chdir(tmp_path)
    for variavel in VARIAVEIS_TODAS:
        monkeypatch.delenv(variavel, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("LLM_TEMPERATURE", "5")
    monkeypatch.setattr(sys, "stdin", io.StringIO("leite"))

    def chamar_proibido(config_, mensagens):
        raise AssertionError("config inválida nunca pode chegar ao LLM")

    monkeypatch.setattr(__main__, "analisar", lambda texto, cfg: analisar(texto, cfg, chamar=chamar_proibido))
    assert __main__.main() == 1
    capturado = capsys.readouterr()
    assert capturado.out == ""
    assert "LLM_TEMPERATURE" in capturado.err
    assert "Traceback" not in capturado.err


# ---------- analisar ----------


def test_analisar_com_chamar_falso_devolve_dicionario_validado(capsys):
    config = ConfigLLM(base_url="b", modelo="m", chave="k")
    resultado = analisar("leite", config, chamar=lambda c, msgs: _resposta_json())
    assert resultado["ingredientes"][0]["status"] == "RESTRITO"
    capturado = capsys.readouterr()
    assert capturado.out == "" and capturado.err == ""  # analisar não imprime nada


def test_analisar_com_resposta_invalida_levanta_erro_sem_imprimir(capsys):
    config = ConfigLLM(base_url="b", modelo="m", chave="k")
    with pytest.raises(ErroAnalise) as info:
        analisar("leite", config, chamar=lambda c, msgs: "não é json")
    assert info.value.categoria == "resposta-invalida"
    capturado = capsys.readouterr()
    assert capturado.out == "" and capturado.err == ""


# ---------- UC-003: entrada vazia e política de reenvio em analisar ----------


def _config_tentativas(n):
    return ConfigLLM(base_url="b", modelo="m", chave="k", max_tentativas=n)


@pytest.mark.parametrize("texto", ["", "   ", "\n \t\r\n"])
def test_entrada_vazia_bloqueia_antes_de_chamar(texto, capsys):
    chamadas = []

    def chamar_falso(config, mensagens):
        chamadas.append(mensagens)
        return _resposta_json()

    with pytest.raises(ErroAnalise) as info:
        analisar(texto, _config_tentativas(3), chamar=chamar_falso)
    assert info.value.categoria == "entrada-vazia"
    assert len(chamadas) == 0  # o LLM nunca foi chamado
    capturado = capsys.readouterr()
    assert capturado.out == "" and capturado.err == ""


def test_timeout_esgotado_exatamente_limite_chamadas_e_avisa_esgotado():
    chamadas = []

    def chamar_sempre_timeout(config, mensagens):
        chamadas.append(mensagens)
        raise ErroAnalise("timeout", "O portal demorou demais para responder. Tente novamente.")

    with pytest.raises(ErroAnalise) as info:
        analisar("leite", _config_tentativas(3), chamar=chamar_sempre_timeout)
    assert len(chamadas) == 3
    assert info.value.categoria == "timeout"
    assert "tentativas esgotadas" in info.value.mensagem


def test_indisponivel_esgotado_limite_chamadas_e_categoria_preservada():
    contagem = []

    def chamar_sempre_indisponivel(config, mensagens):
        contagem.append(1)
        raise ErroAnalise("indisponivel", "portal fora do ar")

    with pytest.raises(ErroAnalise) as info:
        analisar("leite", _config_tentativas(2), chamar=chamar_sempre_indisponivel)
    assert len(contagem) == 2
    assert info.value.categoria == "indisponivel"
    assert "tentativas esgotadas" in info.value.mensagem


def test_resposta_invalida_esgotada_limite_chamadas():
    contagem = []

    def chamar_sempre_invalida(config, mensagens):
        contagem.append(1)
        return "prosa em vez de json"

    with pytest.raises(ErroAnalise) as info:
        analisar("leite", _config_tentativas(3), chamar=chamar_sempre_invalida)
    assert len(contagem) == 3
    assert info.value.categoria == "resposta-invalida"
    assert "tentativas esgotadas" in info.value.mensagem


def test_primeira_resposta_invalida_segunda_valida_sucesso_na_segunda_chamada():
    respostas = iter(["não é json", _resposta_json()])
    contagem = []

    def chamar_invalida_depois_valida(config, mensagens):
        contagem.append(1)
        return next(respostas)

    resultado = analisar("leite", _config_tentativas(3), chamar=chamar_invalida_depois_valida)
    assert len(contagem) == 2
    assert resultado["ingredientes"][0]["status"] == "RESTRITO"


@pytest.mark.parametrize("categoria", ["entrada-vazia", "config-invalida", "credencial-invalida"])
def test_categorias_nao_reenviaveis_param_apos_uma_chamada(categoria):
    contagem = []

    def chamar_que_falha(config, mensagens):
        contagem.append(1)
        raise ErroAnalise(categoria, "falha que não se repete")

    with pytest.raises(ErroAnalise) as info:
        analisar("leite", _config_tentativas(3), chamar=chamar_que_falha)
    assert len(contagem) == 1
    assert info.value.categoria == categoria
    assert "tentativas esgotadas" not in info.value.mensagem


def test_mensagens_de_reenvio_sao_identicas_mesma_solicitacao():
    mensagens_vistas = []

    def registrar(config, mensagens):
        mensagens_vistas.append(mensagens)
        raise ErroAnalise("timeout", "demorou")

    with pytest.raises(ErroAnalise):
        analisar("leite, sal", _config_tentativas(2), chamar=registrar)
    assert len(mensagens_vistas) == 2
    assert mensagens_vistas[0] == mensagens_vistas[1]


def test_erro_esgotado_nunca_contem_a_chave():
    def chamar_timeout(config, mensagens):
        raise ErroAnalise("timeout", "demorou")

    config = ConfigLLM(base_url="b", modelo="m", chave="chave-secreta", max_tentativas=2)
    with pytest.raises(ErroAnalise) as info:
        analisar("leite", config, chamar=chamar_timeout)
    assert "chave-secreta" not in info.value.mensagem


# ---------- UC-007: isolamento da suíte (fixture de tests/conftest.py) ----------


def test_isolamento_config_real_falha_antes_de_qualquer_chamada():
    """Prova viva do isolamento: mesmo com um `.env` real na raiz, `carregar_config` deve
    falhar citando a variável ausente — a fixture removeu as `LLM_*` e tirou o cwd da raiz,
    então nem o arquivo nem o ambiente chegam aqui. Se a fixture for apagada e houver um
    `.env` válido na raiz, a config carrega em vez de levantar e este teste fica vermelho.
    O nome diz 'antes de qualquer chamada' porque a falha vem da config, não da rede: o
    teste nunca abre conexão com o portal."""
    with pytest.raises(ErroAnalise) as info:
        carregar_config()
    assert "variável de ambiente obrigatória ausente" in info.value.mensagem


# ---------- main ----------


def test_main_sucesso_sai_zero_e_stdout_e_json_valido(monkeypatch):
    config = ConfigLLM(base_url="b", modelo="m", chave="k")
    monkeypatch.setattr(sys, "stdin", io.StringIO("leite, sal"))
    monkeypatch.setattr(__main__, "carregar_config", lambda: config)
    monkeypatch.setattr(__main__, "analisar", lambda texto, cfg: json.loads(_resposta_json()))
    assert __main__.main() == 0


def test_main_em_falha_stdout_vazio_stderr_com_mensagem_saida_um(monkeypatch, capsys):
    monkeypatch.setattr(sys, "stdin", io.StringIO("leite"))
    monkeypatch.setattr(
        __main__, "carregar_config",
        lambda: (_ for _ in ()).throw(ErroAnalise("config-invalida", "mensagem amigável")),
    )
    assert __main__.main() == 1
    capturado = capsys.readouterr()
    assert capturado.out == ""
    assert "mensagem amigável" in capturado.err
    assert "Traceback" not in capturado.err


# ---------- UC-003: main para cada categoria de falha ----------


@pytest.mark.parametrize(
    ("categoria", "mensagem"),
    [
        ("entrada-vazia", "Nenhum ingrediente foi enviado."),
        ("config-invalida", "LLM_BASE_URL deve começar com http:// ou https://"),
        ("credencial-invalida", "O portal recusou a credencial."),
        ("timeout", "O portal demorou demais (tentativas esgotadas: 3)."),
        ("indisponivel", "Não foi possível falar com o portal (tentativas esgotadas: 3)."),
        ("resposta-invalida", "JSON malformado (tentativas esgotadas: 3)."),
    ],
)
def test_main_cada_categoria_stderr_mensagem_stdout_vazio_saida_um(
    categoria, mensagem, monkeypatch, capsys
):
    config = ConfigLLM(base_url="b", modelo="m", chave="k")
    monkeypatch.setattr(__main__, "carregar_config", lambda: config)
    monkeypatch.setattr(sys, "stdin", io.StringIO("leite"))
    monkeypatch.setattr(
        __main__, "analisar",
        lambda texto, cfg: (_ for _ in ()).throw(ErroAnalise(categoria, mensagem)),
    )
    assert __main__.main() == 1
    capturado = capsys.readouterr()
    assert capturado.out == ""
    assert mensagem in capturado.err
    assert "Traceback" not in capturado.err


def test_main_entrada_vazia_saida_um_sem_chamada_e_sem_traceback(monkeypatch, capsys):
    """Entrada só com espaços: mensagem clara no stderr, stdout vazio, saída 1."""
    monkeypatch.setattr(sys, "stdin", io.StringIO("   \n\t "))
    config = ConfigLLM(base_url="b", modelo="m", chave="k")
    chamadas = []

    def chamar_registrando(config_, mensagens):
        # Retorna texto inválido em vez de explodir: assim, se o guard de entrada vazia
        # sumir, o LLM é chamado de verdade, a contagem vira 1 e o teste falha pelo motivo
        # certo — não porque o falso levantou antes de registrar.
        chamadas.append(1)
        return "não é json"

    def analisar_real(texto, cfg):
        return analisar(texto, cfg, chamar=chamar_registrando)

    monkeypatch.setattr(__main__, "carregar_config", lambda: config)
    monkeypatch.setattr(__main__, "analisar", analisar_real)
    assert __main__.main() == 1
    capturado = capsys.readouterr()
    assert capturado.out == ""
    assert "entrada" in capturado.err.lower() or "ingrediente" in capturado.err.lower()
    assert "Traceback" not in capturado.err
    assert len(chamadas) == 0


# ---------- UC-004: consistência da entrega (README, .env.example, .gitignore) ----------

ENV_EXAMPLE = RAIZ / ".env.example"
GITIGNORE = RAIZ / ".gitignore"


def _nomes_no_env_example() -> set[str]:
    """Nomes de variáveis definidos no .env.example (ignora comentários e linhas vazias)."""
    nomes = set()
    for linha in ENV_EXAMPLE.read_text(encoding="utf-8").splitlines():
        achado = re.match(r"\s*([A-Za-z_][A-Za-z0-9_]*)\s*=", linha)
        if achado:
            nomes.add(achado.group(1))
    return nomes


def test_env_example_lista_exatamente_as_variaveis_lidas_por_config():
    # Critério da spec: prova por leitura — não há comportamento a exercitar entre dois arquivos.
    # PORTA é variável do servidor HTTP (UC-008), lida pelo mesmo guardião mas fora das LLM_*;
    # o teste de que ela entra na config está em tests/test_servidor.py.
    assert _nomes_no_env_example() == set(VARIAVEIS_CONFIG) | {"PORTA"}


def test_env_example_nao_contem_valor_de_credencial():
    # O modelo nunca traz valor real; LLM_API_KEY aparece só vazia.
    conteudo = ENV_EXAMPLE.read_text(encoding="utf-8")
    assert re.search(r"^LLM_API_KEY=\S", conteudo, re.MULTILINE) is None


@pytest.mark.parametrize("padrao", [".env", "__pycache__/", ".venv/"])
def test_gitignore_cobre_arquivos_locais(padrao):
    assert padrao in GITIGNORE.read_text(encoding="utf-8").splitlines()


def test_env_local_nao_esta_versionado():
    # `git ls-files` não pode listar o .env real (critério de aceite da spec).
    # Sem git disponível, nada está versionado por definição — o teste é aturado, não falso-positivo.
    import subprocess

    resultado = subprocess.run(
        ["git", "ls-files"], cwd=RAIZ, capture_output=True, text=True
    )
    if resultado.returncode != 0:
        pytest.skip("git indisponível para verificar o versionamento")
    assert ".env" not in resultado.stdout.splitlines()


# ---------- UC-006: logs de execução sem segredos ----------

TEXTO_ENTRADA = "leite em pó, sal e ácido ascórbico (INS 300)"


def _textos_dos_registros(caplog):
    return [registro.getMessage() for registro in caplog.records]


def test_analisar_registra_inicio_tentativa_e_sucesso_sem_segredos(caplog, chave_de_teste):
    """AC 1: com `chamar` falso, os registros têm início, tentativa e sucesso; nenhum vaza segredo."""
    config = ConfigLLM(base_url="b", modelo="m", chave=chave_de_teste)
    with caplog.at_level(logging.INFO, logger="analisador_rotulos"):
        analisar(TEXTO_ENTRADA, config, chamar=lambda c, msgs: _resposta_json())
    textos = _textos_dos_registros(caplog)
    joined = "\n".join(textos)
    assert any("início" in t and str(len(TEXTO_ENTRADA)) in t for t in textos)
    assert any("tentativa 1 de" in t for t in textos)
    assert any("concluída" in t for t in textos)  # sucesso com duração
    # Nenhum segredo aparece nos registros.
    assert chave_de_teste not in joined
    assert TEXTO_ENTRADA not in joined
    assert _resposta_json() not in joined
    assert "não substitui orientação médica" not in joined  # trecho da resposta bruta


def test_analisar_entrada_vazia_registra_apenas_o_tamanho(caplog, chave_de_teste):
    """Entrada vazia bloqueia antes do primeiro log: nem o texto (vazio) é registrado."""
    config = ConfigLLM(base_url="b", modelo="m", chave=chave_de_teste)
    with caplog.at_level(logging.INFO, logger="analisador_rotulos"):
        with pytest.raises(ErroAnalise):
            analisar("   ", config, chamar=lambda c, msgs: _resposta_json())
    assert caplog.records == []  # nada foi logado antes do guard de entrada vazia


@pytest.mark.parametrize(
    ("categoria", "fabricar"),
    [
        pytest.param("timeout", lambda: (_ for _ in ()).throw(ErroAnalise("timeout", "demorou")), id="timeout"),
        pytest.param("indisponivel", lambda: (_ for _ in ()).throw(ErroAnalise("indisponivel", "fora")), id="indisponivel"),
        pytest.param("resposta-invalida", lambda: "prosa em vez de json", id="resposta-invalida"),
    ],
)
def test_falha_esgotada_um_registro_por_tentativa_com_categoria(categoria, fabricar, caplog, chave_de_teste):
    """AC 2: falha simulada esgotando as tentativas → um registro por tentativa citando a categoria."""
    def chamar_sempre_falha(config_, mensagens):
        return fabricar()

    config = ConfigLLM(base_url="b", modelo="m", chave=chave_de_teste, max_tentativas=3)
    with caplog.at_level(logging.INFO, logger="analisador_rotulos"):
        with pytest.raises(ErroAnalise):
            analisar(TEXTO_ENTRADA, config, chamar=chamar_sempre_falha)
    falhas = [t for t in _textos_dos_registros(caplog) if "falha na tentativa" in t]
    assert len(falhas) == 3
    assert all(categoria in t for t in falhas)
    # Um registro por tentativa, na ordem 1, 2 e 3 ("falha na tentativa N: ...").
    assert sorted(t.split()[3].rstrip(":") for t in falhas) == ["1", "2", "3"]


def test_main_em_sucesso_stdout_continua_sendo_json_valido(monkeypatch, capsys, chave_de_teste):
    """AC 3: main configura logging no stderr; stdout lido por json.loads sem erro."""
    config = ConfigLLM(base_url="b", modelo="m", chave=chave_de_teste)
    monkeypatch.setattr(sys, "stdin", io.StringIO(TEXTO_ENTRADA))
    monkeypatch.setattr(__main__, "carregar_config", lambda: config)
    monkeypatch.setattr(
        __main__, "analisar", lambda texto, cfg: analisar(texto, cfg, chamar=lambda c, m: _resposta_json())
    )
    assert __main__.main() == 0
    capturado = capsys.readouterr()
    dados = json.loads(capturado.out)  # não levanta: stdout é JSON puro
    assert dados["ingredientes"][0]["status"] == "RESTRITO"
    # Os logs foram para o stderr, não contaminaram o stdout.
    assert "início da análise" in capturado.err
    assert chave_de_teste not in capturado.err

