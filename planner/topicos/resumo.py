"""Caderno do Resumo — a capa: a data e uma linha por tópico.

Sem LLM e sem dados próprios: caderno-resumo.js monta as linhas com o que cada folha da edição
já traz.
"""


def caderno(data) -> dict:
    return {"caderno": "resumo", "dados": {"hoje": data.isoformat()}}
