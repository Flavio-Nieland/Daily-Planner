"""Folha do Treino — a ficha do dia: exercício, séries e repetições.

A divisão é fixa. O esqueleto dos exercícios é gerado uma vez e fica editável à mão, porque a
divisão é dele, não do modelo.
"""

import html
from datetime import date

from planner import esqueleto, llm

DIVISAO = {0: "peito e tríceps", 1: "costas e bíceps", 2: "pernas", 4: "ombro e braços"}

PROMPT = """Monte a divisão de treino de hipertrofia de um homem que treina quatro dias por semana
em academia. Para cada dia, seis exercícios na ordem de execução, com faixa de repetições.

Dias: {dias}

Responda SÓ com JSON neste formato:
{{
  "dias": [
    {{
      "dia": "string, o nome do dia como listado acima",
      "exercicios": [{{"nome": "string", "series": "string, ex: 4", "reps": "string, ex: 8-12"}}]
    }}
  ]
}}
Sem markdown e sem texto fora do JSON."""


def _esqueleto() -> dict[str, list[dict]]:
    def gerar():
        bruto = llm.gerar_json(PROMPT.format(dias=", ".join(DIVISAO.values())))
        saida = []
        for d in llm.campo(bruto, "dias", "divisao", "treinos"):
            saida.append({
                "dia": llm.texto(llm.campo(d, "dia", "nome", "grupo")),
                "exercicios": [
                    {"nome": llm.texto(llm.campo(e, "nome", "exercicio", "name")),
                     "series": llm.texto(llm.campo(e, "series", "séries", "sets", padrao="4")),
                     "reps": llm.texto(llm.campo(e, "reps", "repeticoes", "repetições", padrao="8-12"))}
                    for e in llm.campo(d, "exercicios", "exercícios", "exercises")
                ][:6],
            })
        return saida

    lista = esqueleto.obter("treino-divisao", gerar)
    return {item["dia"]: item["exercicios"] for item in lista}


def caderno(dia: date) -> dict:
    grupo = DIVISAO.get(dia.weekday())
    if not grupo:
        return {"caderno": "treino", "dados": [],
                "abre": {"titulo": "Hoje não é dia de academia", "capa": "Sem academia hoje"}}

    exercicios = _esqueleto().get(grupo, [])
    titulo = grupo[0].upper() + grupo[1:]
    return {"caderno": "treino", "dados": [
        [html.escape(e["nome"]), html.escape(f'{e["series"]} séries'),
         html.escape(f'{e["reps"].replace("-", " a ")} repetições')]
        for e in exercicios
    ], "abre": {"titulo": titulo, "meta": f"{len(exercicios)} exercícios", "capa": titulo}}
