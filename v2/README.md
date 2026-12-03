# Caesi Help v2

Reescrita do assistente do CAESI em etapas pequenas, só no terminal. Meta: no máximo 1 chamada de LLM por pergunta, e a maioria
sem nenhuma.

Todos os comandos rodam dentro desta pasta (`cd v2`).

```
pip install -r requirements.txt
cp .env.example .env   # preencher a chave do provedor de LLM
python -m caesi        # chat no terminal (/sair para encerrar)
pytest                 # testes, sem rede e sem gastar tokens
```

O LLM é chamado pela API compatível com a da OpenAI (`/chat/completions`). Os provedores ficam em `LLM_PROVEDORES`, no `.env`,
em ordem de preferência. Se um falha por cota, sobrecarga, demora ou chave inválida, a pergunta vai ao próximo. Cada resposta
mostra os tokens gastos e o provedor que respondeu.

Para testar o rodízio: `GROQ_API_KEY=invalida python -m caesi` (no PowerShell, `$env:GROQ_API_KEY="invalida"; python -m caesi`).

## FAQ sem LLM

A pergunta do aluno é comparada com as perguntas e variações do FAQ por embeddings locais (`multilingual-e5-small`). Se a
entrada mais parecida passa do limiar, a resposta escrita pelo CA sai literal, com avisos e fonte montados pelo código, sem
nenhuma chamada de LLM. `rascunho` nunca é respondido, `confirmar` sai com aviso e resposta de colega sai identificada.

O limiar (0,94) foi escolhido medindo, não no olho:

```
python -m caesi.calibrar_faq caminho/perguntas.yaml   # acerto, entrada errada e fora da base, por limiar
```

Nas 132 perguntas de desenvolvimento, 0,94 responde 33 das 60 que o FAQ cobre, sem nenhuma entrada errada e sem responder
nenhuma das 16 que estão fora da base. Limiares menores respondem mais, mas passam a errar com segurança.

O FAQ real, revisado pelo CA, fica fora do repositório. `exemplos/faq.yaml` permite rodar o projeto.

## Etapas

Cada etapa só termina quando o teste "funciona" passa.

| # | Etapa | Funciona quando |
|---|---|---|
| 0 | ✅ Esqueleto | `python -m caesi` devolve o texto digitado; `pytest` passa com 1 teste |
| 1 | ✅ LLM direto | a resposta aparece com "tokens: N" embaixo |
| 2 | ✅ Rodízio de provedores | com a chave do 1º inválida, a resposta vem do 2º |
| 3 | ✅ FAQ sem LLM | pergunta do FAQ sai com "tokens: 0"; fora do FAQ, "não encontrei no FAQ" |
| 4 | Busca nos documentos | `/buscar trancamento` mostra o artigo certo entre os 3 |
| 5 | Resposta com fonte | pergunta sobre trancamento cita o artigo, com 1 chamada só |
| 6 | "Não sei" | pergunta fora do curso é encaminhada, com "tokens: 0" |
| 7 | Eureca | "Quando começa o período?" responde a data, com "tokens: 0" |
| 8 | Cache | a mesma pergunta 2 vezes; a segunda sai com "tokens: 0" |
