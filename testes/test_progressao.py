"""Os roteiros do protótipo de lógica, agora como teste.

Cada um deles existe porque é fácil errar no papel: são cinco regras que interagem quando
ele falta, pula dias ou muda de ideia.
"""

from datetime import date

import pytest

from planner import progressao

# quinta e sábado são os dias de corrida na agenda
QUINTA, SABADO = date(2026, 8, 20), date(2026, 8, 22)
SEXTA = date(2026, 8, 21)

INICIAL, TOTAL = 6, 32
DEPOIS = date(2027, 1, 1)          # edição posterior a todas as marcações do teste


def _feito(*dias, topico="corrida"):
    return {progressao.SECAO: {progressao.chave(topico, d): True for d in dias}}


def test_sem_nenhuma_marcacao_ele_esta_na_sessao_inicial():
    assert progressao.posicao({}, "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL


def test_faltar_nao_queima_sessao():
    """Passar dias sem marcar não avança nada — o plano espera por ele."""
    estado = {}
    for _ in range(10):
        assert progressao.posicao(estado, "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL


def test_marcar_como_feito_e_o_que_avanca():
    assert progressao.posicao(_feito(QUINTA), "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL + 1
    assert progressao.posicao(_feito(QUINTA, SABADO), "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL + 2


def test_marcar_duas_vezes_no_mesmo_dia_conta_uma():
    estado = _feito(QUINTA)
    estado[progressao.SECAO][progressao.chave("corrida", QUINTA)] = True   # de novo
    assert progressao.posicao(estado, "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL + 1


def test_marcacao_em_dia_fora_da_edicao_nao_vale():
    """Sexta não tem corrida na agenda. Se o ponteiro andar aqui, a regra está errada."""
    assert progressao.posicao(_feito(SEXTA), "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL
    assert progressao.conclusoes(_feito(SEXTA), "corrida", DEPOIS) == []


def test_o_ponteiro_nao_passa_do_total():
    estado = _feito(*[d for d in _dias_de_corrida(60)])
    assert progressao.posicao(estado, "corrida", INICIAL, TOTAL, DEPOIS) == TOTAL


def _dias_de_corrida(quantos: int) -> list[date]:
    from datetime import timedelta
    dias, dia = [], date(2026, 8, 20)
    while len(dias) < quantos:
        if progressao.na_edicao("corrida", dia):
            dias.append(dia)
        dia += timedelta(days=1)
    return dias


def test_a_marcacao_de_hoje_so_vale_a_partir_de_amanha():
    """O build roda várias vezes por dia: o clique não pode trocar a folha de hoje."""
    estado = _feito(QUINTA)
    assert progressao.posicao(estado, "corrida", INICIAL, TOTAL, QUINTA) == INICIAL
    assert progressao.posicao(estado, "corrida", INICIAL, TOTAL, SEXTA) == INICIAL + 1


def test_um_topico_nao_mexe_no_ponteiro_do_outro():
    estado = _feito(QUINTA, topico="corrida")
    estado[progressao.SECAO].update(_feito(date(2026, 8, 18), topico="livros")[progressao.SECAO])
    assert progressao.posicao(estado, "corrida", INICIAL, TOTAL, DEPOIS) == INICIAL + 1
    assert progressao.posicao(estado, "livros", 1, 12, DEPOIS) == 2


def test_lixo_no_estado_nao_derruba_a_edicao():
    estado = {progressao.SECAO: {
        "corrida:não-é-data": True,
        "sem-dois-pontos": True,
        "corrida:2026-08-20": False,      # desmarcado
        "corrida:2026-08-22": True,
    }}
    assert progressao.conclusoes(estado, "corrida", DEPOIS) == [SABADO]
