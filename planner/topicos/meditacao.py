"""Folha da Meditação — uma prática por dia da semana, fixa e sem LLM."""

from planner import tarefa

PRATICAS = {
    0: ("Contar a respiração", "10 min contando a respiração",
        [["10 min", "Sentado, olhos fechados. Conte cada expiração de 1 a 10 e recomece."],
         ["Se distrair", "Volte para o 1."]]),
    1: ("Atenção ao corpo", "10 min de atenção ao corpo",
        [["10 min", "Deitado, passe a atenção dos pés à cabeça, sem pressa."],
         ["Onde houver tensão", "Fique ali por três respirações e siga."]]),
    2: ("Só os sons", "10 min ouvindo os sons em volta",
        [["10 min", "Sentado, perceba os sons em volta, sem procurar nem dar nome."],
         ["Se distrair", "Escolha o som mais distante e volte para ele."]]),
    3: ("Expiração longa", "10 min de expiração longa",
        [["10 min", "Inspire contando 4 e solte contando 6, pelo nariz."],
         ["Se faltar ar", "Encurte para 3 e 5."]]),
    4: ("Observar os pensamentos", "10 min observando os pensamentos",
        [["10 min", "Sentado, repare em cada pensamento e deixe passar sem seguir."],
         ["Se for junto", "Diga “pensando” para si e volte para a respiração."]]),
    5: ("Gratidão", "10 min de gratidão",
        [["5 min", "Acompanhe a respiração, sem mudar o ritmo."],
         ["5 min", "Lembre três coisas boas da semana, uma de cada vez, com detalhe."]]),
    6: ("Em silêncio", "15 min em silêncio",
        [["15 min", "Sentado, sem técnica: só fique e acompanhe a respiração."],
         ["No fim", "Fique mais um minuto parado antes de levantar."]]),
}


def caderno(dia) -> dict:
    titulo, capa, passos = PRATICAS[dia.weekday()]
    return tarefa.folha(titulo, passos, capa=capa)
