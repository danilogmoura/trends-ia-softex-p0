"""Casca HTTP mínima para o portal (UC-008): `POST /analisar` → mesma análise do CLI.

Zero lógica nova: só traduz requisição → `analisar` → resposta. Não valida conteúdo,
não monta prompt, não reenvia — quem faz isso é o núcleo (UC-001 a UC-003). O JSON
devolvido é o mesmo que o CLI imprime no stdout, serializado pela mesma função.

Executar: `python -m analisador_rotulos.servidor` (porta vem de `PORTA`, ver config).
"""

import json
from http import HTTPStatus
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

from .analise import analisar
from .config import carregar_config
from .contrato import ErroAnalise, serializar

# Cada categoria de falha tem um status HTTP fixo; as demais caem em 500.
_STATUS_POR_CATEGORIA = {
    "entrada-vazia": HTTPStatus.BAD_REQUEST,
    "config-invalida": HTTPStatus.BAD_REQUEST,
    "timeout": HTTPStatus.GATEWAY_TIMEOUT,
    "indisponivel": HTTPStatus.BAD_GATEWAY,
    "resposta-invalida": HTTPStatus.BAD_GATEWAY,
    "credencial-invalida": HTTPStatus.INTERNAL_SERVER_ERROR,
}


def _traduzir_erro(erro: ErroAnalise) -> tuple[HTTPStatus, str]:
    """Categoria → status HTTP; a mensagem é exatamente a do CLI."""
    return _STATUS_POR_CATEGORIA.get(erro.categoria, HTTPStatus.INTERNAL_SERVER_ERROR), erro.mensagem


class Tratador(BaseHTTPRequestHandler):
    """Um endpoint só: `POST /analisar`. Herdar de BaseHTTPRequestHandler é o formato
    mínimo que a biblioteca padrão exige para responder HTTP — sem padrão de projeto.
    O handler espera a LLM pelo tempo que for (timeout=None, padrão da stdlib); quem
    limita cada tentativa é LLM_TIMEOUT_SEGUNDOS, já tratado no núcleo."""

    def log_message(self, formato, *args):
        # Silenciar o log de acesso da stdlib: ele registraria o caminho e o User-Agent
        # de cada visita em stdout, misturado com os logs do pacote (que vão ao stderr).
        pass

    def _responder(self, status: HTTPStatus, corpo: str) -> None:
        dados = corpo.encode("utf-8")
        self.send_response(status)
        self.send_header("Content-Type", "application/json; charset=utf-8")
        self.send_header("Content-Length", str(len(dados)))
        self.end_headers()
        self.wfile.write(dados)

    def _negar_rota(self) -> None:
        self._responder(
            HTTPStatus.NOT_FOUND,
            serializar({"categoria": "rota-inexistente", "mensagem": "Use POST /analisar."}),
        )

    def do_GET(self):
        self._negar_rota()

    def do_POST(self):
        if self.path != "/analisar":
            self._negar_rota()
            return
        try:
            tamanho = int(self.headers.get("Content-Length", ""))
        except ValueError:
            # Requisição sem Content-Length (ou com valor não numérico): não há como
            # saber onde termina o corpo — é entrada malformada do cliente.
            self._responder(
                HTTPStatus.BAD_REQUEST,
                serializar(
                    {"categoria": "corpo-malformado", "mensagem": "Corpo ausente: envie Content-Length."}
                ),
            )
            return
        try:
            corpo = json.loads(self.rfile.read(tamanho).decode("utf-8"))
            texto = corpo["ingredientes"]
        except Exception:
            # Corpo que não é JSON, JSON que não é objeto, ou objeto sem o campo
            # "ingredientes" — todos são entrada malformada do cliente (AC da spec).
            self._responder(
                HTTPStatus.BAD_REQUEST,
                serializar(
                    {
                        "categoria": "corpo-malformado",
                        "mensagem": 'O corpo deve ser JSON com o campo "ingredientes".',
                    }
                ),
            )
            return
        try:
            resultado = analisar(texto, carregar_config())
        except ErroAnalise as erro:
            status, mensagem = _traduzir_erro(erro)
            corpo_erro = serializar({"categoria": erro.categoria, "mensagem": mensagem})
            self._responder(status, corpo_erro)
            return
        self._responder(HTTPStatus.OK, serializar(resultado))


def principal() -> None:
    """Sobe o servidor na porta da configuração e atende até ser interrompido."""
    config = carregar_config()
    servidor = ThreadingHTTPServer(("0.0.0.0", config.porta), Tratador)
    print(f"Servidor ouvindo na porta {config.porta}", flush=True)
    try:
        servidor.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        servidor.server_close()


if __name__ == "__main__":
    principal()
