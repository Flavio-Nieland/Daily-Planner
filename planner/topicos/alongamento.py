"""Folha do Alongamento — rotina fixa, sem LLM.

Ganho de amplitude vem de repetir a mesma coisa por semanas, não de rotina nova todo dia.
Por isso `get_stretching_plan()` saiu: era a única fonte do tópico e gerava sequência nova
a cada dia, o oposto do que produz resultado.

O conteúdo é a rotina aprovada em 2026-08-18, versionada em
`esqueletos/alongamento-rotina.json`.

A folha mostra só **qual é a sessão de hoje e os nomes das posições, com a dose**. As
ilustrações e o modo de fazer ficam fora de propósito: a rotina é a mesma toda semana, ele já
sabe executar, e o desenho de cada posição custava sete folhas de jornal por edição. O JSON
continua guardando ilustração, execução e erro comum — está tudo lá se um dia a folha precisar.
"""

import html
import json
import re
from datetime import date
from pathlib import Path

ROTINA = Path(__file__).resolve().parent.parent.parent / "esqueletos" / "alongamento-rotina.json"
DIAS_BLOCO_A = {0, 2, 4, 5}       # segunda, quarta, sexta e sábado — pernas
NUCLEO, BLOCO_A, BLOCO_B = 0, 1, 2


def _rotina() -> list[dict]:
    return json.loads(ROTINA.read_text(encoding="utf-8"))


def bloco_do_dia(dia: date) -> int:
    return BLOCO_A if dia.weekday() in DIAS_BLOCO_A else BLOCO_B


def _lista(titulo: str, itens: list[dict]) -> dict:
    """Nome e dose de cada posição, uma linha por posição."""
    return {"titulo": html.escape(titulo),
            "itens": [[html.escape(i["nome"]), html.escape(i["dose"])] for i in itens]}


def nome_da_sessao(dia: date) -> str:
    """Lombar + Pernas (A) nas segundas, quartas, sextas e sábados; Lombar + Quadril (B) nos outros dias."""
    return ("Lombar + Pernas (A)" if bloco_do_dia(dia) == BLOCO_A
            else "Lombar + Quadril (B)")


def caderno(dia: date) -> dict:
    rotina = _rotina()
    nucleo, bloco = rotina[NUCLEO], rotina[bloco_do_dia(dia)]
    letra = "A" if bloco_do_dia(dia) == BLOCO_A else "B"

    posicoes = len(nucleo["itens"]) + len(bloco["itens"])
    minutos = sum(int(m) for texto in (nucleo["meta"], bloco["meta"])
                  for m in re.findall(r"~(\d+)\s*min", texto))
    duracao = f" · {minutos} min" if minutos else ""

    return {"caderno": "alongamento", "dados": [
        _lista("Núcleo lombar", nucleo["itens"]),
        _lista(f'Bloco {letra} · {bloco["titulo"].split("—")[-1].strip().lower()}', bloco["itens"]),
    ], "abre": {"titulo": nome_da_sessao(dia), "meta": f"{posicoes} posições{duracao}",
                "capa": nome_da_sessao(dia)}}
