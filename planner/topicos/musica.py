"""Folha da Música — prática de um instrumento por dia, cada um com o próprio ponteiro.

Ele é intermediário nos três (2026-12-27). As listas ficam em `esqueletos/musica-<instrumento>.json`.
"""

from datetime import date

from planner import conteudo, esqueleto, progressao, tarefa

TOPICO = "musica"
DIAS = {0: "violao", 1: "piano", 2: "guitarra", 3: "piano", 4: "violao"}
NOMES = {"violao": "Violão", "piano": "Piano", "guitarra": "Guitarra"}

PROMPT = """Prática de {instrumento} de um músico intermediário: troca acordes sem parar e toca músicas
inteiras. Habilidade de hoje: {titulo}. Sessão anterior: {anterior}.
Diga acordes, notas ou andamento em bpm, coerentes com o instrumento e com o nível.
Não diga casa, corda nem dedo: é onde você erra. O último passo é sempre
usar isso dentro de uma música que ele escolher; não cite música pelo nome."""


def caderno(dia: date, estado: dict) -> dict:
    instrumento = DIAS[dia.weekday()]
    nome = NOMES[instrumento]
    itens = esqueleto.ler(f"musica-{instrumento}")
    numero = progressao.posicao(estado, TOPICO, 1, len(itens), dia,
                                {d for d, i in DIAS.items() if i == instrumento})
    titulo = esqueleto.item(itens, numero)["titulo"]
    anterior = itens[numero - 2]["titulo"] if numero > 1 else "nenhuma"
    t = conteudo.obter(f"tarefa-musica-{instrumento}", numero, lambda: tarefa.gerar(
        PROMPT.format(instrumento=nome.lower(), titulo=titulo, anterior=anterior), 45))
    return tarefa.folha(titulo, t["passos"], meta=f"{nome} · {numero} de {len(itens)}",
                        capa=f"{nome} · {titulo}", avancar=tarefa.feito(TOPICO, dia))
