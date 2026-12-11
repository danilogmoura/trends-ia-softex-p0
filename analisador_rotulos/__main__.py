"""Ponto de entrada: `echo "<ingredientes>" | python -m analisador_rotulos`.

stdin → config → analisar → stdout (só o JSON validado). Em falha, mensagem no
stderr e código de saída 1 — sem traceback.
"""

import sys

from .analise import analisar
from .config import carregar_config
from .contrato import ErroAnalise, serializar


def main() -> int:
    try:
        texto = sys.stdin.read()
        config = carregar_config()
        resposta = analisar(texto, config)
    except ErroAnalise as erro:
        print(erro.mensagem, file=sys.stderr)
        return 1
    print(serializar(resposta))
    return 0


if __name__ == "__main__":
    sys.exit(main())
