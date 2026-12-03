"""Respostas do FAQ sem LLM: acha a pergunta cadastrada mais parecida e devolve a resposta escrita pelo CA.

Regras de status (definidas pelo CA):
- rascunho: ainda não conferido, nunca é respondido;
- confirmar: sai com o aviso para confirmar com a coordenação;
- revisado: sai literalmente, sem reescrita.
Resposta de colega (origem: comunidade) sempre sai identificada como não oficial.
"""
import datetime as dt
import os
from dataclasses import dataclass, field
from pathlib import Path
from typing import Callable

import numpy as np
import yaml

# Similaridade mínima para responder pelo FAQ, medida com as perguntas de desenvolvimento (python -m caesi.calibrar_faq).
# Em 0.94: 33 de 60 perguntas do FAQ respondidas, nenhuma com a entrada errada, nenhuma pergunta fora da base respondida.
# Abaixo disso entram erros reais, como "fui desligado, consigo voltar?" -> prazo máximo (0.936).
LIMIAR_PADRAO = 0.94

AVISO_CONFIRMAR = "Atenção: confirme com a coordenação antes de seguir esta orientação."
PREFIXO_COMUNIDADE = "Segundo colegas (informação não oficial):"


@dataclass(frozen=True)
class Entrada:
    id: str
    pergunta: str
    resposta: str
    status: str
    variacoes: list[str] = field(default_factory=list)
    fontes: list[dict] = field(default_factory=list)
    curriculo: str = "todos"
    origem: str = "oficial"
    valido_ate: dt.date | None = None

    def respondivel(self, hoje: dt.date) -> bool:
        vencida = self.valido_ate is not None and self.valido_ate < hoje
        return self.status != "rascunho" and not vencida


@dataclass(frozen=True)
class Encontrada:
    entrada: Entrada
    similaridade: float


def carregar(caminhos: list[Path], hoje: dt.date | None = None) -> list[Entrada]:
    """Lê os YAMLs e já descarta o que não pode chegar ao aluno."""
    hoje = hoje or dt.date.today()
    entradas = []
    for caminho in caminhos:
        for bruta in yaml.safe_load(caminho.read_text(encoding="utf-8")) or []:
            entrada = Entrada(
                id=bruta["id"],
                pergunta=bruta["pergunta"],
                resposta=bruta["resposta"].strip(),
                status=bruta["status"],
                variacoes=bruta.get("variacoes") or [],
                fontes=bruta.get("fontes") or [],
                curriculo=str(bruta.get("curriculo", "todos")),
                origem=bruta.get("origem", "oficial"),
                valido_ate=bruta.get("valido_ate"),
            )
            if entrada.respondivel(hoje):
                entradas.append(entrada)
    return entradas


def caminhos_do_ambiente() -> list[Path]:
    return [Path(c.strip()) for c in os.environ["FAQ_ARQUIVOS"].split(",") if c.strip()]


class IndiceFaq:
    """Guarda um vetor por pergunta e por variação. A nota de uma entrada é a da sua frase mais parecida."""

    def __init__(self, entradas: list[Entrada], vetorizar: Callable[[list[str]], np.ndarray]):
        self.entradas = entradas
        self.vetorizar = vetorizar
        self.dona_da_frase = [i for i, e in enumerate(entradas) for _ in [e.pergunta, *e.variacoes]]
        frases = [frase for e in entradas for frase in [e.pergunta, *e.variacoes]]
        self.vetores = vetorizar(frases) if frases else np.zeros((0, 1))

    def mais_parecidas(self, pergunta: str, k: int = 3) -> list[Encontrada]:
        if not self.entradas:
            return []
        notas = self.vetores @ self.vetorizar([pergunta])[0]
        melhor_por_entrada: dict[int, float] = {}
        for indice, nota in zip(self.dona_da_frase, notas):
            melhor_por_entrada[indice] = max(melhor_por_entrada.get(indice, -1.0), float(nota))
        ordem = sorted(melhor_por_entrada.items(), key=lambda par: par[1], reverse=True)
        return [Encontrada(self.entradas[i], nota) for i, nota in ordem[:k]]


def formatar(entrada: Entrada) -> str:
    """Texto final: a resposta do CA, literal, com avisos e fonte montados pelo código."""
    partes = [entrada.resposta]
    if entrada.curriculo in ("2017", "2023"):
        partes.insert(0, f"Vale para o currículo {entrada.curriculo}.")
    if entrada.origem == "comunidade":
        partes.insert(0, PREFIXO_COMUNIDADE)
    if entrada.origem == "comunidade" or entrada.status == "confirmar":
        partes.append(AVISO_CONFIRMAR)
    if entrada.fontes:
        partes.append("Fonte: " + "; ".join(f"{f['doc']}, {f['trecho']}" for f in entrada.fontes))
    return "\n\n".join(partes)
