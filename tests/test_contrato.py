"""Testes de comportamento do contrato: entrada simulada → resultado esperado."""

import json

import pytest

from analisador_rotulos.contrato import (
    ErroAnalise,
    STATUS_VALIDOS,
    serializar,
    validar_resposta,
)


def _ingrediente(nome="leite", status="RESTRITO", alerta="Contém derivado de leite", **extras):
    return {"nome": nome, "status": status, "alerta": alerta, **extras}


def _aditivo(codigo="INS 300", nome="ácido ascórbico", funcao="antioxidante", **extras):
    return {"codigo": codigo, "nome": nome, "funcao": funcao, **extras}


def _resposta_valida(**alteracoes):
    dados = {
        "ingredientes": [_ingrediente()],
        "aditivos": [_aditivo()],
        "disclaimer": "Esta análise não substitui orientação médica.",
    }
    dados.update(alteracoes)
    return json.dumps(dados, ensure_ascii=False)


# ---------- Critério: JSON completo e correto → dicionário validado ----------


def test_json_valido_devolve_os_tres_campos_do_contrato():
    resultado = validar_resposta(_resposta_valida())
    assert resultado == {
        "ingredientes": [
            {"nome": "leite", "status": "RESTRITO", "alerta": "Contém derivado de leite"}
        ],
        "aditivos": [
            {"codigo": "INS 300", "nome": "ácido ascórbico", "funcao": "antioxidante"}
        ],
        "disclaimer": "Esta análise não substitui orientação médica.",
    }


def test_lista_vazia_de_ingredientes_e_aditivos_e_valida():
    corpo = _resposta_valida(ingredientes=[], aditivos=[])
    resultado = validar_resposta(corpo)
    assert resultado["ingredientes"] == []
    assert resultado["aditivos"] == []


def test_status_livre_nao_exige_alerta_preenchido():
    corpo = _resposta_valida(ingredientes=[_ingrediente(status="LIVRE", alerta="")])
    resultado = validar_resposta(corpo)
    assert resultado["ingredientes"][0]["status"] == "LIVRE"


# ---------- Critério: tabela de casos inválidos → ErroAnalise resposta-invalida ----------


CASOS_INVALIDOS = [
    pytest.param("", id="texto-vazio"),
    pytest.param("   \n ", id="so-espacos"),
    pytest.param("{ingredientes: ", id="json-malformado"),
    pytest.param('{"aditivos": [], "disclaimer": "x"}', id="campo-ausente-ingredientes"),
    pytest.param('{"ingredientes": [], "disclaimer": "x"}', id="campo-ausente-aditivos"),
    pytest.param('{"ingredientes": [], "aditivos": []}', id="campo-ausente-disclaimer"),
    pytest.param("[1, 2]", id="nao-e-objeto"),
    pytest.param('{"ingredientes": {}, "aditivos": [], "disclaimer": "x"}', id="ingredientes-nao-lista"),
    pytest.param('{"ingredientes": [], "aditivos": "nada", "disclaimer": "x"}', id="aditivos-nao-lista"),
    pytest.param(_resposta_valida(disclaimer=""), id="disclaimer-vazio"),
    pytest.param(_resposta_valida(disclaimer="   "), id="disclaimer-so-espacos"),
    pytest.param(
        _resposta_valida(ingredientes=[{"nome": "leite", "status": "RESTRITO"}]),
        id="ingrediente-sem-alerta",
    ),
    pytest.param(
        _resposta_valida(ingredientes=[{"nome": "leite", "alerta": "x"}]),
        id="ingrediente-sem-status",
    ),
    pytest.param(
        _resposta_valida(ingredientes=[_ingrediente(status="PROVAVELMENTE_SEGURO")]),
        id="status-fora-dos-tres-valores",
    ),
    pytest.param(
        _resposta_valida(ingredientes=[_ingrediente(status="restrito")]),
        id="status-minusculo-nao-aceito",
    ),
    pytest.param(
        _resposta_valida(ingredientes=[_ingrediente(status="RESTRITO", alerta="")]),
        id="alerta-vazio-em-restrito",
    ),
    pytest.param(
        _resposta_valida(ingredientes=[_ingrediente(status="INDETERMINADO", alerta="  ")]),
        id="alerta-vazio-em-indeterminado",
    ),
    pytest.param(
        _resposta_valida(aditivos=[{"codigo": "INS 300", "nome": "x"}]),
        id="aditivo-sem-funcao",
    ),
    pytest.param(
        _resposta_valida(aditivos=[{"codigo": "", "nome": "x", "funcao": "y"}]),
        id="aditivo-codigo-vazio",
    ),
]


@pytest.mark.parametrize("corpo", CASOS_INVALIDOS)
def test_caso_invalido_levanta_erro_com_categoria_resposta_invalida(corpo):
    with pytest.raises(ErroAnalise) as info:
        validar_resposta(corpo)
    assert info.value.categoria == "resposta-invalida"
    assert info.value.mensagem.strip() != ""


def test_ingrediente_que_nao_e_objeto_e_invalido():
    with pytest.raises(ErroAnalise) as info:
        validar_resposta(_resposta_valida(ingredientes=["leite"]))
    assert info.value.categoria == "resposta-invalida"


# ---------- Critério: cerca markdown aceita; prosa antes do JSON rejeitada ----------


def test_json_dentro_de_cerca_markdown_e_aceito():
    corpo = "```json\n" + _resposta_valida() + "\n```"
    resultado = validar_resposta(corpo)
    assert resultado["disclaimer"] == "Esta análise não substitui orientação médica."


def test_json_precedido_de_prosa_e_rejeitado():
    corpo = "Claro! Aqui está a análise:\n" + _resposta_valida()
    with pytest.raises(ErroAnalise) as info:
        validar_resposta(corpo)
    assert info.value.categoria == "resposta-invalida"


# ---------- Critério: chave extra não aparece no dicionário devolvido ----------


def test_chaves_extras_sao_descartadas():
    corpo = _resposta_valida(
        confianca="alta",
        ingredientes=[_ingrediente(confianca=0.9, motivo_oculto="x")],
        aditivos=[_aditivo(marca="y")],
    )
    resultado = validar_resposta(corpo)
    assert set(resultado) == {"ingredientes", "aditivos", "disclaimer"}
    assert all(set(item) == {"nome", "status", "alerta"} for item in resultado["ingredientes"])
    assert all(set(item) == {"codigo", "nome", "funcao"} for item in resultado["aditivos"])


def test_resposta_valida_nao_altera_o_texto_de_entrada():
    corpo = _resposta_valida(ingredientes=[_ingrediente(nome="soro de leite em pó")])
    resultado = validar_resposta(corpo)
    assert resultado["ingredientes"][0]["nome"] == "soro de leite em pó"


# ---------- Serialização canônica ----------


def test_serializar_preserva_acentos_e_devolve_json_parseavel():
    resultado = validar_resposta(_resposta_valida())
    texto = serializar(resultado)
    assert "á" in texto  # ensure_ascii=False: sem escapes \uXXXX
    assert json.loads(texto) == resultado


# ---------- Constante do contrato é a fonte usada também pelo prompt (UC-002) ----------


def test_constante_de_status_tem_os_tres_valores_do_contrato():
    assert STATUS_VALIDOS == ("RESTRITO", "LIVRE", "INDETERMINADO")
