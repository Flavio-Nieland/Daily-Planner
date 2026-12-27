"""Folha da Engenharia — terça é automação industrial, quinta é projeto com ESP32 ou Arduino."""

from datetime import date

from planner import conteudo, esqueleto, progressao, tarefa

TOPICO = "engenharia"
TRILHAS = {1: ("automacao", "Automação"), 3: ("projeto", "Projeto")}

PROMPTS = {
    "automacao": """Estudo de automação industrial de um engenheiro de controle e automação já formado.
Tema: {titulo}. Sessão anterior: {anterior}. Um dos passos é praticar no computador, com simulador
gratuito, e o último é um resultado que dá para conferir.""",
    "projeto": """Projeto prático com ESP32 ou Arduino de um engenheiro de controle e automação já formado,
com aplicação em fazenda. Sessão de hoje: {titulo}. Sessão anterior: {anterior}. Sem o componente em
mãos, é feito no simulador Wokwi. O último passo é algo funcionando que dá para conferir.""",
}


def caderno(dia: date, estado: dict) -> dict:
    trilha, nome = TRILHAS[dia.weekday()]
    itens = esqueleto.ler(f"engenharia-{trilha}")
    numero = progressao.posicao(estado, TOPICO, 1, len(itens), dia, {dia.weekday()})
    titulo = esqueleto.item(itens, numero)["titulo"]
    anterior = itens[numero - 2]["titulo"] if numero > 1 else "nenhuma"
    t = conteudo.obter(f"tarefa-engenharia-{trilha}", numero, lambda: tarefa.gerar(
        PROMPTS[trilha].format(titulo=titulo, anterior=anterior), 105))
    return tarefa.folha(titulo, t["passos"], meta=f"{nome} · {numero} de {len(itens)}",
                        capa=titulo, avancar=tarefa.feito(TOPICO, dia))
