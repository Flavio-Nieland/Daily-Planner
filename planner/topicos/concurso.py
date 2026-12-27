"""Folha do Concurso — IMA, Analista de Informática, banca FURB, prova em 14/02/2027.

Os 30 temas de `esqueletos/concurso-temas.json` saíram do edital: 18 de Informática, que vale 36
das 60 questões, e 3 de cada uma das outras matérias. A última semana é revisão, sem tema novo.
"""

from datetime import date

from planner import conteudo, esqueleto, progressao, tarefa
from planner.agenda import PROVA, SIMULADOS

TOPICO = "concurso"

REVISAO = {
    date(2027, 2, 8): ("Informática: segurança, redes e sistemas", [
        ["60 min", "Releia os resumos de segurança, redes, sistemas operacionais e nuvem."],
        ["30 questões", "Só desses temas. Anote o motivo de cada erro."]]),
    date(2027, 2, 9): ("Informática: bancos, software e governança", [
        ["60 min", "Releia os resumos de bancos de dados, SQL, engenharia de software e ITIL."],
        ["30 questões", "Só desses temas. Anote o motivo de cada erro."]]),
    date(2027, 2, 10): ("Português e Raciocínio Lógico", [
        ["15 questões", "De Português: interpretação, coesão, concordância e regência."],
        ["15 questões", "De Raciocínio Lógico: dedução, porcentagem e contagem."]]),
    date(2027, 2, 11): ("Administração Pública e Legislação Ambiental", [
        ["45 min", "Releia princípios, atos administrativos, LGPD e as leis ambientais."],
        ["20 questões", "Dez de cada matéria."]]),
    date(2027, 2, 12): ("Só o que você errou", [
        ["60 min", "Refaça as questões que errou nos três simulados."],
        ["Separe", "Documento com foto, canetas e o endereço do local da prova."]]),
}

PROMPT = """Estudo para concurso, banca FURB, Analista de Informática. Tema: {titulo} ({materia}).
Recorte do edital: {recorte}
Ele já vai ter estudado esses pontos por 45 minutos. Exatamente 2 passos: 1) um resumo ou quadro
comparativo feito de memória, sem consulta, dizendo pelo nome o que comparar; 2) 20 questões reais do
tema, banca FURB e, se faltarem, outras. Nada de programar. Não use a palavra "recorte": ele não o vê."""


def caderno(dia: date, estado: dict) -> dict:
    if dia == PROVA:
        return tarefa.folha("Prova do IMA", [
            ["14h15", "Chegue uma hora antes, com documento com foto e caneta."],
            ["60 questões", "Comece por Informática, que vale 36."]], capa="Prova às 14h15")
    if dia in SIMULADOS:
        return tarefa.folha(f"Simulado {sorted(SIMULADOS).index(dia) + 1} de {len(SIMULADOS)}", [
            ["14h15 às 18h15", "60 questões, sem consulta: 36 de Informática e 6 de cada outra matéria."],
            ["Confira", "Some os acertos. Conhecimentos Gerais pede no mínimo 50%."],
            ["Anote", "Os temas que errou, para a semana seguinte."]],
            meta="4 horas, como na prova", capa="Simulado de 4 horas, 60 questões")
    if dia in REVISAO:
        titulo, passos = REVISAO[dia]
        return tarefa.folha(titulo, passos, meta="Revisão final", capa=f"Revisão · {titulo}")

    itens = esqueleto.ler("concurso-temas")
    numero = progressao.posicao(estado, TOPICO, 1, len(itens), dia)
    item = esqueleto.item(itens, numero)
    t = conteudo.obter("tarefa-concurso", numero, lambda: tarefa.gerar(PROMPT.format(**item), 60))
    return tarefa.folha(item["titulo"], [["Estude 45 min", item["recorte"]]] + t["passos"], meta=f'{item["materia"]} · {numero} de {len(itens)}',
                        capa=item["titulo"], avancar=tarefa.feito(TOPICO, dia))
