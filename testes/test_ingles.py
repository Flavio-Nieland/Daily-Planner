"""Fala prescrita e escuta com gabarito real — o modelo nunca diz o que foi falado."""

from datetime import date

import pytest

from planner import conteudo, esqueleto, progressao
from planner.topicos import ingles

SEGUNDA, QUARTA = date(2026, 8, 17), date(2026, 8, 19)

FALA = {"expressoes": [{"frase": "I see it differently", "quando": "para discordar sem atrito"}],
        "exercicio": "diga em voz alta três vezes.", "cuidado": "não traduza 'com certeza'"}
ESCUTA = {"escapa": "'want to' vira 'wanna'.", "foco": "escute o ritmo antes de ler."}
LINHAS = [{"inicio": 37.0, "texto": "I've been blown away"}, {"inicio": 41.0, "texto": "by the whole thing"}]


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(esqueleto, "PASTA", tmp_path / "esqueletos")

    def falso(prompt, **k):
        if "40 situações" in prompt:
            return {"itens": [{"titulo": f"situação {i}"} for i in range(1, 21)]}
        if "20 vídeos" in prompt:
            return {"itens": [{"video": f"video{i:07d}", "titulo": f"vídeo {i}"} for i in range(1, 21)]}
        return dict(ESCUTA) if "legenda oficial do vídeo" in prompt else dict(FALA)

    monkeypatch.setattr(ingles.llm, "gerar_json", falso)
    monkeypatch.setattr(ingles, "transcricao", lambda video, inicio=0: list(LINHAS))


def _feito(*dias):
    return {progressao.SECAO: {progressao.chave("ingles", d): True for d in dias}}


def _saida(modulo, dia, estado):
    f = modulo.blocos(dia, estado)
    return " ".join([f["abre"]["titulo"], f["abre"].get("meta", "")] + f["blocos"])


def test_comeca_pela_fala_e_alterna_com_a_escuta():
    assert "Fala · 1 de 40" in _saida(ingles, SEGUNDA, {})
    assert "Escuta · 1 de 20" in _saida(ingles, QUARTA, _feito(SEGUNDA))


def test_a_fala_e_prescritora():
    saida = _saida(ingles, SEGUNDA, {})
    assert "ELSA Speak" in saida and "Gemini Live" in saida
    assert "Onde praticar" in saida


def test_a_expressao_pode_ser_ouvida_no_proprio_navegador():
    saida = _saida(ingles, SEGUNDA, {})
    assert 'data-falar="I see it differently"' in saida


def test_a_escuta_aponta_o_minuto_e_traz_o_gabarito_da_legenda():
    saida = _saida(ingles, QUARTA, _feito(SEGUNDA))
    assert "youtube.com/watch?v=" in saida and "&amp;t=37s" in saida
    assert "a partir de 0min37" in saida
    assert "I've been blown away by the whole thing" in saida


def test_o_gabarito_e_revelado_depois():
    saida = _saida(ingles, QUARTA, _feito(SEGUNDA))
    assert "<details>" in saida and "revelar o que foi dito" in saida


def test_o_modelo_nao_reescreve_a_transcricao():
    assert "Não reescreva a transcrição" in ingles.PROMPT_ESCUTA


def test_video_sem_legenda_e_pulado(monkeypatch):
    tentativas = []

    def so_o_terceiro(video, inicio=0):
        tentativas.append(video)
        return list(LINHAS) if len(tentativas) >= 3 else []

    monkeypatch.setattr(ingles, "transcricao", so_o_terceiro)
    saida = _saida(ingles, QUARTA, _feito(SEGUNDA))
    assert len(tentativas) == 3
    assert "I've been blown away" in saida


def test_sem_nenhuma_legenda_a_folha_falha_em_vez_de_inventar(monkeypatch):
    monkeypatch.setattr(ingles, "transcricao", lambda video, inicio=0: [])
    with pytest.raises(RuntimeError, match="nenhum vídeo da fila tinha legenda"):
        ingles.blocos(QUARTA, _feito(SEGUNDA))


def test_cada_trilha_tem_ponteiro_proprio():
    estado = _feito(SEGUNDA, QUARTA)
    assert progressao.posicao_trilha(estado, "ingles", ingles.ORDEM, "fala", 1, 40, date(2026, 9, 1)) == 2
    assert progressao.posicao_trilha(estado, "ingles", ingles.ORDEM, "escuta", 1, 40, date(2026, 9, 1)) == 2


def test_marcar_hoje_nao_troca_a_folha_de_hoje():
    assert ingles.blocos(SEGUNDA, _feito(SEGUNDA)) == ingles.blocos(SEGUNDA, {})
