"""Testes de comportamento do fluxo mínimo (UC-002), offline e sem chamada real ao LLM.

Cada teste simula a dependência (variáveis de ambiente, cliente OpenAI falso,
função `chamar` falsa, stdin falso) e observa o resultado — nunca inspeciona o código.
"""

import io
import json
import sys
import types

import httpx2
import pytest
from openai import (
    APIConnectionError,
    APITimeoutError,
    AuthenticationError,
    PermissionDeniedError,
)

from analisador_rotulos import __main__
from analisador_rotulos.analise import analisar, chamar_llm, montar_mensagens
from analisador_rotulos.config import CHAVE_PLACEHOLDER, ConfigLLM, carregar_config
from analisador_rotulos.contrato import ErroAnalise

VARIAVEIS = ("LLM_BASE_URL", "LLM_MODEL", "LLM_API_KEY")
# Só as duas primeiras são obrigatórias: a chave tem placeholder (servidor não valida).
VARIAVEIS_OBRIGATORIAS = ("LLM_BASE_URL", "LLM_MODEL")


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
    for nome in VARIAVEIS:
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
    for nome in VARIAVEIS:
        monkeypatch.delenv(nome, raising=False)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    config = carregar_config()
    assert config.chave == CHAVE_PLACEHOLDER
    assert CHAVE_PLACEHOLDER not in repr(config)  # repr continua seguro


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
        pytest.param(APITimeoutError(request=_request_falsa()), "indisponivel", id="timeout"),
        pytest.param(APIConnectionError(request=_request_falsa()), "indisponivel", id="conexao"),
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
