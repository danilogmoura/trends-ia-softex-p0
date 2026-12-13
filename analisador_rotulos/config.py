"""Configuração de acesso ao LLM do portal.

Único lugar do projeto que lê `os.environ` e o `.env` (AGENTS.md). A chave fica
fora do `repr` para nunca aparecer em log, traceback ou saída.
"""

import logging
import os
from dataclasses import dataclass, field

from dotenv import find_dotenv, load_dotenv

from .contrato import ErroAnalise

# Logger único do pacote (UC-006): `main` anexa o handler no stderr; os módulos de
# fluxo importam esta instância e registram nela. Fica em config porque é o módulo
# base, sem dependência interna — evita ciclo com analise.
logger = logging.getLogger("analisador_rotulos")

# Padrões documentados (UC-003): o portal pode demorar na primeira chamada,
# e três tentativas limitam o reenvio sem espera entre elas.
PADRAO_TIMEOUT_SEGUNDOS = 120
PADRAO_MAX_TENTATIVAS = 3

# Padrões documentados (UC-005): temperatura 1.0 é o padrão da API compatível com OpenAI;
# max_tokens ausente deixa o portal usar o próprio limite (None = não enviar o parâmetro).
PADRAO_TEMPERATURE = 1.0
PADRAO_MAX_TOKENS = None

# Padrão documentado (UC-008): porta interna do servidor HTTP; o portal publica o
# container numa porta pública aleatória, então nada aqui fixa a porta externa.
PADRAO_PORTA = 8080

# O LLM do portal não valida credencial; o protocolo OpenAI só exige um valor
# não vazio na SDK. Ambiente fechado usa o placeholder (mesma prática do simple-llm).
CHAVE_PLACEHOLDER = "not-needed"

# Fonte única das variáveis que `carregar_config` lê: alimenta o `.env.example`, o README
# e o teste de consistência entre eles (UC-004). Mudou aqui, mudou nos três.
VARIAVEIS_CONFIG = (
    "LLM_BASE_URL",
    "LLM_MODEL",
    "LLM_API_KEY",
    "LLM_TIMEOUT_SEGUNDOS",
    "LLM_MAX_TENTATIVAS",
    "LLM_TEMPERATURE",
    "LLM_MAX_TOKENS",
)


@dataclass
class ConfigLLM:
    """Parâmetros de acesso ao LLM; `chave` tem repr seguro por construção."""

    base_url: str
    modelo: str
    chave: str = field(repr=False)
    timeout_segundos: int = PADRAO_TIMEOUT_SEGUNDOS
    max_tentativas: int = PADRAO_MAX_TENTATIVAS
    temperature: float = PADRAO_TEMPERATURE
    max_tokens: int | None = PADRAO_MAX_TOKENS
    porta: int = PADRAO_PORTA


def _exigir(nome: str) -> str:
    valor = os.environ.get(nome, "").strip()
    if not valor:
        raise ErroAnalise("config-invalida", f"variável de ambiente obrigatória ausente: {nome}")
    return valor


def _inteiro_positivo(nome: str, padrao: int | None) -> int | None:
    """Inteiro > 0 vindo do ambiente; ausente usa o padrão (pode ser None), inválido cita a variável."""
    bruto = os.environ.get(nome, "").strip()
    if not bruto:
        return padrao
    try:
        valor = int(bruto)
    except ValueError:
        raise ErroAnalise(
            "config-invalida",
            f"{nome} deve ser um número inteiro maior que zero; valor recebido: {bruto}",
        ) from None
    if valor <= 0:
        raise ErroAnalise(
            "config-invalida", f"{nome} deve ser um número inteiro maior que zero; valor recebido: {valor}"
        )
    return valor


def _temperatura(nome: str, padrao: float) -> float:
    """Número entre 0 e 2 vindo do ambiente; ausente usa o padrão, inválido cita a variável."""
    bruto = os.environ.get(nome, "").strip()
    if not bruto:
        return padrao
    try:
        valor = float(bruto)
    except ValueError:
        raise ErroAnalise(
            "config-invalida",
            f"{nome} deve ser um número entre 0 e 2; valor recebido: {bruto}",
        ) from None
    if not 0 <= valor <= 2:
        raise ErroAnalise(
            "config-invalida", f"{nome} deve ser um número entre 0 e 2; valor recebido: {valor}"
        )
    return valor


def carregar_config() -> ConfigLLM:
    """Lê as variáveis de acesso; a variável do processo vence o `.env`."""
    # `usecwd=True`: o `.env` local é sempre o do diretório de execução.
    load_dotenv(find_dotenv(usecwd=True), override=False)
    # Os parâmetros de geração são lidos antes das URLs: um valor inválido aqui falha
    # cedo, citando a variável, sem depender do resto da config (AC UC-005: zero chamadas).
    temperature = _temperatura("LLM_TEMPERATURE", PADRAO_TEMPERATURE)
    max_tokens = _inteiro_positivo("LLM_MAX_TOKENS", PADRAO_MAX_TOKENS)
    base_url = _exigir("LLM_BASE_URL")
    if not base_url.startswith(("http://", "https://")):
        raise ErroAnalise(
            "config-invalida", "LLM_BASE_URL deve começar com http:// ou https://"
        )
    return ConfigLLM(
        base_url=base_url,
        modelo=_exigir("LLM_MODEL"),
        # Ausente/vazia → placeholder: o servidor interno não usa a chave.
        chave=os.environ.get("LLM_API_KEY", "").strip() or CHAVE_PLACEHOLDER,
        timeout_segundos=_inteiro_positivo("LLM_TIMEOUT_SEGUNDOS", PADRAO_TIMEOUT_SEGUNDOS),
        max_tentativas=_inteiro_positivo("LLM_MAX_TENTATIVAS", PADRAO_MAX_TENTATIVAS),
        temperature=temperature,
        max_tokens=max_tokens,
        # UC-008: só o servidor usa; lida aqui para manter o ambiente num único guardião.
        porta=_inteiro_positivo("PORTA", PADRAO_PORTA),
    )
