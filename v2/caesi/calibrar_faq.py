"""Mede, sem LLM, como cada limiar de similaridade se sai nas perguntas de desenvolvimento.

Uso: python -m caesi.calibrar_faq ../eval/perguntas.yaml

Cada pergunta tem, no gabarito, a entrada do FAQ que a responde (campo faq) ou nenhuma. Para cada limiar:
- acerto: a pergunta tem entrada, a nota passou do limiar e a entrada mais parecida é a certa;
- entrada errada: a nota passou do limiar, mas a entrada mais parecida não é a do gabarito (o pior caso: resposta errada com segurança);
- fora respondida: o gabarito manda encaminhar, recusar ou conversar (a base não responde), mas a nota passou do limiar.
As demais perguntas (respondidas por documentos, catálogo ou entradas da comunidade que o gabarito não cita) são listadas
para leitura, porque a nota sozinha não diz se a entrada encontrada serve.
"""
import sys
from pathlib import Path

import yaml
from dotenv import load_dotenv

from caesi.embeddings import vetores_de_perguntas
from caesi.faq import IndiceFaq, caminhos_do_ambiente, carregar


def main(caminho_perguntas: str) -> None:
    load_dotenv()
    indice = IndiceFaq(carregar(caminhos_do_ambiente()), vetores_de_perguntas)
    ids = {e.id for e in indice.entradas}
    casos = []
    for pergunta in yaml.safe_load(Path(caminho_perguntas).read_text(encoding="utf-8")):
        melhor = indice.mais_parecidas(pergunta["pergunta"], k=1)[0]
        esperada = pergunta.get("faq") if pergunta.get("faq") in ids else None
        fora_da_base = "resposta" not in pergunta["esperado"]
        casos.append((pergunta["id"], pergunta["pergunta"], esperada, melhor.entrada.id, melhor.similaridade, fora_da_base))

    no_faq = [c for c in casos if c[2]]
    fora = [c for c in casos if not c[2] and c[5]]
    outras = [c for c in casos if not c[2] and not c[5]]
    print(f"{len(no_faq)} com entrada no FAQ, {len(fora)} fora da base, {len(outras)} respondidas por outras fontes.\n")
    print("limiar | acerto | entrada errada | fora respondida")
    for milesimos in range(850, 951, 5):
        limiar = milesimos / 1000
        acerto = sum(1 for c in no_faq if c[4] >= limiar and c[3] == c[2])
        errada = sum(1 for c in no_faq if c[4] >= limiar and c[3] != c[2])
        fora_respondida = sum(1 for c in fora if c[4] >= limiar)
        print(f"{limiar:.3f}  | {acerto:3}/{len(no_faq)} | {errada:3} | {fora_respondida:3}/{len(fora)}")

    print("\nCom entrada, mas a mais parecida é outra:")
    for c in sorted(no_faq, key=lambda c: -c[4]):
        if c[3] != c[2]:
            print(f"  {c[4]:.3f} {c[0]} '{c[1]}' -> {c[3]} (esperada {c[2]})")
    print("\nFora da base:")
    for c in sorted(fora, key=lambda c: -c[4]):
        print(f"  {c[4]:.3f} {c[0]} '{c[1]}' -> {c[3]}")
    print("\nRespondidas por outras fontes (ler: a entrada serve?):")
    for c in sorted(outras, key=lambda c: -c[4]):
        print(f"  {c[4]:.3f} {c[0]} '{c[1]}' -> {c[3]}")


if __name__ == "__main__":
    main(sys.argv[1])
