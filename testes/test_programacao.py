"""O esqueleto é grafo: a próxima aula é o próximo tópico com pré-requisitos concluídos."""

from datetime import date

import pytest

from planner import conteudo, esqueleto
from planner.topicos import programacao

SEGUNDA, SEXTA = date(2027, 1, 4), date(2027, 1, 8)

GRAFO = [
    {"titulo": "arrays", "depende": []},
    {"titulo": "árvore binária de busca", "depende": ["arrays"]},
    {"titulo": "AVL", "depende": ["árvore binária de busca"]},
    {"titulo": "B-tree", "depende": ["AVL"]},
    {"titulo": "hash", "depende": ["arrays"]},
]
TAREFA = {"capa": "Implemente a inserção", "passos": [{"o_que": "Implemente", "detalhe": "escreva a inserção."}]}


@pytest.fixture(autouse=True)
def sem_rede(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(esqueleto, "PASTA", tmp_path / "esqueletos")
    monkeypatch.setattr(programacao.llm, "gerar_json", lambda p, **k: (
        {"itens": GRAFO} if "currículo de 40 tópicos" in p else dict(TAREFA)))


def _concluido(*titulos, dia=SEGUNDA):
    return {programacao.SECAO: {f"cc:{t}": {"dia": dia.isoformat(), "veredito": "concluido"}
                                for t in titulos}}


def _saida(modulo, dia, estado):
    f = modulo.caderno(dia, estado)
    return " ".join([f["abre"]["titulo"], f["abre"].get("meta", "")] + [str(x) for p in f["dados"]["passos"] for x in p])


def test_comeca_pelo_topico_sem_pre_requisito():
    assert programacao.caderno(SEGUNDA, {})["abre"]["titulo"] == "arrays"


def test_concluir_libera_quem_dependia():
    assert programacao.caderno(SEXTA, _concluido("arrays"))["abre"]["titulo"] == "árvore binária de busca"


def test_topico_com_pre_requisito_pendente_nao_e_proposto():
    fila = programacao.liberados(GRAFO, {"arrays"})
    titulos = [i["titulo"] for i in fila]
    assert "árvore binária de busca" in titulos and "hash" in titulos
    assert "AVL" not in titulos and "B-tree" not in titulos


def test_a_ordem_pode_variar_sem_quebrar_dependencia():
    """Fazer hash antes da árvore é permitido; B-tree antes de AVL, não."""
    fila = [i["titulo"] for i in programacao.liberados(GRAFO, {"arrays", "hash"})]
    assert fila == ["árvore binária de busca"]


def test_avancar_conclui_o_topico_e_so_amanha():
    avancar = programacao.caderno(SEGUNDA, {})["abre"]["avancar"]
    assert (avancar["secao"], avancar["chave"]) == ("dominio", "cc:arrays")
    assert avancar["valor"] == {"dia": "2027-01-04", "veredito": "concluido"}
    assert programacao.caderno(SEGUNDA, _concluido("arrays")) == programacao.caderno(SEGUNDA, {})


def test_a_folha_traz_os_passos_e_a_capa():
    c = programacao.caderno(SEGUNDA, {})
    assert c["dados"]["passos"] == [["Implemente", "escreva a inserção."]]
    assert c["abre"]["capa"] == "Implemente a inserção"


def test_ciclo_no_grafo_nao_trava_o_build_e_a_folha_diz_o_que_falta(monkeypatch):
    """O modelo pode gerar dependência circular. A folha precisa dizer isso, não quebrar."""
    monkeypatch.setattr(programacao.llm, "gerar_json", lambda p, **k: (
        {"itens": [{"titulo": "A", "depende": ["B"]}, {"titulo": "B", "depende": ["A"]}]}
        if "currículo" in p else dict(TAREFA)))
    saida = _saida(programacao, SEGUNDA, {})
    assert "Nenhum tópico liberado" in saida
    assert "Falta concluir" in saida


def test_pre_requisito_com_nome_inexistente_e_ignorado(monkeypatch):
    """Se o modelo inventa um nome fora do currículo, travar tudo seria pior que ignorar."""
    monkeypatch.setattr(programacao.llm, "gerar_json", lambda p, **k: (
        {"itens": [{"titulo": "AVL", "depende": ["conceito que não está no currículo"]}]}
        if "currículo" in p else dict(TAREFA)))
    assert programacao.caderno(SEGUNDA, {})["abre"]["titulo"] == "AVL"


def test_curriculo_concluido():
    estado = _concluido(*[i["titulo"] for i in GRAFO])
    assert programacao.caderno(SEXTA, estado)["abre"]["titulo"] == "Currículo concluído"


def test_conclusao_em_dia_sem_programacao_na_agenda_nao_vale():
    """Quinta não tem Programação. O build descarta."""
    assert programacao.concluidos(_concluido("arrays", dia=date(2027, 1, 7)), SEXTA) == set()


def test_a_tarefa_e_cacheada_pela_posicao_no_esqueleto(monkeypatch):
    chamadas = []
    monkeypatch.setattr(programacao.llm, "gerar_json", lambda p, **k: (
        {"itens": GRAFO} if "currículo" in p else (chamadas.append(1) or dict(TAREFA))))
    programacao.caderno(SEGUNDA, {})
    programacao.caderno(SEXTA, {})
    assert len(chamadas) == 1, "regerou a mesma tarefa em outro dia"
