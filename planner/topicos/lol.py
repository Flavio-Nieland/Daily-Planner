"""Folha do LoL — um foco por semana e o campeão do dia. Só sugere: não tem botão.

Nível dele em 2026-12-27: Platina 1, principal Aphelios. Quer melhorar também Renekton, Annie, Kayn
e Nautilus: segunda é do Aphelios, quarta e sexta rodam os outros quatro.
"""

from datetime import date

from planner import conteudo, esqueleto, tarefa
from planner.agenda import INICIO

PRINCIPAL = ("Aphelios", "atirador")
OUTROS = [("Renekton", "topo"), ("Annie", "meio"), ("Kayn", "selva"), ("Nautilus", "suporte")]

PROMPT = """Sessão de League of Legends de um jogador Platina 1: 2 partidas, ou 1 partida e o replay dela.
Campeão de hoje: {campeao}, na rota {rota}. Foco da semana: {titulo}. Como medir: {medir}
Aplique o foco ao papel desse campeão nessa rota; se não couber ao pé da letra, adapte. Dê metas de
Platina para cima, em número (CS aos 10 minutos, mortes, sentinelas), nunca "acima da sua média". Não cite patch, item, runa, número de habilidade nem confronto
específico: isso muda e você pode errar."""


def campeao_do_dia(dia: date) -> tuple[str, str]:
    if dia.weekday() == 0:
        return PRINCIPAL
    semanas = (dia - INICIO).days // 7
    return OUTROS[(semanas * 2 + (dia.weekday() == 4)) % len(OUTROS)]


def caderno(dia: date) -> dict:
    focos = esqueleto.ler("lol-focos")
    numero = (dia - INICIO).days // 7 % len(focos) + 1
    foco = focos[numero - 1]
    campeao, rota = campeao_do_dia(dia)
    t = conteudo.obter_por_data("tarefa-lol", dia, lambda: tarefa.gerar(
        PROMPT.format(campeao=campeao, rota=rota, **foco), 90))
    return tarefa.folha(foco["titulo"], t["passos"], meta=f"{campeao}, {rota} · foco {numero} de {len(focos)}",
                        capa=f'{campeao} · {foco["titulo"]}')
