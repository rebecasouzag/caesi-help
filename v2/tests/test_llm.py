import httpx
import pytest

from caesi.llm import Provedor, RespostaLLM, TodosFalharam, perguntar, perguntar_com_rodizio, provedores_do_ambiente

GROQ = Provedor("groq", "https://groq/v1", "chave-groq", "modelo-groq")
GEMINI = Provedor("gemini", "https://gemini/v1", "chave-gemini", "modelo-gemini")


def erro_http(status: int) -> httpx.HTTPStatusError:
    request = httpx.Request("POST", "https://x")
    return httpx.HTTPStatusError("erro", request=request, response=httpx.Response(status, request=request))


def test_perguntar_le_o_formato_da_api_openai():
    def servidor(request: httpx.Request) -> httpx.Response:
        assert request.url == "https://groq/v1/chat/completions"
        assert request.headers["Authorization"] == "Bearer chave-groq"
        return httpx.Response(200, json={
            "choices": [{"message": {"content": " Olá! "}}],
            "usage": {"total_tokens": 17},
        })

    http = httpx.Client(transport=httpx.MockTransport(servidor))
    resultado = perguntar(GROQ, [{"role": "user", "content": "oi"}], http)

    assert resultado == RespostaLLM("Olá!", 17, "groq")


@pytest.mark.parametrize("falha", [erro_http(429), erro_http(401), erro_http(503), httpx.ReadTimeout("demorou")])
def test_rodizio_usa_o_proximo_quando_o_primeiro_falha(falha):
    def chamar(provedor, mensagens):
        if provedor is GROQ:
            raise falha
        return RespostaLLM("resposta do gemini", 7, provedor.nome)

    assert perguntar_com_rodizio([GROQ, GEMINI], [], chamar).provedor == "gemini"


def test_rodizio_nao_chama_o_segundo_se_o_primeiro_responde():
    chamados = []

    def chamar(provedor, mensagens):
        chamados.append(provedor.nome)
        return RespostaLLM("ok", 1, provedor.nome)

    perguntar_com_rodizio([GROQ, GEMINI], [], chamar)
    assert chamados == ["groq"]


def test_rodizio_avisa_quando_todos_falham():
    def chamar(provedor, mensagens):
        raise erro_http(429)

    with pytest.raises(TodosFalharam, match="groq: HTTP 429; gemini: HTTP 429"):
        perguntar_com_rodizio([GROQ, GEMINI], [], chamar)


def test_provedores_vem_do_ambiente_na_ordem_da_lista(monkeypatch):
    monkeypatch.setenv("LLM_PROVEDORES", "gemini, groq")
    for nome in ("GEMINI", "GROQ"):
        monkeypatch.setenv(f"{nome}_BASE_URL", f"https://{nome.lower()}/v1/")
        monkeypatch.setenv(f"{nome}_API_KEY", "k")
        monkeypatch.setenv(f"{nome}_MODEL", "m")

    provedores = provedores_do_ambiente()

    assert [p.nome for p in provedores] == ["gemini", "groq"]
    assert provedores[0].base_url == "https://gemini/v1"
