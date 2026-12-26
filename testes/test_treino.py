"""A ficha do treino: a divisão fixa e, do dia, só exercício, séries e repetições."""

from datetime import date

import pytest

from planner import esqueleto
from planner.topicos import treino

SEGUNDA, TERCA, QUARTA, SEXTA = (date(2026, 8, d) for d in (17, 18, 19, 21))
QUINTA = date(2026, 8, 20)

DIVISAO = {"dias": [
    {"dia": g, "exercicios": [{"nome": f"exercício {i} de {g}", "series": "4", "reps": "8-12"}
                              for i in range(1, 7)]}
    for g in treino.DIVISAO.values()]}


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(esqueleto, "PASTA", tmp_path / "esqueletos")
    monkeypatch.setattr(treino.llm, "gerar_json", lambda p, **k: DIVISAO)


def test_a_divisao_segue_o_dia_da_semana():
    titulos = [treino.caderno(d)["abre"]["titulo"] for d in (SEGUNDA, TERCA, QUARTA, SEXTA)]
    assert titulos == ["Peito e tríceps", "Costas e bíceps", "Pernas", "Ombro e braços"]


def test_quinta_nao_e_dia_de_academia():
    c = treino.caderno(QUINTA)
    assert "não é dia de academia" in c["abre"]["titulo"]
    assert c["dados"] == []


def test_a_ficha_traz_seis_exercicios_com_series_e_repeticoes():
    c = treino.caderno(SEGUNDA)
    assert c["abre"]["meta"] == "6 exercícios"
    assert len(c["dados"]) == 6
    assert c["dados"][0] == ["exercício 1 de peito e tríceps", "4 séries", "8 a 12 repetições"]


def test_o_treino_nao_avanca_nem_pede_carga():
    assert "avancar" not in treino.caderno(SEGUNDA)["abre"]


def test_o_modelo_so_monta_a_divisao_uma_vez(monkeypatch):
    treino.caderno(SEGUNDA)                     # cria o esqueleto
    monkeypatch.setattr(treino.llm, "gerar_json",
                        lambda *a, **k: (_ for _ in ()).throw(AssertionError("não pode chamar")))
    assert treino.caderno(TERCA)["dados"]
