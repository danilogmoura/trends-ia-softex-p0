"""Testes de comportamento do servidor HTTP (UC-008), offline e sem chamada real ao LLM.

Cada teste sobe o `Tratador` num socket local numa porta livre, com a função
`analisar` falsa — e observa a resposta HTTP (status + corpo). Nada inspeciona o
código; a prova é sempre requisição → resposta. O AC "POST válido → 200 e corpo igual
ao stdout do CLI" é exercitado chamando as duas funções reais (`servidor.analisar`
falsa = mesma saída simulada; `__main__.main` com stdin falso) e comparando byte a
byte o corpo cru do HTTP com o stdout do CLI.
"""

import io
import json
import socket
import sys
import threading
from http.client import HTTPConnection
from http.server import ThreadingHTTPServer

import pytest

from analisador_rotulos import __main__, servidor
from analisador_rotulos.analise import analisar
from analisador_rotulos.config import PADRAO_PORTA, ConfigLLM
from analisador_rotulos.contrato import ErroAnalise


def _resposta_simulada() -> dict:
    """Mesma resposta validada que os demais testes usam, já como dicionário."""
    return {
        "ingredientes": [
            {"nome": "leite em pó", "status": "RESTRITO", "alerta": "Contém leite"}
        ],
        "aditivos": [
            {"codigo": "INS 300", "nome": "ácido ascórbico", "funcao": "antioxidante"}
        ],
        "disclaimer": "Análise automática; não substitui orientação médica.",
    }


@pytest.fixture
def servidor_local(monkeypatch):
    """Sobe o Tratador numa porta livre (porta 0) com analisar/carregar_config falsos.

    A fixture devolve uma função que faz uma requisição e retorna o trio
    (status, corpo_json, corpo_cru_texto).
    """
    servidor_http = ThreadingHTTPServer(("127.0.0.1", 0), servidor.Tratador)
    thread = threading.Thread(target=servidor_http.serve_forever, daemon=True)
    thread.start()

    def requisitar(metodo, caminho, corpo=None):
        return _requisicao(servidor_http.server_address[1], metodo, caminho, corpo)

    # Expõe a porta para testes que precisam abrir socket cru (sem Content-Length).
    requisitar.porta = servidor_http.server_address[1]
    yield requisitar
    servidor_http.shutdown()
    servidor_http.server_close()


def _requisicao(porta, metodo, caminho, corpo=None):
    conexao = HTTPConnection("127.0.0.1", porta, timeout=5)
    try:
        dados = None
        if corpo is not None:
            dados = corpo if isinstance(corpo, bytes) else json.dumps(corpo).encode("utf-8")
        conexao.request(metodo, caminho, body=dados)
        resposta = conexao.getresponse()
        bruto = resposta.read().decode("utf-8")
        return resposta.status, json.loads(bruto), bruto
    finally:
        conexao.close()


# ---------- POST válido → 200 com o mesmo JSON do CLI ----------


def test_post_valido_devolve_200_e_mesmo_json_do_cli(servidor_local, monkeypatch, capsys):
    resultado = _resposta_simulada()
    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())
    monkeypatch.setattr(servidor, "analisar", lambda texto, cfg: resultado)
    status, corpo, bruto = servidor_local("POST", "/analisar", {"ingredientes": "leite em pó"})
    assert status == 200
    assert corpo == resultado
    # Igualdade com o stdout do CLI para a MESMA resposta simulada (AC literal): exercita
    # __main__.main com stdin/config/analisar falsos e compara BYTE A BYTE com o corpo cru
    # que o servidor enviou — se a serialização do servidor divergir da canônica, falha.
    monkeypatch.setattr(sys, "stdin", io.StringIO("leite em pó"))
    monkeypatch.setattr(__main__, "carregar_config", lambda: _config_porta())
    monkeypatch.setattr(__main__, "analisar", lambda texto, cfg: resultado)
    assert __main__.main() == 0
    saida_cli = capsys.readouterr().out.rstrip("\n")
    assert bruto == saida_cli


def test_corpo_da_resposta_nao_contem_a_chave(servidor_local, monkeypatch, chave_de_teste):
    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta(chave_de_teste))
    monkeypatch.setattr(
        servidor, "analisar", lambda texto, cfg: (_ for _ in ()).throw(
            ErroAnalise("credencial-invalida", "O portal recusou a credencial.")
        )
    )
    status, corpo, _ = servidor_local("POST", "/analisar", {"ingredientes": "leite"})
    assert status == 500
    assert chave_de_teste not in json.dumps(corpo)


# ---------- entrada vazia e corpo malformado → 400 ----------


def test_ingredientes_vazio_devolve_400_mesma_mensagem_do_cli(servidor_local, monkeypatch):
    def analisar_real(texto, cfg):
        return analisar(texto, cfg, chamar=lambda c, m: "")

    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())
    monkeypatch.setattr(servidor, "analisar", analisar_real)
    status, corpo, _ = servidor_local("POST", "/analisar", {"ingredientes": "   "})
    assert status == 400
    assert corpo["categoria"] == "entrada-vazia"
    # A mensagem é exatamente a que o CLI mostraria no stderr.
    assert corpo["mensagem"] == (
        "Nenhum ingrediente foi enviado. Digite o texto do rótulo."
    )


@pytest.mark.parametrize(
    "corpo_bruto",
    [
        b"isso nao e json",
        b'{"outro_campo": "x"}',
        b"[1, 2, 3]",
        b"",
    ],
)
def test_corpo_malformado_devolve_400(corpo_bruto, servidor_local, monkeypatch):
    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())

    def proibido(texto, cfg):
        raise AssertionError("corpo malformado nunca pode chegar ao LLM")

    monkeypatch.setattr(servidor, "analisar", proibido)
    status, corpo, _ = servidor_local("POST", "/analisar", corpo_bruto)
    assert status == 400
    assert corpo["categoria"] == "corpo-malformado"


def _ler_tudo(conexao):
    """Ler a resposta até o fim: um único recv pode voltar só os cabeçalhos."""
    partes = []
    while True:
        pedaco = conexao.recv(65536)
        if not pedaco:
            break
        partes.append(pedaco)
    return b"".join(partes).decode("latin-1")


def test_requisicao_sem_content_length_devolve_400(servidor_local, monkeypatch):
    """Guard de Content-Length ausente: sem ele não há como saber onde termina o corpo."""
    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())

    def proibido(texto, cfg):
        raise AssertionError("requisição sem corpo nunca pode chegar ao LLM")

    monkeypatch.setattr(servidor, "analisar", proibido)
    conexao = socket.create_connection(("127.0.0.1", servidor_local.porta), timeout=5)
    try:
        # Requisição crua: POST sem header Content-Length — o guard deve responder 400.
        conexao.sendall(b"POST /analisar HTTP/1.1\r\nHost: x\r\n\r\n")
        conexao.shutdown(socket.SHUT_WR)
        resposta = _ler_tudo(conexao)
    finally:
        conexao.close()
    assert "400" in resposta.splitlines()[0]
    assert "corpo-malformado" in resposta


# ---------- falhas simuladas → status por categoria ----------


@pytest.mark.parametrize(
    ("categoria", "esperado"),
    [
        ("timeout", 504),
        ("indisponivel", 502),
        ("resposta-invalida", 502),
        ("config-invalida", 400),
        ("credencial-invalida", 500),
    ],
)
def test_cada_categoria_de_falha_tem_status_especifico(categoria, esperado, servidor_local, monkeypatch):
    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())
    mensagem = f"mensagem legivel de {categoria}"

    def falhar(texto, cfg):
        raise ErroAnalise(categoria, mensagem)

    monkeypatch.setattr(servidor, "analisar", falhar)
    status, corpo, _ = servidor_local("POST", "/analisar", {"ingredientes": "leite"})
    assert status == esperado
    assert corpo == {"categoria": categoria, "mensagem": mensagem}


def test_timeout_esgotado_devolve_504_com_categoria_timeout(servidor_local, monkeypatch):
    """AC específico: timeout esgotado (mensagem com 'tentativas esgotadas') → 504."""
    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())

    def falhar(texto, cfg):
        raise ErroAnalise(
            "timeout", "O portal demorou demais para responder. Tente novamente. (tentativas esgotadas: 3)"
        )

    monkeypatch.setattr(servidor, "analisar", falhar)
    status, corpo, _ = servidor_local("POST", "/analisar", {"ingredientes": "leite"})
    assert status == 504
    assert corpo["categoria"] == "timeout"
    assert "tentativas esgotadas" in corpo["mensagem"]


# ---------- payload maior que 4 KB é aceito ----------


def test_texto_maior_que_4kb_no_corpo_e_aceito(servidor_local, monkeypatch):
    resultado = _resposta_simulada()
    chamado_com = []

    def registrar(texto, cfg):
        chamado_com.append(len(texto))
        return resultado

    monkeypatch.setattr(servidor, "carregar_config", lambda: _config_porta())
    monkeypatch.setattr(servidor, "analisar", registrar)
    texto_grande = "ingrediente longo, " * 400  # bem acima de 4 KB
    assert len(texto_grande.encode("utf-8")) > 4096
    status, corpo, _ = servidor_local("POST", "/analisar", {"ingredientes": texto_grande})
    assert status == 200
    assert chamado_com == [len(texto_grande)]


# ---------- rota única ----------


@pytest.mark.parametrize("metodo,caminho", [("GET", "/analisar"), ("POST", "/outra")])
def test_fora_de_post_analisar_devolve_404(metodo, caminho, servidor_local):
    status, corpo, _ = servidor_local(metodo, caminho)
    assert status == 404
    assert corpo["categoria"] == "rota-inexistente"


# ---------- porta vem da config, padrão documentado ----------


def test_sem_PORTA_config_usa_padrao_8080(monkeypatch, tmp_path):
    from analisador_rotulos.config import carregar_config

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.delenv("PORTA", raising=False)
    assert carregar_config().porta == 8080


def test_porta_invalida_erro_cita_a_variavel(monkeypatch, tmp_path):
    from analisador_rotulos.config import carregar_config

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("PORTA", "abc")
    with pytest.raises(ErroAnalise) as info:
        carregar_config()
    assert info.value.categoria == "config-invalida"
    assert "PORTA" in info.value.mensagem


def test_porta_do_ambiente_entra_na_config(monkeypatch, tmp_path):
    from analisador_rotulos.config import carregar_config

    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("LLM_BASE_URL", "https://portal.example/v1")
    monkeypatch.setenv("LLM_MODEL", "modelo")
    monkeypatch.setenv("PORTA", "9090")
    assert carregar_config().porta == 9090


def _config_porta(chave: str = "chave-de-teste") -> ConfigLLM:
    return ConfigLLM(base_url="b", modelo="m", chave=chave, porta=PADRAO_PORTA)
