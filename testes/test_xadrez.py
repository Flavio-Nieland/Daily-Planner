"""Rotação de trilhas: cada uma com ponteiro próprio, andando independente da outra."""

from datetime import date

import pytest

from planner import conteudo, esqueleto, progressao
from planner.topicos import xadrez

TERCA, SEXTA = date(2026, 8, 18), date(2026, 8, 21)

ABERTURA = {"lances": "1.e4 e5 2.Cf3 Cc6 3.Bb5", "ideia": "pressiona o cavalo que defende o peão.",
            "erro": "trocar em c6 cedo demais"}
FUNDAMENTO = {"conceito": "oposição decide finais de rei e peão.", "regra": "tome a oposição antes de avançar",
              "erro": "empurrar o peão antes do rei"}


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(esqueleto, "PASTA", tmp_path / "esqueletos")

    def falso_json(prompt, **k):
        if "Liste 16 linhas" in prompt:
            return {"itens": [{"titulo": f"linha {i}", "cor": "brancas"} for i in range(1, 17)]}
        if "Liste 20 fundamentos" in prompt:
            return {"itens": [{"titulo": f"fundamento {i}", "tipo": "final"} for i in range(1, 21)]}
        return dict(ABERTURA) if "abertura de xadrez" in prompt else dict(FUNDAMENTO)

    monkeypatch.setattr(xadrez.llm, "gerar_json", falso_json)


def _feito(*dias):
    return {progressao.SECAO: {progressao.chave("xadrez", d): True for d in dias}}


def _saida(modulo, dia, estado):
    f = modulo.blocos(dia, estado)
    return " ".join([f["abre"]["titulo"], f["abre"].get("meta", "")] + f["blocos"])


def test_comeca_pela_abertura():
    assert xadrez.blocos(TERCA, {})["abre"]["meta"] == "Abertura · 4 de 16"


def test_marcar_passa_a_vez_para_a_outra_trilha():
    assert xadrez.blocos(SEXTA, _feito(TERCA))["abre"]["meta"].startswith("Fundamentos")


def test_marcar_hoje_nao_troca_a_trilha_de_hoje():
    assert xadrez.blocos(TERCA, _feito(TERCA)) == xadrez.blocos(TERCA, {})


def test_o_ponteiro_de_uma_trilha_nao_mexe_no_da_outra():
    """Duas sessões: abertura anda uma, fundamentos anda uma — nenhuma anda duas."""
    estado = _feito(TERCA, SEXTA)
    assert xadrez.progressao.posicao_trilha(estado, "xadrez", xadrez.ORDEM, "abertura",
                                            xadrez.INICIAIS["abertura"], 16, date(2026, 9, 1)) == 5
    assert xadrez.progressao.posicao_trilha(estado, "xadrez", xadrez.ORDEM, "fundamentos",
                                            xadrez.INICIAIS["fundamentos"], 20, date(2026, 9, 1)) == 7


def test_tatica_e_analise_sao_prescritas_no_chesscom():
    saida = _saida(xadrez, TERCA, {})
    assert "Chess.com" in saida
    assert "20 puzzles" in saida
    assert "primeiro lance em que a vantagem virou" in saida


def test_nenhuma_posicao_de_xadrez_e_inventada():
    """O prompt de fundamentos proíbe diagrama; o de abertura pede só notação da linha."""
    assert "sem diagrama" in xadrez.PROMPT_ESQUELETO["fundamentos"].lower().replace("nada que precise de diagrama", "sem diagrama")
    assert "1.e4 e5" in _saida(xadrez, TERCA, {})


def test_o_elo_fica_para_o_navegador_desenhar():
    """Desenhado lá, o registro novo entra na curva na hora (test_edicao.py)."""
    assert xadrez.blocos(TERCA, {})["blocos"][-1] == '<div class="bloco" data-vivo="elo"></div>'


def test_esqueleto_fica_editavel_a_mao():
    xadrez.blocos(TERCA, {})
    assert esqueleto.caminho("xadrez-abertura").exists()
    assert len(esqueleto.obter("xadrez-abertura", lambda: [])) == 16
