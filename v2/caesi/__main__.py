"""Chat no terminal. Uso: python -m caesi (dentro da pasta v2). Para sair: /sair ou Ctrl+C."""
import logging

from dotenv import load_dotenv

from caesi.bot import indice_faq, responder
from caesi.llm import TodosFalharam


def main() -> None:
    load_dotenv()
    # Mostra no terminal quando um provedor falha e o rodízio passa para o próximo.
    logging.basicConfig(level=logging.WARNING, format="[%(levelname)s] %(message)s")
    print("Carregando o FAQ...")
    indice_faq()
    print("Caesi Help v2. Digite sua pergunta (/sair para encerrar).")
    while True:
        try:
            mensagem = input("> ").strip()
        except (EOFError, KeyboardInterrupt):
            print()
            break
        if mensagem == "/sair":
            break
        if not mensagem:
            continue
        try:
            resposta = responder(mensagem)
        except TodosFalharam as erro:
            print(f"Nenhum provedor de LLM respondeu ({erro}). Tente de novo em instantes.")
            continue
        print(resposta.texto)
        print(f"tokens: {resposta.tokens}" + (f" · {resposta.detalhe}" if resposta.detalhe else ""))


if __name__ == "__main__":
    main()
