"""Configuração de acesso ao LLM do portal.

Único lugar do projeto que lê `os.environ` e o `.env` (AGENTS.md). A chave fica
fora do `repr` para nunca aparecer em log, traceback ou saída.
"""

import os
from dataclasses import dataclass, field

from dotenv import find_dotenv, load_dotenv

from .contrato import ErroAnalise

# Timeout fixo e generoso nesta fase: a primeira chamada do portal pode ser lenta.
# UC-003 transforma isto em parâmetro por variável de ambiente.
TIMEOUT_SEGUNDOS = 120

# O LLM do portal não valida credencial; o protocolo OpenAI só exige um valor
# não vazio na SDK. Ambiente fechado usa o placeholder (mesma prática do simple-llm).
CHAVE_PLACEHOLDER = "not-needed"


@dataclass
class ConfigLLM:
    """Parâmetros de acesso ao LLM; `chave` tem repr seguro por construção."""

    base_url: str
    modelo: str
    chave: str = field(repr=False)


def _exigir(nome: str) -> str:
    valor = os.environ.get(nome, "").strip()
    if not valor:
        raise ErroAnalise("config-invalida", f"variável de ambiente obrigatória ausente: {nome}")
    return valor


def carregar_config() -> ConfigLLM:
    """Lê as variáveis de acesso; a variável do processo vence o `.env`."""
    # `usecwd=True`: o `.env` local é sempre o do diretório de execução.
    load_dotenv(find_dotenv(usecwd=True), override=False)
    return ConfigLLM(
        base_url=_exigir("LLM_BASE_URL"),
        modelo=_exigir("LLM_MODEL"),
        # Ausente/vazia → placeholder: o servidor interno não usa a chave.
        chave=os.environ.get("LLM_API_KEY", "").strip() or CHAVE_PLACEHOLDER,
    )
