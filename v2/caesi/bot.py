"""Lógica do bot, separada do terminal para poder ser testada sem digitar nada."""
import os
from dataclasses import dataclass
from functools import lru_cache

from caesi import faq
from caesi.embeddings import vetores_de_perguntas

NAO_ENCONTRADO = "Não encontrei no FAQ."


@dataclass(frozen=True)
class Resposta:
    texto: str
    tokens: int
    detalhe: str = ""  # de onde veio a resposta, para quem desenvolve


@lru_cache
def indice_faq() -> faq.IndiceFaq:
    return faq.IndiceFaq(faq.carregar(faq.caminhos_do_ambiente()), vetores_de_perguntas)


def limiar_faq() -> float:
    return float(os.getenv("LIMIAR_FAQ", faq.LIMIAR_PADRAO))


def responder(mensagem: str, indice: faq.IndiceFaq | None = None, limiar: float | None = None) -> Resposta:
    # Etapa 3: só o FAQ, sem LLM. O LLM volta na etapa 5, para o que o FAQ não cobre.
    indice = indice or indice_faq()
    limiar = limiar if limiar is not None else limiar_faq()
    encontradas = indice.mais_parecidas(mensagem, k=1)
    if not encontradas:
        return Resposta(NAO_ENCONTRADO, 0, "faq vazio")
    melhor = encontradas[0]
    detalhe = f"{melhor.entrada.id} ({melhor.similaridade:.3f})"
    if melhor.similaridade < limiar:
        return Resposta(NAO_ENCONTRADO, 0, f"mais parecida: {detalhe}, abaixo de {limiar}")
    return Resposta(faq.formatar(melhor.entrada), 0, f"faq: {detalhe}")
