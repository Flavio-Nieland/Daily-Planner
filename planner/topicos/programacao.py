"""Folha de Programação — fundamentos de CC, num grafo de pré-requisitos.

Aqui o esqueleto **não é uma lista, é um grafo**: BST antes de AVL antes de B-tree. Sem
isso a aula do dia cai no vácuo. O ponteiro deixa de ser "próximo da fila" e passa a ser
**próximo tópico cujos pré-requisitos estão todos concluídos** — o que permite ordem
diferente sem quebrar dependência.

Descartado o `get_programming_plan()`, que sorteava tema por dia (RAG numa terça, Docker na
sexta): amplitude sem acúmulo era exatamente o problema.
"""

from datetime import date

from planner import conteudo, esqueleto, llm, progressao, tarefa

TOPICO = "programacao"
SECAO = "dominio"
TOTAL = 40

PROMPT_ESQUELETO = """Monte um currículo de 40 tópicos de fundamentos de ciência da computação:
algoritmos, estruturas de dados, concorrência, redes e sistemas operacionais. Conhecimento que
não expira. Não inclua ferramentas, frameworks nem nada de nuvem.

Cada tópico declara de quais outros ele depende, pelo nome exato. Os primeiros não dependem de
nada. Respeite dependências reais: árvore binária de busca antes de AVL, AVL antes de B-tree.

Responda SÓ com JSON neste formato:
{"itens": [{"titulo": "nome do tópico", "depende": ["nome exato de outro tópico"]}]}"""

PROMPT = """Estudo de fundamentos de computação. Tema: {titulo}.
{contexto}
Um dos passos é implementar algo do zero em Python, sem biblioteca, e o último é testar o que fez."""


def _esqueleto() -> list[dict]:
    def gerar():
        bruto = llm.gerar_json(PROMPT_ESQUELETO)
        itens = []
        for i in llm.campo(bruto, "itens", "topicos", "tópicos", "lista"):
            depende = llm.campo(i, "depende", "prerequisitos", "pre_requisitos", "depends", padrao=[])
            if isinstance(depende, str):
                depende = [x.strip() for x in depende.split(",") if x.strip()]
            itens.append({"titulo": llm.texto(llm.campo(i, "titulo", "topico", "nome")),
                          "depende": [llm.texto(x) for x in depende]})
        return itens[:TOTAL]

    return esqueleto.obter("programacao-grafo", gerar)


def concluidos(estado: dict, dia: date) -> set[str]:
    """Os títulos concluídos antes de hoje, marcados em dia com Programação na agenda."""
    feitos = set()
    for chave, registro in progressao.decisoes(estado, SECAO, TOPICO, dia).items():
        if chave.startswith("cc:") and registro["veredito"] == "concluido":
            feitos.add(chave[3:])
    return feitos


def liberados(itens: list[dict], feitos: set[str]) -> list[dict]:
    """Tópicos cujos pré-requisitos estão todos concluídos — a fronteira do grafo."""
    conhecidos = {i["titulo"] for i in itens}
    return [i for i in itens
            if i["titulo"] not in feitos
            and all(d in feitos for d in i["depende"] if d in conhecidos)]


def _tarefa(titulo: str, feitos: set[str]) -> dict:
    contexto = (f"Ele já concluiu: {', '.join(sorted(feitos)[:12])}. Apoie-se nisso."
                if feitos else "É o primeiro tema dele.")
    # a chave do cache é a posição do tópico no esqueleto, então a tarefa é estável
    return conteudo.obter("tarefa-programacao", _posicao_no_esqueleto(titulo), lambda: tarefa.gerar(
        PROMPT.format(titulo=titulo, contexto=contexto), 105))


def _posicao_no_esqueleto(titulo: str) -> int:
    for n, item in enumerate(_esqueleto(), start=1):
        if item["titulo"] == titulo:
            return n
    return 1


def caderno(dia: date, estado: dict) -> dict:
    itens = _esqueleto()
    feitos = concluidos(estado, dia)
    fila = liberados(itens, feitos)

    if not fila:
        pendentes = [i for i in itens if i["titulo"] not in feitos]
        if not pendentes:
            return tarefa.folha("Currículo concluído", [], meta=f"{len(itens)} de {len(itens)}")
        faltando = sorted({d for i in pendentes for d in i["depende"] if d not in feitos})
        return tarefa.folha("Nenhum tópico liberado", [["Falta concluir", ", ".join(faltando[:6])]])

    titulo = fila[0]["titulo"]
    t = _tarefa(titulo, feitos)
    return tarefa.folha(titulo, t["passos"], meta=f"{len(feitos) + 1} de {len(itens)}", capa=t["capa"],
                        avancar={"secao": SECAO, "chave": f"cc:{titulo}",
                                 "valor": {"dia": dia.isoformat(), "veredito": "concluido"}})
