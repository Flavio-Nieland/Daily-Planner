"""O e-mail das 6h: horário e atividade do dia, e só (decisão dele em 2026-12-27).

Sai depois de confirmar que a página publicada é a do dia; sem ela, vai um aviso curto. O nome da
atividade leva à folha dela. Remetente, senha e destinatário vêm dos secrets GMAIL_*: o repositório
é público.
"""

import argparse
import html
import os
import smtplib
import sys
import time
from datetime import date, datetime, timedelta, timezone
from email.message import EmailMessage

import requests

from planner.agenda import topicos_do_dia
from planner.topicos import dieta, musica

SITE = "https://flavio-nieland.github.io/Daily-Planner/"
EXECUCOES = "https://github.com/Flavio-Nieland/Daily-Planner/actions"
BRT = timezone(timedelta(hours=-3))
DIAS = ["Segunda", "Terça", "Quarta", "Quinta", "Sexta", "Sábado", "Domingo"]

# (hora, atividade, tópico do site); o que a agenda não traz no dia sai da lista.
UTIL = [("07:00", "Meditação", "meditacao"), ("07:15", "Bíblia", "biblia"), ("07:30", "Café", "dieta"),
        ("08:00", "Concurso", "concurso"), ("10:05", "Programação", "programacao"),
        ("10:05", "Engenharia", "engenharia"), ("12:00", "Almoço", "dieta"), ("12:30", "Álbum", "album"),
        ("13:30", "Música", "musica"), ("14:30", "LoL", "lol"), ("14:30", "Inglês", "ingles"),
        ("15:15", "Xadrez", "xadrez"), ("17:00", "Academia", "treino"), ("17:00", "Corrida", "corrida"),
        ("18:00", "Alongamento", "alongamento"), ("19:00", "Jantar", "dieta"), ("20:30", "Jogo", "jogos"),
        ("20:30", "Série", "series"), ("22:15", "Livro", "livros")]
SABADO = [("08:00", "Café", "dieta"), ("08:30", "Meditação", "meditacao"), ("08:45", "Bíblia", "biblia"),
          ("09:00", "Corrida", "corrida"), ("10:00", "Alongamento", "alongamento"), ("11:00", "Fazenda", "fazenda"),
          ("12:00", "Receita nova", "comida"), ("14:15", "Simulado", "concurso"), ("19:00", "Jantar", "dieta"),
          ("", "Álbum", "album"), ("", "Livro", "livros")]
DOMINGO = [("08:30", "Café", "dieta"), ("09:00", "Meditação", "meditacao"), ("09:15", "Bíblia", "biblia"),
           ("09:30", "Alongamento", "alongamento"), ("10:00", "Livro", "livros"), ("11:00", "Xadrez", "xadrez"),
           ("12:00", "Almoço", "dieta"), ("14:15", "Prova do IMA", "concurso"), ("19:00", "Jantar", "dieta"),
           ("20:00", "Ajuste da semana", "resumo"), ("", "Álbum", "album")]
SEM_HORA = [("", "Compras", "compras"), ("", "Peso", "peso")]

TINTA, CINZA, REGUA, PAPEL = "#141209", "#514b3c", "#d8cfb6", "#fcf9f1"


def atividades(dia: date) -> list[tuple[str, str, str]]:
    base = {5: SABADO, 6: DOMINGO}.get(dia.weekday(), UTIL)
    do_dia = topicos_do_dia(dia)
    lista = []
    for hora, nome, topico in base + SEM_HORA:
        if topico not in do_dia or (topico == "compras" and dieta.inicio_do_ciclo(dia) != dia):
            continue
        if topico == "musica":
            nome = musica.NOMES[musica.DIAS[dia.weekday()]]
        lista.append((hora, nome, topico))
    return lista


def _tabela(linhas: str) -> str:
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:340px;'
            f"background:{PAPEL};border-collapse:collapse;font-family:Georgia,'Times New Roman',serif;"
            f'color:{TINTA}">{linhas}</table>')


def _linha(hora: str, nome: str, topico: str) -> str:
    borda = f"border-bottom:1px solid {REGUA};padding:8px 10px;"
    return (f'<tr><td width="52" style="{borda}font-size:15px;color:{CINZA}">{hora}</td>'
            f'<td style="{borda}font-size:17px;font-weight:bold"><a href="{SITE}#{topico}/1" '
            f'style="color:{TINTA};text-decoration:none">{html.escape(nome)}</a></td></tr>')


def do_dia(dia: date) -> tuple[str, str, str]:
    """(assunto, texto puro, HTML) do e-mail normal."""
    lista = atividades(dia)
    com, sem = [a for a in lista if a[0]], [a for a in lista if not a[0]]
    divisa = (f'<tr><td colspan="2" style="padding:14px 10px 4px;font-size:14px;font-style:italic;color:{CINZA};'
              f'border-bottom:1px solid {REGUA}">Sem hora marcada</td></tr>')
    texto = "\n".join([f"{h}  {n}" for h, n, _ in com] + ["", "Sem hora marcada"] + [n for _, n, _ in sem] + ["", SITE])
    corpo = "".join(_linha(*a) for a in com) + divisa + "".join(_linha(*a) for a in sem)
    return f"{DIAS[dia.weekday()]}, {dia:%d/%m}", texto, _tabela(corpo)


def de_falha(dia: date) -> tuple[str, str, str]:
    aviso = "A edição de hoje não foi gerada."
    return (f"{DIAS[dia.weekday()]}, {dia:%d/%m}: o site não saiu", f"{aviso}\n{EXECUCOES}",
            _tabela(f'<tr><td style="padding:12px 10px;font-size:16px;line-height:1.45">{aviso} '
                    f'<a href="{EXECUCOES}" style="color:#8a2417">Ver o motivo</a></td></tr>'))


def no_ar(dia: date) -> bool:
    """A página pública é a daquele dia? O parâmetro fura o cache do Pages."""
    try:
        resposta = requests.get(SITE, params={"v": int(time.time())}, timeout=30)
    except requests.RequestException:
        return False
    return resposta.ok and f'"iso": "{dia.isoformat()}"' in resposta.text


def enviar(assunto: str, texto: str, corpo: str) -> None:
    mensagem = EmailMessage()
    mensagem["Subject"] = assunto
    mensagem["From"] = f'O Diário do Flávio <{os.environ["GMAIL_USER"].strip()}>'
    mensagem["To"] = os.environ["GMAIL_TO"].strip()
    mensagem.set_content(texto)
    mensagem.add_alternative(corpo, subtype="html")
    with smtplib.SMTP_SSL("smtp.gmail.com", 465, timeout=30) as servidor:
        servidor.login(os.environ["GMAIL_USER"].strip(), os.environ["GMAIL_APP_PASSWORD"].replace(" ", "").strip())
        servidor.send_message(mensagem)


def main() -> int:
    ap = argparse.ArgumentParser(description="O e-mail do dia")
    ap.add_argument("acao", choices=["conferir", "enviar", "teste"])
    ap.add_argument("--data", help="AAAA-MM-DD; padrão é hoje no fuso de Brasília")
    args = ap.parse_args()
    dia = date.fromisoformat(args.data) if args.data else datetime.now(BRT).date()

    if args.acao == "conferir":
        return 0 if no_ar(dia) else 1
    if args.acao == "teste":
        assunto, texto, corpo = do_dia(dia)
        enviar(f"Teste: {assunto}", texto, corpo)
    else:
        enviar(*(do_dia(dia) if no_ar(dia) else de_falha(dia)))
    print("e-mail enviado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
