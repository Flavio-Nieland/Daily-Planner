"""As regras de progressão — porte do módulo PROGRESSAO do protótipo de lógica.

A regra central: **a sessão avança por conclusão, não por data**. Faltar não queima
sessão, o plano espera. Daí decorrem as outras:

- não fez? amanhã é a mesma sessão, com o mesmo conteúdo (a geração é cacheada por
  sessão, nunca por data);
- marcar duas vezes no mesmo dia conta uma só, porque a chave da conclusão é o dia;
- marcar um tópico que não está na edição daquele dia não avança nada;
- a marcação de hoje só vale a partir de amanhã: o build roda várias vezes por dia e o clique
  não pode trocar a folha que ele está lendo.

O ponteiro não é armazenado: é **derivado** das conclusões. O navegador só registra que
o dia foi feito — quem decide em que sessão ele está é o build, olhando a agenda.
"""

from datetime import date

from planner.agenda import topicos_do_dia

SECAO = "feito"


def chave(topico: str, dia: date) -> str:
    return f"{topico}:{dia.isoformat()}"


def na_edicao(topico: str, dia: date) -> bool:
    return topico in topicos_do_dia(dia)


def conclusoes(estado: dict, topico: str, antes_de: date) -> list[date]:
    """Os dias anteriores à edição em que ele marcou o tópico — só os que valem.

    Uma marcação num dia em que o tópico não estava na edição é descartada aqui: o
    navegador pode mandar qualquer coisa, o build é quem confere.
    """
    registros = (estado.get(SECAO) or {})
    dias = []
    for k, valor in registros.items():
        if not valor or ":" not in k:
            continue
        nome, _, quando = k.partition(":")
        if nome != topico:
            continue
        try:
            dia = date.fromisoformat(quando)
        except ValueError:
            continue
        if dia < antes_de and na_edicao(topico, dia):
            dias.append(dia)
    return sorted(dias)


def posicao(estado: dict, topico: str, inicial: int, total: int, antes_de: date) -> int:
    """A sessão da vez: a seguinte à última marcada como feita, sem passar do total."""
    return min(inicial + len(conclusoes(estado, topico, antes_de)), total)


# ---- trilhas: cada uma com ponteiro próprio, andando independente da outra ----

def trilha_da_vez(estado: dict, topico: str, ordem: list[str], antes_de: date) -> str:
    """A trilha que aparece hoje. A rotação anda a cada conclusão do tópico."""
    return ordem[len(conclusoes(estado, topico, antes_de)) % len(ordem)]


def posicao_trilha(estado: dict, topico: str, ordem: list[str], trilha: str,
                   inicial: int, total: int, antes_de: date) -> int:
    """Quantas vezes aquela trilha específica já foi concluída, mais a posição inicial.

    A i-ésima conclusão do tópico pertence à trilha `ordem[i % len(ordem)]` — é assim que
    o ponteiro de uma trilha anda sem mexer no da outra.
    """
    indice = ordem.index(trilha)
    feitas = sum(1 for i in range(len(conclusoes(estado, topico, antes_de)))
                 if i % len(ordem) == indice)
    return min(inicial + feitas, total)


# ---- decisões com veredito: comida, onde o prato pode voltar para revisão ----

def decisoes(estado: dict, secao: str, topico: str, antes_de: date) -> dict[str, dict]:
    """Registros `{chave: {"dia": ..., "veredito": ...}}` feitos em dia válido do tópico."""
    saida = {}
    for chave_registro, valor in (estado.get(secao) or {}).items():
        if not isinstance(valor, dict) or "dia" not in valor:
            continue
        try:
            dia = date.fromisoformat(str(valor["dia"]))
        except ValueError:
            continue
        if dia < antes_de and na_edicao(topico, dia):
            saida[chave_registro] = {"dia": dia, "veredito": valor.get("veredito")}
    return saida
