"""Folha do Pilates — só a aula do dia, sem LLM e sem rotina própria.

A aula é conduzida por instrutora, então a folha não tem o que inventar de exercício: quem
sabe o que fazer com a lombar dele está na sala, e um modelo de linguagem só teria como
contribuir contraindicação.
"""


def blocos() -> dict:
    return {"blocos": [], "abre": {"titulo": "Aula de Pilates", "capa": "Aula de Pilates"}}
