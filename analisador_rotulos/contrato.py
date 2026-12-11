"""Contrato da resposta do LLM: validação, erro categorizado e serialização.

Único validador do projeto (AGENTS.md): nenhuma saída é exibida sem passar por
`validar_resposta`. Lógica pura — sem I/O, sem `os.environ`, sem `openai`.
"""

import json

# Fonte única dos valores de status: usada aqui e no prompt (UC-002).
STATUS_VALIDOS = ("RESTRITO", "LIVRE", "INDETERMINADO")


class ErroAnalise(Exception):
    """Erro categorizado do fluxo de análise (categoria + mensagem legível)."""

    def __init__(self, categoria: str, mensagem: str) -> None:
        super().__init__(mensagem)
        self.categoria = categoria
        self.mensagem = mensagem


def _texto_nao_vazio(valor: object) -> bool:
    return isinstance(valor, str) and valor.strip() != ""


def _validar_ingrediente(item: object, posicao: int) -> str | None:
    """Retorna o motivo do erro, ou None se o ingrediente for válido."""
    if not isinstance(item, dict):
        return f"ingrediente na posição {posicao} não é um objeto"
    for campo in ("nome", "status", "alerta"):
        if campo not in item:
            return f"ingrediente na posição {posicao} sem o campo obrigatório '{campo}'"
    if not _texto_nao_vazio(item["nome"]):
        return f"ingrediente na posição {posicao} com 'nome' vazio"
    if item["status"] not in STATUS_VALIDOS:
        return (
            f"ingrediente na posição {posicao} com status '{item['status']}' "
            f"fora de {STATUS_VALIDOS}"
        )
    # Regra da spec: alerta é obrigatório quando o status nao e LIVRE.
    if item["status"] != "LIVRE" and not _texto_nao_vazio(item["alerta"]):
        return f"ingrediente na posição {posicao} com 'alerta' vazio para o status {item['status']}"
    return None


def _validar_aditivo(item: object, posicao: int) -> str | None:
    """Retorna o motivo do erro, ou None se o aditivo for válido."""
    if not isinstance(item, dict):
        return f"aditivo na posição {posicao} não é um objeto"
    for campo in ("codigo", "nome", "funcao"):
        if campo not in item:
            return f"aditivo na posição {posicao} sem o campo obrigatório '{campo}'"
    for campo in ("codigo", "nome", "funcao"):
        if not _texto_nao_vazio(item[campo]):
            return f"aditivo na posição {posicao} com campo '{campo}' vazio"
    return None


def _verificar(corpo: str) -> tuple[str | None, dict]:
    """Confere o texto bruto contra o contrato. Retorna (motivo, dados_validos).

    Aceita cerca markdown ```json ... ```; prosa antes do JSON é rejeitada.
    """
    texto = corpo.strip()
    if texto == "":
        return "texto vazio", {}

    if texto.startswith("```"):
        inicio = texto.find("\n")
        fim = texto.rfind("```")
        if inicio == -1 or fim < inicio:
            return "cerca markdown sem fechamento", {}
        texto = texto[inicio + 1 : fim].strip()

    try:
        dados = json.loads(texto)
    except json.JSONDecodeError as erro:
        return f"JSON malformado: {erro.msg}", {}

    motivo = _motivo_invalidez(dados)
    if motivo is not None:
        return motivo, {}
    return None, dados


def _motivo_invalidez(dados: object) -> str | None:
    """Confere o objeto já decodificado contra o contrato. Retorna o motivo, ou None se ok."""
    if not isinstance(dados, dict):
        return "resposta não é um objeto JSON"
    for campo in ("ingredientes", "aditivos", "disclaimer"):
        if campo not in dados:
            return f"campo obrigatório '{campo}' ausente"
    if not isinstance(dados["ingredientes"], list):
        return "'ingredientes' não é uma lista"
    if not isinstance(dados["aditivos"], list):
        return "'aditivos' não é uma lista"
    if not _texto_nao_vazio(dados["disclaimer"]):
        return "'disclaimer' vazio"

    for indice, item in enumerate(dados["ingredientes"]):
        motivo = _validar_ingrediente(item, indice)
        if motivo is not None:
            return motivo
    for indice, item in enumerate(dados["aditivos"]):
        motivo = _validar_aditivo(item, indice)
        if motivo is not None:
            return motivo
    return None


def validar_resposta(corpo: str) -> dict:
    """Valida o texto bruto do LLM e devolve um dicionário novo só com os campos do contrato.

    Campos extras são descartados. Resposta fora do contrato levanta
    `ErroAnalise` com categoria ``resposta-invalida`` e o motivo.
    """
    motivo, dados = _verificar(corpo)
    if motivo is not None:
        raise ErroAnalise("resposta-invalida", motivo)

    # Reconstrói apenas os campos do contrato — nada não validado passa adiante.
    return {
        "ingredientes": [
            {"nome": item["nome"], "status": item["status"], "alerta": item["alerta"]}
            for item in dados["ingredientes"]
        ],
        "aditivos": [
            {"codigo": item["codigo"], "nome": item["nome"], "funcao": item["funcao"]}
            for item in dados["aditivos"]
        ],
        "disclaimer": dados["disclaimer"],
    }


def serializar(resposta: dict) -> str:
    """Serialização canônica usada por todo consumidor (CLI e HTTP não divergem)."""
    return json.dumps(resposta, ensure_ascii=False)
