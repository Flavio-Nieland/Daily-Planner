"""Folha do Inglês — falar sem travar: uma situação, as expressões e a conversa por voz.

A pronúncia se ouve na própria folha, com a voz do navegador; a conversa é no Gemini Live. A trilha
de escuta saiu em 2026-12-27: dependia da legenda do YouTube, que o GitHub Actions não consegue baixar.
"""

from datetime import date

from planner import conteudo, esqueleto, llm, progressao, tarefa

TOPICO = "ingles"
TOTAL = 40
MINUTOS_CONVERSA = {1: 40, 3: 25}        # terça tem uma hora; quinta, 45 minutos

PROMPT_FALA_ESQUELETO = """Liste 40 situações concretas de conversa em inglês que travam um
brasileiro que fala razoavelmente mas hesita, em ordem crescente de dificuldade. Situações de
trabalho e de vida social, específicas — não temas genéricos.

Responda SÓ com JSON neste formato:
{"itens": [{"titulo": "situação, ex: discordar numa reunião sem soar agressivo"}]}"""

PROMPT_FALA = """Você escreve a folha de inglês de um jornal pessoal, em português do Brasil.
A situação de hoje é: "{titulo}".

Responda SÓ com JSON neste formato:
{{
  "expressoes": [{{"frase": "a expressão em inglês", "quando": "quando usar, em português"}}],
  "exercicio": "string, 2 frases: o que dizer em voz alta agora, e como saber se saiu bem",
  "cuidado": "string, 1 frase: o que soa mal ou errado se ele traduzir do português"
}}
Entre 4 e 6 expressões. Sem markdown e sem texto fora do JSON."""


def _esqueleto() -> list[dict]:
    def gerar():
        bruto = llm.gerar_json(PROMPT_FALA_ESQUELETO)
        return [{"titulo": llm.texto(llm.campo(i, "titulo", "situacao", "situação"))}
                for i in llm.campo(bruto, "itens", "situacoes", "lista")][:TOTAL]

    return esqueleto.obter("ingles-fala", gerar)


def _fala(numero: int, titulo: str) -> dict:
    def gerar():
        bruto = llm.gerar_json(PROMPT_FALA.format(titulo=titulo))
        return {
            "expressoes": [{"frase": llm.texto(llm.campo(e, "frase", "expressao", "phrase")),
                            "quando": llm.texto(llm.campo(e, "quando", "uso", "when", padrao=""))}
                           for e in llm.campo(bruto, "expressoes", "expressões", "frases")],
            "exercicio": llm.texto(llm.campo(bruto, "exercicio", "exercício", "pratica")),
            "cuidado": llm.texto(llm.campo(bruto, "cuidado", "erro", "armadilha", padrao="")),
        }

    return conteudo.obter("ingles-fala", numero, gerar)


def caderno(dia: date, estado: dict) -> dict:
    itens = _esqueleto()
    numero = progressao.posicao(estado, TOPICO, 1, len(itens), dia)
    titulo = esqueleto.item(itens, numero)["titulo"]
    fala = _fala(numero, titulo)

    passos = [
        ["Repita", "Cinco vezes cada; toque na frase para ouvir.", [e["frase"] for e in fala["expressoes"]][:4]],
        [f"{MINUTOS_CONVERSA[dia.weekday()]} min", "Conversa por voz no Gemini Live: comece por essa situação, use as frases e siga o assunto."],
    ]
    if fala["cuidado"]:
        passos.append(["Evite", fala["cuidado"]])
    return tarefa.folha(titulo, passos, meta=f"Fala · {numero} de {len(itens)}",
                        avancar=tarefa.feito(TOPICO, dia))
