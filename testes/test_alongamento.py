"""Rotina fixa: a mesma sequência todo dia, sem LLM e sem sortear nada."""

from datetime import date

import pytest

from planner.topicos import alongamento

SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA = (date(2026, 8, d) for d in (17, 18, 19, 20, 21))
SABADO, DOMINGO = date(2026, 8, 22), date(2026, 8, 23)


def test_pernas_na_segunda_quarta_e_sexta_quadril_na_terca_e_quinta():
    assert [alongamento.bloco_do_dia(d) for d in (SEGUNDA, QUARTA, SEXTA, SABADO)] == [alongamento.BLOCO_A] * 4
    assert [alongamento.bloco_do_dia(d) for d in (TERCA, QUINTA, DOMINGO)] == [alongamento.BLOCO_B] * 3


def _nomes(dia):
    return [nome for lista in alongamento.caderno(dia)["dados"] for nome, _ in lista["itens"]]


def test_o_nucleo_lombar_aparece_todos_os_dias():
    for dia in (SEGUNDA, TERCA, QUARTA, QUINTA, SEXTA):
        nucleo = alongamento.caderno(dia)["dados"][0]
        assert nucleo["titulo"] == "Núcleo lombar"
        assert "Respiração 90/90 com pernas apoiadas" in [n for n, _ in nucleo["itens"]]


def test_a_rotina_e_identica_de_uma_semana_para_a_outra():
    """Se isto mudar, o tópico voltou a gerar rotina nova — o defeito que o v2 conserta."""
    assert alongamento.caderno(SEGUNDA) == alongamento.caderno(date(2026, 8, 24))


def test_a_folha_traz_so_nomes_e_dose():
    """As ilustrações custavam sete folhas por edição — a folha traz o nome e a dose."""
    saida = str(alongamento.caderno(SEGUNDA))
    assert len(alongamento.caderno(SEGUNDA)["dados"]) == 2        # núcleo e bloco do dia
    assert "<svg" not in saida
    assert "120s" in saida                    # a dose fica: é o que se executa
    assert "Erro comum" not in saida


def test_o_nome_da_sessao_diz_qual_e_o_bloco():
    assert alongamento.nome_da_sessao(SEGUNDA) == "Lombar + Pernas (A)"
    assert alongamento.nome_da_sessao(TERCA) == "Lombar + Quadril (B)"
    assert alongamento.caderno(TERCA)["abre"]["titulo"] == "Lombar + Quadril (B)"


def test_a_execucao_continua_guardada_no_json_versionado():
    """A folha não mostra mais, mas o dado não se perdeu."""
    rotina = alongamento._rotina()
    primeira = rotina[alongamento.NUCLEO]["itens"][0]
    assert primeira["svg"].startswith("<svg")
    assert primeira["como"] and primeira["erro"]


def test_os_dois_alvos_travados_continuam_na_rotina():
    assert "Isquiotibial deitado com faixa" in _nomes(SEGUNDA)
    assert any("Flexor de quadril meio-ajoelhado" in n for n in _nomes(TERCA))


def test_nenhuma_chamada_de_modelo_neste_topico(monkeypatch):
    from planner import llm

    def explode(*a, **k):
        raise AssertionError("este tópico não pode chamar LLM")

    monkeypatch.setattr(llm, "gerar_json", explode)
    monkeypatch.setattr(llm, "_chamar", explode)
    assert alongamento.caderno(SEGUNDA)
