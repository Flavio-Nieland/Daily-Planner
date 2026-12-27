"""As folhas de tarefa: passos curtos, um ponteiro por trilha e cache por sessão."""

import json
from datetime import date, timedelta

import pytest

from planner import conteudo, esqueleto, planilha_albuns, progressao, tarefa
from planner.agenda import INICIO, PROVA, SIMULADOS, topicos_do_dia
from planner.topicos import concurso, engenharia, fazenda, listas, lol, meditacao, musica, xadrez

SEG, TER, QUA, QUI, SEX, SAB, DOM = (INICIO + timedelta(days=n) for n in range(7))
SEMANA = timedelta(days=7)
RESPOSTA = {"capa": "Hoje: faça isto", "passos": [{"o_que": "20 min", "detalhe": "faça"}, {"o_que": "Teste", "detalhe": "confira"}]}


@pytest.fixture(autouse=True)
def prompts(tmp_path, monkeypatch):
    """Sem rede; devolve os prompts que o modelo receberia. As listas são as versionadas."""
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    recebidos = []
    monkeypatch.setattr(tarefa.llm, "gerar_json", lambda p, **k: recebidos.append(p) or dict(RESPOSTA))
    return recebidos


def _feito(topico, *dias):
    return {"feito": {progressao.chave(topico, d): True for d in dias}}


def test_a_tarefa_normaliza_a_resposta_e_tira_o_hoje_da_capa():
    assert tarefa.gerar("x", 45) == {"capa": "Faça isto", "passos": [["20 min", "faça"], ["Teste", "confira"]]}


def test_o_lazer_nao_mede_nada(prompts):
    tarefa.gerar("x")
    tarefa.gerar("x", 45)
    assert "sem tempo, contagem" in prompts[0] and "minutos" not in prompts[0]
    assert "cabem em 45 minutos" in prompts[1]


def test_cada_instrumento_tem_o_proprio_ponteiro():
    estado = _feito("musica", SEG, TER, QUA)
    metas = [musica.caderno(d, estado)["abre"]["meta"] for d in (QUI, SEX, QUA + SEMANA)]
    assert metas == ["Piano · 2 de 24", "Violão · 2 de 24", "Guitarra · 2 de 24"]


def test_marcacao_anterior_a_rotina_nova_nao_conta():
    assert musica.caderno(SEG, _feito("musica", SEG - SEMANA))["abre"]["meta"] == "Violão · 1 de 24"


def test_o_prompt_da_musica_leva_o_nivel_e_a_sessao_anterior(prompts):
    musica.caderno(SEG + SEMANA, _feito("musica", SEG))
    assert "intermediário" in prompts[0]
    assert esqueleto.ler("musica-violao")[0]["titulo"] in prompts[0]


def test_engenharia_alterna_automacao_e_projeto_sem_misturar():
    estado = _feito("engenharia", TER)
    assert engenharia.caderno(QUI, estado)["abre"]["meta"] == "Projeto · 1 de 20"
    assert engenharia.caderno(TER + SEMANA, estado)["abre"]["meta"] == "Automação · 2 de 20"


def test_xadrez_e_tatica_na_quinta_e_abertura_no_domingo_com_o_elo():
    quinta, domingo = xadrez.caderno(QUI, {}), xadrez.caderno(DOM, _feito("xadrez", QUI))
    assert quinta["abre"]["meta"] == "Tática · 1 de 16"
    assert domingo["abre"]["meta"] == "Abertura · 4 de 16"
    assert quinta["dados"]["elo"] and domingo["dados"]["elo"]


def test_o_lol_troca_de_foco_por_semana_e_roda_os_campeoes():
    dias = [SEG, QUA, SEX, SEG + SEMANA, QUA + SEMANA, SEX + SEMANA, QUA + 2 * SEMANA]
    assert [lol.campeao_do_dia(d)[0] for d in dias] == [
        "Aphelios", "Renekton", "Annie", "Aphelios", "Kayn", "Nautilus", "Renekton"]
    assert "foco 1 de 12" in lol.caderno(SEX)["abre"]["meta"]
    assert "foco 2 de 12" in lol.caderno(SEG + SEMANA)["abre"]["meta"]
    assert "foco 1 de 12" in lol.caderno(SEG + 12 * SEMANA)["abre"]["meta"]


def test_so_sugestao_nao_tem_botao(monkeypatch):
    monkeypatch.setattr(planilha_albuns, "enviar", lambda h: {"listas": {"jogos": ["A"], "series": ["B"]}})
    for c in (lol.caderno(SEG), listas.caderno("jogos", SEG), listas.caderno("series", TER), meditacao.caderno(SEG)):
        assert "avancar" not in c["abre"]


def test_marcar_hoje_nao_troca_a_folha_de_hoje():
    for modulo, topico, dia in ((concurso, "concurso", SEG), (engenharia, "engenharia", TER), (musica, "musica", SEG),
                                (xadrez, "xadrez", QUI), (fazenda, "fazenda", SAB)):
        assert modulo.caderno(dia, _feito(topico, dia)) == modulo.caderno(dia, {})


def test_a_mesma_sessao_e_escrita_uma_vez_so(prompts):
    concurso.caderno(SEG, {})
    concurso.caderno(TER, {})
    assert len(prompts) == 1
    concurso.caderno(TER, _feito("concurso", SEG))
    assert len(prompts) == 2


def test_concurso_mostra_os_pontos_do_edital():
    c = concurso.caderno(SEG, {})
    item = esqueleto.ler("concurso-temas")[0]
    assert c["dados"]["passos"][0] == ["Estude 45 min", item["recorte"]]
    assert c["abre"]["meta"] == "Informática · 1 de 30"


def test_a_lista_do_concurso_segue_o_peso_do_edital():
    materias = [i["materia"] for i in esqueleto.ler("concurso-temas")]
    assert len(materias) == 30 and materias.count("Informática") == 18
    assert all(materias.count(m) == 3 for m in set(materias) - {"Informática"})


def test_simulados_revisao_e_prova_sao_fixos_e_sem_botao(prompts):
    dias = sorted(SIMULADOS) + [date(2027, 2, d) for d in range(8, 13)] + [PROVA]
    for d in dias:
        assert "concurso" in topicos_do_dia(d) and "avancar" not in concurso.caderno(d, {})["abre"]
    assert concurso.caderno(date(2027, 1, 30), {})["abre"]["titulo"] == "Simulado 2 de 3"
    assert not prompts


def test_lista_mostra_o_primeiro_e_o_proximo(monkeypatch, prompts):
    monkeypatch.setattr(planilha_albuns, "enviar", lambda h: {"listas": {"jogos": ["Hades", "Celeste"]}})
    abre = listas.caderno("jogos", SEG)["abre"]
    assert (abre["titulo"], abre["meta"]) == ("Hades", "Depois: Celeste")
    listas.caderno("jogos", SEG)
    assert len(prompts) == 1, "o segundo build do dia usa o mesmo texto"
    listas.caderno("jogos", QUA)
    assert "faça | confira" in prompts[1], "a sessão seguinte não repete a anterior"


def test_terminar_um_jogo_no_meio_do_dia_troca_a_folha(monkeypatch):
    fila = ["Hades", "Celeste"]
    monkeypatch.setattr(planilha_albuns, "enviar", lambda h: {"listas": {"jogos": list(fila)}})
    listas.caderno("jogos", SEG)
    fila.pop(0)
    assert listas.caderno("jogos", SEG)["abre"]["titulo"] == "Celeste"
    guardado = json.loads(conteudo.caminho_por_data("tarefa-jogos", SEG).read_text(encoding="utf-8"))
    assert guardado["titulo"] == "Celeste"


def test_lista_vazia_avisa(monkeypatch, prompts):
    monkeypatch.setattr(planilha_albuns, "enviar", lambda h: {"listas": {"series": []}})
    c = listas.caderno("series", TER)
    assert c["abre"]["titulo"] == "A lista acabou" and "aba Séries" in c["dados"]["passos"][0][1]
    assert not prompts


def test_planilha_fora_do_ar_usa_a_ultima_copia(monkeypatch):
    monkeypatch.setattr(planilha_albuns, "enviar", lambda h: {"listas": {"jogos": ["Hades"]}})
    listas.caderno("jogos", SEG)

    def cai(h):
        raise TimeoutError
    monkeypatch.setattr(planilha_albuns, "enviar", cai)
    assert listas.caderno("jogos", QUA)["abre"]["titulo"] == "Hades"


def test_sem_planilha_e_sem_copia_a_folha_falha_alto(monkeypatch):
    monkeypatch.setattr(planilha_albuns, "enviar", lambda h: None)
    with pytest.raises(RuntimeError, match="planilha não respondeu"):
        listas.caderno("jogos", SEG)


def test_ha_uma_meditacao_para_cada_dia():
    assert len({meditacao.caderno(SEG + timedelta(days=n))["abre"]["titulo"] for n in range(7)}) == 7


def test_esqueleto_estragado_nao_e_regravado(tmp_path, monkeypatch):
    monkeypatch.setattr(esqueleto, "PASTA", tmp_path)
    (tmp_path / "x.json").write_text("[{quebrado", encoding="utf-8")
    with pytest.raises(json.JSONDecodeError):
        esqueleto.ler("x")
    assert (tmp_path / "x.json").read_text(encoding="utf-8") == "[{quebrado"
