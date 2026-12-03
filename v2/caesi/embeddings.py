"""Embeddings locais com o multilingual-e5-small, sem custo de API.

O e5 foi treinado com prefixos: "query: " para perguntas e "passage: " para trechos de documento. Comparar pergunta com
pergunta (o caso do FAQ) é uma tarefa simétrica, e para ela o modelo pede "query: " dos dois lados.
"""
import os
from functools import lru_cache

import numpy as np

MODELO_PADRAO = "intfloat/multilingual-e5-small"


@lru_cache
def modelo():
    # Importação aqui dentro: carregar o torch leva alguns segundos, e só quem usa embeddings paga esse tempo.
    from sentence_transformers import SentenceTransformer

    return SentenceTransformer(os.getenv("EMBEDDING_MODEL", MODELO_PADRAO))


def vetores_de_perguntas(textos: list[str]) -> np.ndarray:
    """Um vetor por texto, normalizado: o produto escalar entre dois vetores é a similaridade de cosseno."""
    return modelo().encode([f"query: {t}" for t in textos], normalize_embeddings=True)
