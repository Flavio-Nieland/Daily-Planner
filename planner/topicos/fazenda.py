"""Folha da Fazenda — vida no campo em nível iniciante, um assunto do currículo por sábado."""

from datetime import date

from planner import conteudo, esqueleto, progressao, tarefa

TOPICO = "fazenda"

PROMPT = """Estudo de vida no campo de um iniciante absoluto, da cidade. Assunto de hoje: {titulo}.
Os passos têm que dar para fazer em casa, no quintal ou numa visita a uma propriedade, e o último é
algo concreto: uma lista, um desenho, uma medição ou uma conversa com quem entende."""


def caderno(dia: date, estado: dict) -> dict:
    itens = esqueleto.ler("fazenda-base")
    numero = progressao.posicao(estado, TOPICO, 1, len(itens), dia)
    titulo = esqueleto.item(itens, numero)["titulo"]
    t = conteudo.obter("tarefa-fazenda", numero, lambda: tarefa.gerar(PROMPT.format(titulo=titulo), 60))
    return tarefa.folha(titulo, t["passos"], meta=f"{numero} de {len(itens)}", capa=titulo,
                        avancar=tarefa.feito(TOPICO, dia))
