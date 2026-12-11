"""Ponto de entrada: `echo "<ingredientes>" | python -m analisador_rotulos`.

stdin → config → analisar → stdout (só o JSON validado). Em falha, mensagem no
stderr e código de saída 1 — sem traceback. Os logs de execução (UC-006) vão para
o stderr; o stdout continua reservado ao JSON.
"""

import logging
import sys

from .analise import analisar
from .config import carregar_config
from .contrato import ErroAnalise, serializar


def main() -> int:
    # Nível INFO no stderr (UC-006): os logs nunca vão para o stdout, reservado ao JSON.
    logger = logging.getLogger("analisador_rotulos")
    logger.setLevel(logging.INFO)
    registro = logging.StreamHandler(sys.stderr)
    logger.addHandler(registro)
    try:
        texto = sys.stdin.read()
        config = carregar_config()
        resposta = analisar(texto, config)
    except ErroAnalise as erro:
        print(erro.mensagem, file=sys.stderr)
        return 1
    finally:
        logger.removeHandler(registro)
    print(serializar(resposta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
