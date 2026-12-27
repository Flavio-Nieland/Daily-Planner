"""A folha de tarefa: dois a quatro passos curtos.

Regra dele (2026-12-27): o jornal se lê em cinco minutos; a tarefa que ele sugere é que demora.
O conteúdo longo de estudo fica fora do site.
"""

import re

from planner import llm, progressao

REGRA = """
Você escreve uma folha de jornal que ele lê em 20 segundos de manhã; a tarefa ele faz depois, fora do jornal.
Escreva de 2 a 3 passos. {estilo}
Não explique a matéria, não motive, não cumprimente. Não cite link, vídeo, livro, número de artigo de lei nem recurso de que não tenha certeza.

Responda SÓ com JSON neste formato:
{{"capa": "a tarefa do dia em até 60 caracteres, para a lista da capa",
 "passos": [{{"o_que": "1 a 3 palavras: um verbo ou uma quantidade, ex: 20 questões, Implemente, 10 min", "detalhe": "1 frase, até 110 caracteres"}}]}}
Sem markdown e sem texto fora do JSON."""


MEDIDA = "Cada um é uma ordem direta e verificável, com quantidade ou tempo. Somados, cabem em {} minutos."
LAZER = ("É lazer, não estudo: cada um é um convite simples, sem tempo, contagem, anotação nem comparação. "
         "No exemplo do formato, troque a quantidade por um verbo.")


def gerar(contexto: str, minutos: int | None = None) -> dict:
    """Sem `minutos`, a tarefa é de lazer e não mede nada."""
    estilo = MEDIDA.format(minutos) if minutos else LAZER
    bruto = llm.gerar_json(contexto + "\n" + REGRA.format(estilo=estilo))
    passos = [[llm.texto(llm.campo(p, "o_que", "oque", "titulo", "passo")),
               llm.texto(llm.campo(p, "detalhe", "descricao", "texto"))]
              for p in llm.campo(bruto, "passos", "tarefas", "itens")][:4]
    capa = re.sub(r"^hoje\s*[:,]\s*", "", llm.texto(llm.campo(bruto, "capa", "titulo")), flags=re.IGNORECASE)
    return {"capa": capa[:1].upper() + capa[1:], "passos": passos}


def folha(titulo: str, passos: list, meta: str = "", capa: str = "", avancar: dict | None = None,
          elo: bool = False) -> dict:
    """Cada passo é [o que, detalhe] ou [o que, detalhe, frases em inglês para ouvir]."""
    abre = {"titulo": titulo, "capa": capa or titulo}
    if meta:
        abre["meta"] = meta
    if avancar:
        abre["avancar"] = avancar
    return {"caderno": "tarefa", "dados": {"passos": passos, "elo": elo}, "abre": abre}


def feito(topico: str, dia) -> dict:
    return {"secao": progressao.SECAO, "chave": progressao.chave(topico, dia), "valor": True}
