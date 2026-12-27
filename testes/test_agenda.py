from datetime import date, timedelta

import build
from planner.agenda import INICIO, NOMES, PROVA, SIMULADOS, topicos_do_dia

SEMANA = [INICIO + timedelta(days=n) for n in range(7)]
FIXOS = {"tempo", "dieta", "compras", "biblia", "album", "peso", "meditacao", "alongamento", "livros"}


def _dias_com(topico):
    return [d.weekday() for d in SEMANA if topico in topicos_do_dia(d)]


def test_a_rotina_comeca_numa_segunda():
    assert INICIO.weekday() == 0


def test_a_capa_abre_e_os_fixos_saem_todo_dia():
    for dia in SEMANA:
        assert topicos_do_dia(dia)[0] == "resumo"
        assert FIXOS <= set(topicos_do_dia(dia)), dia
        assert len(set(topicos_do_dia(dia))) == len(topicos_do_dia(dia))


def test_os_dias_de_cada_topico_seguem_a_rotina():
    assert _dias_com("programacao") == _dias_com("lol") == [0, 2, 4]
    assert _dias_com("engenharia") == _dias_com("ingles") == _dias_com("series") == [1, 3]
    assert _dias_com("concurso") == _dias_com("musica") == [0, 1, 2, 3, 4]
    assert _dias_com("treino") == [0, 1, 2, 4]
    assert _dias_com("corrida") == [3, 5]
    assert _dias_com("xadrez") == [3, 6]
    assert _dias_com("jogos") == [0, 2]
    assert _dias_com("fazenda") == _dias_com("comida") == [5]


def test_o_concurso_tem_simulados_a_prova_e_depois_sai():
    com = lambda d: "concurso" in topicos_do_dia(d)
    assert PROVA.weekday() == 6 and com(PROVA)
    assert all(d.weekday() == 5 and com(d) for d in SIMULADOS)
    assert not com(date(2027, 2, 13)), "a véspera é descanso"
    assert not any(com(PROVA + timedelta(days=n)) for n in range(1, 30))


def test_todo_topico_da_agenda_tem_gerador_e_nome():
    """`build.montar_topicos` pula tópico sem gerador, e a folha sumiria calada."""
    for dia in SEMANA + [PROVA]:
        for topico in topicos_do_dia(dia)[1:]:
            assert topico in build.GERADORES and topico in NOMES, topico
