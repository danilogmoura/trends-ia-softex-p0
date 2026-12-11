"""Isolamento da suíte (UC-007): nenhum teste vê o ambiente de quem roda.

Fixture automática: antes de cada teste remove as variáveis `LLM_*` do processo e
aponta a busca de `.env` para um diretório vazio, impedindo a leitura do arquivo
local (`find_dotenv` tem `usecwd=True`). Sem isto, um `.env` ou export na máquina
do desenvolvedor mudaria o resultado dos testes — e eles passariam por sorte, não
por prova. Testes que precisam de `.env` usam `tmp_path` (padrão da suíte), nunca o
arquivo real da raiz.
"""

import pytest

from analisador_rotulos import config


@pytest.fixture(autouse=True)
def ambiente_de_teste_limpo(monkeypatch, tmp_path):
    for nome in config.VARIAVEIS_CONFIG:
        monkeypatch.delenv(nome, raising=False)
    # `find_dotenv` tem `usecwd=True`: mudar o cwd basta para nunca achar o .env local.
    monkeypatch.chdir(tmp_path)
