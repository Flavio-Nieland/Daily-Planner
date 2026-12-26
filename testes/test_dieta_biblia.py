"""Bíblia determinística por data. A Dieta saiu para test_dieta.py em 2026-11-03."""

import json
from datetime import date

from planner.topicos import biblia

HOJE = date(2026, 8, 19)

def test_o_mesmo_dia_cai_sempre_no_mesmo_salmo():
    assert biblia._numero_do_dia(HOJE) == biblia._numero_do_dia(date(2026, 8, 19))
    assert 1 <= biblia._numero_do_dia(HOJE) <= 150


def test_dias_diferentes_caem_em_salmos_diferentes():
    salmos = {biblia._numero_do_dia(date(2026, 8, d)) for d in range(1, 29)}
    assert len(salmos) > 20


def test_a_folha_traz_o_salmo_e_a_reflexao(monkeypatch):
    monkeypatch.setattr(biblia, "_numero_do_dia", lambda dia: 62)
    monkeypatch.setattr(biblia.llm, "gerar_json",
                        lambda p, **k: {"reflexao": "uma reflexão curta", "versiculo": "Salmo 62:2"})
    folha = biblia.blocos(HOJE)
    assert folha["abre"]["titulo"] == "Salmo 62"
    saida = "".join(folha["blocos"])
    assert "Só ele é minha rocha" in saida
    assert "uma reflexão curta" in saida
    assert "Salmo 62:2" in saida
    assert "Bíblia Livre" in saida


def test_os_150_salmos_estao_no_repo():
    salmos = json.loads(biblia.SALMOS.read_text(encoding="utf-8"))
    assert set(salmos) == {str(n) for n in range(1, 151)}
    assert all(v.strip() for versos in salmos.values() for v in versos)
