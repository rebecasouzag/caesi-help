from caesi import faq
from caesi.bot import NAO_ENCONTRADO, responder
from tests.test_faq import entrada, vetorizar_por_palavras

INDICE = faq.IndiceFaq([entrada("trancamento", "Como faço para trancar a disciplina?")], vetorizar_por_palavras)


def test_pergunta_do_faq_sai_sem_gastar_tokens():
    resposta = responder("posso trancar?", indice=INDICE, limiar=0.9)

    assert resposta.texto == "resposta de trancamento"
    assert resposta.tokens == 0


def test_pergunta_fora_do_faq_diz_que_nao_encontrou():
    resposta = responder("onde fica o monitor?", indice=INDICE, limiar=0.9)

    assert (resposta.texto, resposta.tokens) == (NAO_ENCONTRADO, 0)
