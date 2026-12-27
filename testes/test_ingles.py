"""Inglês: a situação da vez, as frases para ouvir e a conversa por voz."""

from datetime import date

import pytest

from planner import conteudo, esqueleto, progressao
from planner.topicos import ingles

TERCA, QUINTA = date(2027, 1, 5), date(2027, 1, 7)
FALA = {"expressoes": [{"frase": f"I see it differently {n}", "quando": "para discordar"} for n in range(6)],
        "exercicio": "diga em voz alta três vezes.", "cuidado": "não traduza 'com certeza'"}


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(esqueleto, "PASTA", tmp_path / "esqueletos")
    monkeypatch.setattr(ingles.llm, "gerar_json", lambda p, **k: (
        {"itens": [{"titulo": f"situação {i}"} for i in range(1, 41)]} if "40 situações" in p else dict(FALA)))


def _feito(*dias):
    return {progressao.SECAO: {progressao.chave("ingles", d): True for d in dias}}


def test_avanca_por_conclusao():
    assert ingles.caderno(TERCA, {})["abre"]["meta"] == "Fala · 1 de 40"
    assert ingles.caderno(QUINTA, {})["abre"]["meta"] == "Fala · 1 de 40"
    assert ingles.caderno(QUINTA, _feito(TERCA))["abre"]["meta"] == "Fala · 2 de 40"


def test_no_maximo_quatro_frases_para_ouvir():
    assert ingles.caderno(TERCA, {})["dados"]["passos"][0][2] == [f"I see it differently {n}" for n in range(4)]


def test_a_conversa_cabe_no_tempo_do_dia():
    assert ingles.caderno(TERCA, {})["dados"]["passos"][1][0] == "40 min"
    assert ingles.caderno(QUINTA, {})["dados"]["passos"][1][0] == "25 min"


def test_marcar_hoje_nao_troca_a_folha_de_hoje():
    assert ingles.caderno(TERCA, _feito(TERCA)) == ingles.caderno(TERCA, {})
