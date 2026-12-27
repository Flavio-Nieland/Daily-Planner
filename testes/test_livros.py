"""Ritmo, retenção e o que ele escreve — o dado mais insubstituível do sistema."""

from datetime import date, timedelta

import pytest

from planner import conteudo, progressao
from planner.topicos import livros

TERCA, SEXTA, SABADO = date(2027, 1, 5), date(2027, 1, 8), date(2027, 1, 9)
TRECHO = {"onde": "ele está no meio da desilusão do protagonista.",
          "observe": "o narrador usa ironia para não julgar direto.",
          "pergunta": "O que a ironia do narrador esconde aqui?"}


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(livros.llm, "gerar_json", lambda p, **k: (
        {"sugestoes": [{"titulo": f"livro {i}", "autor": "autor", "motivo": "porque sim"}
                       for i in range(3)]} if "três próximos" in p else dict(TRECHO)))


def _feito(*dias):
    return {progressao.SECAO: {progressao.chave("livros", d): True for d in dias}}


def _saida(dia, estado):
    f = livros.caderno(dia, estado)
    return f["abre"]["titulo"] + " " + f["abre"]["meta"] + " " + " ".join(x for p in f["dados"]["passos"] for x in p)


def test_a_primeira_sessao_traz_as_primeiras_paginas():
    abre = livros.caderno(TERCA, {})["abre"]
    assert abre["titulo"] == "Leia até a página 15"
    assert livros.caderno(TERCA, {})["dados"]["passos"][0] == ["15 páginas", "Da página 1 à 15."]
    assert abre["avancar"]["rotulo"] == "Li até a página 15"
    assert abre["avancar"]["feito"] == "✓ Página 15"
    assert abre["avancar"]["chave"] == "livros:2027-01-05"


def test_ler_avanca_as_paginas():
    saida = _saida(SEXTA, _feito(TERCA))
    assert "Leia até a página 30" in saida
    assert "Da página 16 à 30." in saida


def test_marcar_hoje_nao_muda_o_trecho_de_hoje():
    assert livros.caderno(TERCA, _feito(TERCA)) == livros.caderno(TERCA, {})


def test_faltar_nao_avanca_a_leitura():
    assert "página 15" in _saida(date(2027, 1, 19), {})


def test_o_prompt_proibe_afirmar_detalhe_de_pagina():
    assert "Nunca afirme detalhe de página específica" in livros.PROMPT_TRECHO
    assert "em vez de\ninventar cena" in livros.PROMPT_TRECHO


def test_a_pergunta_aparece_sem_campo_de_resposta():
    saida = _saida(TERCA, {})
    assert TRECHO["pergunta"] in saida
    assert "<input" not in saida


def test_na_ultima_sessao_aparecem_tres_sugestoes():
    dias, dia = [], TERCA
    while len(dias) < 11:
        if progressao.na_edicao("livros", dia):
            dias.append(dia)
        dia += timedelta(days=1)
    saida = _saida(dia, _feito(*dias))
    assert "Próximo livro" in saida
    assert saida.count(", de autor") == 3


def test_antes_da_ultima_sessao_nao_ha_sugestao():
    assert "Próximo livro" not in _saida(TERCA, {})
