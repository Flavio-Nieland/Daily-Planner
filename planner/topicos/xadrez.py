"""Folha do Xadrez — quinta é tática, domingo é partida longa com uma abertura.

Tudo se joga e se analisa no Chess.com; a folha nunca traz posição, que nenhum modelo acerta.
Ele tem cerca de 1400 nas partidas de 10 minutos e 800 nas de 3 (2026-12-27).
"""

from datetime import date

from planner import conteudo, esqueleto, progressao, tarefa

TOPICO = "xadrez"
ABERTURA_INICIAL = 4

PROMPT_TATICA = """Treino de tática de xadrez no Chess.com, de quem tem 1400 em partidas de 10 minutos e só
800 nas de 3. Tema: {titulo}. Primeiro passo: 15 puzzles do tema. Segundo: refazer os que errou.
Terceiro: 3 partidas de 3 minutos, com uma meta de uso do relógio."""

PROMPT_ABERTURA = """Domingo de xadrez no Chess.com, de quem tem 1400 em partidas de 10 minutos. Abertura do
dia: {titulo}. Primeiro passo: rever os primeiros lances e o plano dessa abertura no explorador do
Chess.com. Segundo: uma partida de 15 minutos com 10 segundos de acréscimo. Terceiro: rever a partida
sem o computador, achar o lance em que ela virou e só depois conferir na análise.
Não escreva sequência de lances."""


def caderno(dia: date, estado: dict) -> dict:
    tatica = dia.weekday() == 3
    lista, prompt, nome, inicial, minutos = (
        ("xadrez-tatica", PROMPT_TATICA, "Tática", 1, 45) if tatica
        else ("xadrez-abertura", PROMPT_ABERTURA, "Abertura", ABERTURA_INICIAL, 90))
    itens = esqueleto.ler(lista)
    numero = progressao.posicao(estado, TOPICO, inicial, len(itens), dia, {dia.weekday()})
    titulo = esqueleto.item(itens, numero)["titulo"]
    t = conteudo.obter(f"tarefa-{lista}", numero, lambda: tarefa.gerar(prompt.format(titulo=titulo), minutos))
    capa = f"15 puzzles de {titulo.lower()}" if tatica else f"Partida longa: {titulo}"
    return tarefa.folha(titulo, t["passos"], meta=f"{nome} · {numero} de {len(itens)}", capa=capa,
                        avancar=tarefa.feito(TOPICO, dia), elo=True)
