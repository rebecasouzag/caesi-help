import datetime as dt
import textwrap

import numpy as np

from caesi import faq

PALAVRAS = ["trancar", "estagio", "calendario", "monitor"]


def vetorizar_por_palavras(textos):
    """Embedding de mentira: um eixo por palavra-chave. Basta para testar a busca sem carregar o modelo."""
    vetores = np.array([[1.0 if p in t.lower() else 0.0 for p in PALAVRAS] + [0.1] for t in textos])
    return vetores / np.linalg.norm(vetores, axis=1, keepdims=True)


def entrada(id, pergunta, **extra):
    return faq.Entrada(id=id, pergunta=pergunta, resposta=f"resposta de {id}", status=extra.pop("status", "revisado"), **extra)


def test_carregar_descarta_rascunho_e_entrada_vencida(tmp_path):
    arquivo = tmp_path / "faq.yaml"
    arquivo.write_text(textwrap.dedent("""
        - {id: ok, pergunta: p1, resposta: r1, status: revisado}
        - {id: rascunho, pergunta: p2, resposta: r2, status: rascunho}
        - {id: vencida, pergunta: p3, resposta: r3, status: revisado, valido_ate: 2026-01-01}
        - {id: confirmar, pergunta: p4, resposta: r4, status: confirmar, valido_ate: 2027-01-01}
    """), encoding="utf-8")

    ids = [e.id for e in faq.carregar([arquivo], hoje=dt.date(2026, 12, 2))]

    assert ids == ["ok", "confirmar"]


def test_indice_acha_a_entrada_tambem_pelas_variacoes():
    indice = faq.IndiceFaq([
        entrada("trancamento", "Como faço para trancar?"),
        entrada("estagio", "Quando posso fazer estágio?", variacoes=["Onde vejo o calendario do estagio?"]),
    ], vetorizar_por_palavras)

    melhor = indice.mais_parecidas("calendario do estagio", k=1)[0]

    assert melhor.entrada.id == "estagio"
    assert melhor.similaridade > 0.99


def test_revisado_sai_literal_com_a_fonte():
    texto = faq.formatar(entrada("x", "p", fontes=[{"doc": "regulamento.pdf", "trecho": "Art. 3º"}]))

    assert texto == "resposta de x\n\nFonte: regulamento.pdf, Art. 3º"


def test_confirmar_sai_com_aviso():
    assert faq.AVISO_CONFIRMAR in faq.formatar(entrada("x", "p", status="confirmar"))


def test_resposta_de_colega_sai_identificada_e_com_aviso():
    texto = faq.formatar(entrada("x", "p", status="confirmar", origem="comunidade"))

    assert texto.startswith(faq.PREFIXO_COMUNIDADE)
    assert faq.AVISO_CONFIRMAR in texto


def test_entrada_de_um_curriculo_avisa_qual():
    assert faq.formatar(entrada("x", "p", curriculo="2023")).startswith("Vale para o currículo 2023.")
