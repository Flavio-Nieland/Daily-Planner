"""A folha da Corrida: o esqueleto que já existe mais o detalhe do dia.

O que se protege aqui é a regra de progressão chegando na folha — e o cache por sessão,
que é o que faz "não fez? amanhã é a mesma sessão" valer também para o conteúdo.
"""

import json
from datetime import date

import pytest

from planner import conteudo, progressao
from planner.topicos import corrida

QUINTA, SABADO = date(2027, 1, 7), date(2027, 1, 9)

DETALHE = {"aquecimento": "cinco minutos de caminhada rápida",
           "esforco": "dá para falar frases curtas, não dá para cantar",
           "tecnica": "passada curta, pé caindo embaixo do quadril",
           "porque": "constrói base aeróbica sem castigar as canelas"}


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(corrida.llm, "gerar_json", lambda *a, **k: dict(DETALHE))


def _feito(*dias):
    return {progressao.SECAO: {progressao.chave("corrida", d): True for d in dias}}


def _saida(modulo, dia, estado):
    f = modulo.caderno(dia, estado)
    return " ".join([f["abre"]["titulo"], f["abre"].get("meta", "")] + [str(x) for p in f["dados"]["passos"] for x in p])


def test_sem_marcacao_alguma_ele_esta_na_sessao_inicial():
    assert f"sessão {corrida.SESSAO_INICIAL} de 32" in _saida(corrida, QUINTA, {})


def test_marcar_avanca_a_sessao_no_dia_seguinte():
    assert f"sessão {corrida.SESSAO_INICIAL + 1} de 32" in _saida(corrida, SABADO, _feito(QUINTA))


def test_faltar_mantem_a_mesma_sessao():
    """Duas semanas sem correr: a folha tem que continuar na mesma sessão."""
    de_hoje = corrida.caderno(QUINTA, {})["dados"]
    duas_semanas_depois = corrida.caderno(date(2027, 1, 21), {})["dados"]
    assert de_hoje == duas_semanas_depois


def test_a_folha_traz_aquecimento_esforco_e_tecnica():
    blocos = _saida(corrida, QUINTA, {})
    assert DETALHE["aquecimento"] in blocos
    assert DETALHE["esforco"] in blocos
    assert DETALHE["tecnica"] in blocos


def test_o_esforco_e_descrito_em_sensacao():
    prompt = corrida.PROMPT
    assert "SENSAÇÃO" in prompt
    assert "Nunca use pace" in prompt


def test_marcar_hoje_nao_troca_a_sessao_de_hoje():
    assert corrida.caderno(QUINTA, _feito(QUINTA)) == corrida.caderno(QUINTA, {})


def test_o_titulo_e_a_instrucao_sem_o_que_se_repete():
    assert corrida._titulo("Alterne: 4 min correndo + 1 min caminhando × 4 séries (20 min total)") \
        == "4 min correndo + 1 min caminhando, 4 vezes"


def test_o_plano_nao_cobra_o_que_falta():
    assert "faltam" not in _saida(corrida, SABADO, _feito(QUINTA))


def test_conteudo_e_cacheado_por_sessao_nao_por_data(monkeypatch):
    chamadas = []
    monkeypatch.setattr(corrida.llm, "gerar_json",
                        lambda *a, **k: chamadas.append(1) or dict(DETALHE))

    corrida.caderno(QUINTA, {})
    corrida.caderno(SABADO, {})          # outro dia, mesma sessão
    assert len(chamadas) == 1, "gerou de novo a mesma sessão — o cache é por sessão"

    corrida.caderno(SABADO, _feito(QUINTA))   # sessão nova
    assert len(chamadas) == 2


def test_conteudo_gerado_fica_em_arquivo_editavel_a_mao():
    corrida.caderno(QUINTA, {})
    arquivo = conteudo.caminho("corrida", corrida.SESSAO_INICIAL)
    assert arquivo.exists()
    assert json.loads(arquivo.read_text(encoding="utf-8"))["esforco"] == DETALHE["esforco"]


def test_arquivo_corrompido_nao_derruba_a_folha():
    arquivo = conteudo.caminho("corrida", corrida.SESSAO_INICIAL)
    arquivo.parent.mkdir(parents=True, exist_ok=True)
    arquivo.write_text("{isso não é json", encoding="utf-8")
    assert DETALHE["esforco"] in _saida(corrida, QUINTA, {})


def test_o_ponteiro_nao_passa_da_ultima_sessao():
    from datetime import timedelta
    dias, dia = [], QUINTA
    while len(dias) < 40:
        if progressao.na_edicao("corrida", dia):
            dias.append(dia)
        dia += timedelta(days=1)
    assert "sessão 32 de 32" in _saida(corrida, dia, _feito(*dias))


def test_campo_alternativo_do_modelo_nao_quebra_a_folha(monkeypatch):
    """O modelo varia o nome das chaves mesmo com o schema repetido."""
    monkeypatch.setattr(corrida.llm, "gerar_json", lambda *a, **k: {
        "aquecer": "caminhada leve", "esforço": "conversar sim, cantar não",
        "técnica": "olhar no horizonte", "motivo": "base aeróbica"})
    blocos = _saida(corrida, QUINTA, {})
    assert "conversar sim, cantar não" in blocos
    assert "olhar no horizonte" in blocos

