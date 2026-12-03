"""Cliente de LLM para provedores compatíveis com a API da OpenAI (Groq, Gemini, OpenRouter, Ollama...).

Os provedores ficam no .env, em ordem de preferência:
    LLM_PROVEDORES=groq,gemini
    GROQ_BASE_URL=...   GROQ_API_KEY=...   GROQ_MODEL=...
    GEMINI_BASE_URL=... GEMINI_API_KEY=... GEMINI_MODEL=...
Se um falha (cota, sobrecarga, demora, chave inválida), a mesma pergunta vai ao próximo.
"""
import logging
import os
from dataclasses import dataclass
from typing import Callable

import httpx

logger = logging.getLogger(__name__)

# Curto de propósito: se um provedor demora, é melhor tentar o próximo do que deixar o aluno esperando.
TIMEOUT_SECONDS = 30


@dataclass(frozen=True)
class Provedor:
    nome: str
    base_url: str
    api_key: str
    modelo: str


@dataclass(frozen=True)
class RespostaLLM:
    texto: str
    tokens: int
    provedor: str = ""


class TodosFalharam(Exception):
    """Nenhum provedor respondeu. A mensagem traz o erro de cada um."""


def provedores_do_ambiente() -> list[Provedor]:
    nomes = [n.strip() for n in os.environ["LLM_PROVEDORES"].split(",") if n.strip()]
    return [
        Provedor(
            nome=nome,
            base_url=os.environ[f"{nome.upper()}_BASE_URL"].rstrip("/"),
            api_key=os.environ[f"{nome.upper()}_API_KEY"],
            modelo=os.environ[f"{nome.upper()}_MODEL"],
        )
        for nome in nomes
    ]


def perguntar(provedor: Provedor, mensagens: list[dict], http: httpx.Client | None = None) -> RespostaLLM:
    """Uma chamada a /chat/completions. Devolve o texto e o total de tokens (entrada + saída)."""
    http = http or httpx.Client(timeout=TIMEOUT_SECONDS)
    resposta = http.post(
        f"{provedor.base_url}/chat/completions",
        headers={"Authorization": f"Bearer {provedor.api_key}"},
        json={"model": provedor.modelo, "messages": mensagens, "temperature": 0},
    )
    resposta.raise_for_status()
    dados = resposta.json()
    return RespostaLLM(
        texto=dados["choices"][0]["message"]["content"].strip(),
        tokens=dados["usage"]["total_tokens"],
        provedor=provedor.nome,
    )


def perguntar_com_rodizio(
    provedores: list[Provedor],
    mensagens: list[dict],
    chamar: Callable[[Provedor, list[dict]], RespostaLLM] = perguntar,
) -> RespostaLLM:
    """Tenta cada provedor na ordem e devolve a primeira resposta."""
    erros = []
    for provedor in provedores:
        try:
            return chamar(provedor, mensagens)
        except httpx.HTTPError as erro:
            # HTTPStatusError (429 cota, 503 sobrecarga, 401 chave) e falhas de rede (timeout, conexão).
            descricao = f"{provedor.nome}: {descreve(erro)}"
            logger.warning("provedor falhou, tentando o próximo (%s)", descricao)
            erros.append(descricao)
    raise TodosFalharam("; ".join(erros) or "nenhum provedor configurado")


def descreve(erro: httpx.HTTPError) -> str:
    if isinstance(erro, httpx.HTTPStatusError):
        return f"HTTP {erro.response.status_code}"
    return type(erro).__name__
