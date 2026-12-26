"""A capa: a data e uma linha por tópico, cada uma levando à folha dele."""

from datetime import date

import pytest

from planner import render
from planner.topicos import peso, resumo

DIA = date(2026, 11, 4)


def _refeicoes(*pratos):
    return {"refeicoes": [{"nome": n, "hora": h, "prato": p, "kcal": 560, "proteina_g": 30, "carbo_g": 70,
                           "gordura_g": 15, "preparo": "", "aproveita": "",
                           "itens": [{"alimento": p, "qtd": "1", "gramas": 100}]}
                          for n, h, p in pratos]}


def _dieta():
    hoje = _refeicoes(("Café da manhã", "07:00", "Cuscuz"), ("Jantar", "20:00", "Frango"))
    amanha = _refeicoes(("Café da manhã", "07:00", "Tapioca"))
    return {"id": "dieta", "nome": "Dieta", "blocos": [], "caderno": "dieta", "falhou": False,
            "dados": {"hoje": DIA.isoformat(), "meta": 2800,
                      "dias": {DIA.isoformat(): hoje, "2026-11-05": amanha}, "ciclos": []}}


def _edicao(tmp_path, estado):
    topicos = [{"id": "resumo", "nome": "Resumo", "blocos": [], "falhou": False, **resumo.caderno(DIA)},
               _dieta(),
               {"id": "peso", "nome": "Peso", "blocos": [], "falhou": False, **peso.caderno(DIA)},
               {"id": "livros", "nome": "Livros", "falhou": False, "blocos": [],
                "abre": {"titulo": "Leia até a página 15", "capa": "Policarpo &amp; Cia"}},
               {"id": "tempo", "nome": "Tempo", "falhou": True,
                "blocos": ['<div class="bloco falhou"><p>x</p></div>']}]
    alvo = tmp_path / "index.html"
    alvo.write_text(render.montar(DIA, topicos, estado=estado), encoding="utf-8")
    return alvo.as_uri()


@pytest.fixture
def pagina():
    from playwright.sync_api import sync_playwright
    with sync_playwright() as p:
        navegador = p.chromium.launch()
        pg = navegador.new_page(viewport={"width": 1366, "height": 768})
        pg.add_init_script("Date.now = () => new Date(2026, 10, 4, 6, 0).getTime()")
        yield pg
        navegador.close()


def _abrir(pagina, url, onde=""):
    pagina.goto(url + onde)
    pagina.wait_for_selector(".corpo")


def test_a_capa_tem_a_data_e_uma_linha_por_topico(tmp_path, pagina):
    _abrir(pagina, _edicao(tmp_path, {"peso": {"2026-11-01": 68.0}}))
    assert pagina.text_content(".mast") == "Quarta-feira, 4 de novembro de 2026"
    assert pagina.locator(".topicos").count() == 0
    assert pagina.locator(".b-n").all_text_contents() == ["Dieta", "Peso", "Livros", "Tempo"]
    assert pagina.locator(".b-x").all_text_contents() == [
        "07:00 · Cuscuz", "68 kg", "Policarpo & Cia", "não saiu hoje"]


def test_as_paginas_de_dentro_tem_a_fila_sem_cobranca(tmp_path, pagina):
    _abrir(pagina, _edicao(tmp_path, {}))
    pagina.click("[data-ir='peso:0']")
    assert pagina.locator(".topicos button").all_text_contents() == ["Resumo", "Dieta", "Peso", "Livros", "Tempo"]
    assert "falta" not in pagina.text_content("#palco")


def test_perto_da_meia_noite_a_capa_mostra_o_cafe_de_amanha_e_abre_nele(tmp_path, pagina):
    _abrir(pagina, _edicao(tmp_path, {}))
    pagina.evaluate("Date.now = () => new Date(2026, 10, 4, 23, 50).getTime(); desenhar()")
    assert pagina.locator(".b-x").first.text_content() == "Amanhã, 07:00 · Tapioca"
    pagina.click("[data-ir='dieta:1']")
    assert pagina.text_content(".ref h3") == "Tapioca"
    assert "fora" in pagina.get_attribute(".ldata strong", "class")


def test_a_tolerancia_de_45_minutos_segura_a_refeicao_em_andamento(tmp_path, pagina):
    _abrir(pagina, _edicao(tmp_path, {}))
    pagina.evaluate("Date.now = () => new Date(2026, 10, 4, 20, 40).getTime(); desenhar()")
    assert pagina.locator(".b-x").first.text_content() == "20:00 · Frango"
