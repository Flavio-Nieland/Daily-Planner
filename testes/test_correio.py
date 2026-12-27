"""O e-mail das 6h: só horário e atividade, e nunca o endereço no código."""

import re
from datetime import date, timedelta

import pytest

from planner import correio
from planner.agenda import INICIO, PROVA, topicos_do_dia

SEG, QUI = INICIO, INICIO + timedelta(days=3)


def _nomes(dia):
    return [n for _, n, _ in correio.atividades(dia)]


def test_segunda_e_a_grade_que_ele_aprovou():
    assert _nomes(SEG) == ["Meditação", "Bíblia", "Café", "Concurso", "Programação", "Almoço", "Álbum", "Violão", "LoL",
                           "Academia", "Alongamento", "Jantar", "Jogo", "Livro", "Compras", "Peso"]


def test_todo_topico_do_dia_aparece_e_em_ordem_de_hora():
    for n in range(60):
        dia = INICIO + timedelta(days=n)
        lista = correio.atividades(dia)
        horas = [h for h, _, _ in lista if h]
        assert horas == sorted(horas) and len(set(horas)) == len(horas), dia
        faltam = set(topicos_do_dia(dia)) - {t for _, _, t in lista} - {"resumo", "tempo", "compras"}
        assert not faltam, (dia, faltam)


def test_compras_so_no_dia_de_compra():
    assert [n for n in range(7) if "Compras" in _nomes(INICIO + timedelta(days=n))] == [0, 3, 6]


def test_simulado_prova_e_o_concurso_sai_depois():
    assert "Simulado" in _nomes(date(2027, 1, 23)) and "Simulado" not in _nomes(date(2027, 1, 16))
    assert "Prova do IMA" in _nomes(PROVA)
    assert "Concurso" not in _nomes(PROVA + timedelta(days=1))


def test_o_corpo_tem_so_hora_e_atividade():
    assunto, _, corpo = correio.do_dia(SEG)
    assert assunto == "Segunda, 28/12"
    visivel = re.sub(r"<[^>]+>", "|", corpo)
    esperado = [x for h, n, _ in correio.atividades(SEG) for x in (h, n) if x] + ["Sem hora marcada"]
    assert sorted(x for x in visivel.split("|") if x) == sorted(esperado)
    assert f"{correio.SITE}#concurso/1" in corpo


@pytest.mark.parametrize("pagina,saiu", [('"iso": "2026-12-31"', True), ('"iso": "2026-12-30"', False)])
def test_so_manda_a_lista_com_a_edicao_do_dia_no_ar(monkeypatch, pagina, saiu):
    enviados = []
    resposta = type("R", (), {"ok": True, "text": pagina})
    monkeypatch.setattr(correio.requests, "get", lambda *a, **k: resposta)
    monkeypatch.setattr(correio, "enviar", lambda *a: enviados.append(a[0]))
    monkeypatch.setattr("sys.argv", ["correio", "enviar", "--data", "2026-12-31"])
    assert correio.main() == 0
    assert enviados == ["Quinta, 31/12" if saiu else "Quinta, 31/12: o site não saiu"]
