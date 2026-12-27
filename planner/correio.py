"""O e-mail das 6h: um texto curto com a previsão, horário e atividade do dia e o link do site.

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

from planner import llm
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

PROMPT = """Escreva a abertura do e-mail que o Flávio lê às 6h: 2 frases curtas, até 260 caracteres no total, em
português do Brasil. A primeira diz como fica o tempo ao longo do dia, com a mínima, a máxima e a maior chance de
chuva. A segunda diz o que marca o dia, citando no máximo duas atividades, e só fala do tempo se ele atrapalhar ou
ajudar algo ao ar livre. Escreva como quem conversa, sem lista. Não repita a data nem
diga a hora das atividades: as duas já estão no e-mail. O tom é este: "Dia quente, de 21° a 29°, com sol de manhã e
até 40% de chance de chuva no fim da tarde. A corrida pode pegar garoa, e o estudo de hoje é sobre redes."
Informe, não motive: nada de "bom dia", elogio, cobrança, exclamação ou emoji. Não invente número nem atividade.

{dia}. Previsão: {previsao}
Atividades: {atividades}

Responda SÓ com JSON neste formato: {{"abertura": "as 2 frases"}}"""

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


def abertura(dia: date, edicao: dict) -> str:
    """O texto do Haiku; sem ele, a previsão que já está na folha do Tempo."""
    folhas = {t["id"]: t for t in edicao["topicos"] if not t.get("falhou")}
    tempo = folhas.get("tempo")
    previsao = "não saiu hoje; não fale do tempo"
    if tempo:
        previsao = f'{tempo["abre"]["titulo"]}, {tempo["abre"]["meta"]}. ' + "; ".join(
            f'{p["nome"]}: {p["faixa"]}, chuva até {max(int(h[2].rstrip("%")) for h in p["horas"])}%' for p in tempo["dados"])
    lista = "; ".join(f"{h} {n}: {folhas.get(t, {}).get('abre', {}).get('capa', '')}".strip(" :")
                      for h, n, t in atividades(dia))
    try:
        resposta = llm.gerar_json(PROMPT.format(dia=f"{DIAS[dia.weekday()]}, {dia:%d/%m}",
                                                previsao=html.unescape(previsao), atividades=html.unescape(lista)))
        return llm.texto(llm.campo(resposta, "abertura", "texto"))
    except Exception as erro:                  # noqa: BLE001 — o texto nunca segura o e-mail
        print(f"  a abertura não veio: {erro.__class__.__name__}: {erro}", file=sys.stderr)
        return html.unescape(f'{tempo["abre"]["titulo"]} · {tempo["abre"]["meta"]}') if tempo else ""


def _tabela(linhas: str) -> str:
    return (f'<table role="presentation" cellpadding="0" cellspacing="0" width="100%" style="max-width:460px;'
            f"background:{PAPEL};border-collapse:collapse;font-family:Georgia,'Times New Roman',serif;"
            f'color:{TINTA}">{linhas}</table>')


def _linha(hora: str, nome: str, topico: str) -> str:
    borda = f"border-bottom:1px solid {REGUA};padding:8px 10px;"
    return (f'<tr><td width="52" style="{borda}font-size:15px;color:{CINZA}">{hora}</td>'
            f'<td style="{borda}font-size:17px;font-weight:bold"><a href="{SITE}#{topico}/1" '
            f'style="color:{TINTA};text-decoration:none">{html.escape(nome)}</a></td></tr>')


def do_dia(dia: date, edicao: dict) -> tuple[str, str, str]:
    """(assunto, texto puro, HTML) do e-mail normal."""
    lista = atividades(dia)
    com, sem = [a for a in lista if a[0]], [a for a in lista if not a[0]]
    divisa = (f'<tr><td colspan="2" style="padding:14px 10px 4px;font-size:14px;font-style:italic;color:{CINZA};'
              f'border-bottom:1px solid {REGUA}">Sem hora marcada</td></tr>')
    inicio = abertura(dia, edicao)
    topo = (f'<tr><td colspan="2" style="padding:14px 10px 12px;font-size:16px;line-height:1.5;border-bottom:1px solid '
            f'{TINTA}">{html.escape(inicio)}</td></tr>') if inicio else ""
    link = (f'<tr><td colspan="2" align="center" style="padding:18px 10px"><a href="{SITE}" style="display:inline-block;'
            f'background:{TINTA};color:{PAPEL};font-size:16px;text-decoration:none;padding:10px 24px;border-radius:3px">'
            f'Abrir o Diário</a></td></tr>')
    texto = "\n".join([inicio, ""] + [f"{h}  {n}" for h, n, _ in com] + ["", "Sem hora marcada"] + [n for _, n, _ in sem] + ["", SITE])
    corpo = topo + "".join(_linha(*a) for a in com) + divisa + "".join(_linha(*a) for a in sem) + link
    return f"{DIAS[dia.weekday()]}, {dia:%d/%m}", texto, _tabela(corpo)


def de_falha(dia: date) -> tuple[str, str, str]:
    aviso = "A edição de hoje não foi gerada."
    return (f"{DIAS[dia.weekday()]}, {dia:%d/%m}: o site não saiu", f"{aviso}\n{EXECUCOES}",
            _tabela(f'<tr><td style="padding:12px 10px;font-size:16px;line-height:1.45">{aviso} '
                    f'<a href="{EXECUCOES}" style="color:#8a2417">Ver o motivo</a></td></tr>'))


def edicao_no_ar(dia: date) -> dict | None:
    """A edição daquele dia, só se a página pública já for a dela. O parâmetro fura o cache do Pages."""
    fura = {"v": int(time.time())}
    try:
        pagina = requests.get(SITE, params=fura, timeout=30)
        if not pagina.ok or f'"iso": "{dia.isoformat()}"' not in pagina.text:
            return None
        dados = requests.get(f"{SITE}{dia:%Y/%m/%d}/edicao.json", params=fura, timeout=30)
        dados.raise_for_status()
        return dados.json()
    except (requests.RequestException, ValueError):
        return None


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
    ap.add_argument("acao", choices=["conferir", "enviar"])
    ap.add_argument("--data", help="AAAA-MM-DD; padrão é hoje no fuso de Brasília")
    args = ap.parse_args()
    dia = date.fromisoformat(args.data) if args.data else datetime.now(BRT).date()

    edicao = edicao_no_ar(dia)
    if args.acao == "conferir":
        return 0 if edicao else 1
    enviar(*(do_dia(dia, edicao) if edicao else de_falha(dia)))
    print("e-mail enviado")
    return 0


if __name__ == "__main__":
    sys.exit(main())
