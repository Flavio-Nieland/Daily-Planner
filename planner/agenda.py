"""Quais folhas entram na edição de cada dia, na ordem em que o dia acontece.

Fonte: a rotina aprovada pelo Flávio em 2026-12-27, sem trabalho. O jornal sai sete dias por
semana; os horários ficam fora da capa por decisão dele.
"""

from datetime import date

# A rotina começa aqui: marcação anterior era do plano antigo e não avança nada.
INICIO = date(2026, 12, 28)

PROVA = date(2027, 2, 14)              # IMA, 14h15
SIMULADOS = {date(2027, 1, 23), date(2027, 1, 30), date(2027, 2, 6)}

_MANHA = ["tempo", "meditacao", "biblia", "dieta", "compras"]
_FIM = ["livros", "peso"]

# Tópicos por dia da semana, no padrão do datetime: 0 = segunda ... 6 = domingo.
POR_DIA = {
    0: _MANHA + ["concurso", "programacao", "album", "musica", "lol", "treino", "alongamento", "jogos"] + _FIM,
    1: _MANHA + ["concurso", "engenharia", "album", "musica", "ingles", "treino", "alongamento", "series"] + _FIM,
    2: _MANHA + ["concurso", "programacao", "album", "musica", "lol", "treino", "alongamento", "jogos"] + _FIM,
    3: _MANHA + ["concurso", "engenharia", "album", "musica", "ingles", "xadrez", "corrida", "alongamento",
                 "series"] + _FIM,
    4: _MANHA + ["concurso", "programacao", "album", "musica", "lol", "treino", "alongamento"] + _FIM,
    5: _MANHA + ["corrida", "alongamento", "fazenda", "comida", "concurso", "album"] + _FIM,
    6: _MANHA + ["alongamento", "xadrez", "concurso", "album"] + _FIM,
}

# Nome de exibição de cada tópico.
NOMES = {
    "resumo": "Resumo", "tempo": "Tempo", "dieta": "Dieta", "compras": "Compras", "biblia": "Bíblia",
    "album": "Álbum", "peso": "Peso", "alongamento": "Alongamento", "treino": "Treino",
    "corrida": "Corrida", "ingles": "Inglês", "musica": "Música", "programacao": "Programação",
    "xadrez": "Xadrez", "livros": "Livros", "comida": "Comida", "fazenda": "Fazenda",
    "meditacao": "Meditação", "concurso": "Concurso", "engenharia": "Engenharia", "lol": "LoL",
    "jogos": "Jogos", "series": "Séries",
}


def _tem_concurso(data: date) -> bool:
    return (data.weekday() < 5 and data < PROVA) or data in SIMULADOS or data == PROVA


def topicos_do_dia(data: date) -> list[str]:
    """Os tópicos da edição daquela data, com a capa primeiro."""
    return ["resumo"] + [t for t in POR_DIA[data.weekday()] if t != "concurso" or _tem_concurso(data)]
