"""Folha dos Livros — até que página ler, o que observar e uma pergunta para pensar.

Este é o único tópico onde o modelo fala de uma obra real, então é o único onde ele pode errar
fato (inventar o que acontece na página 118): o texto se apoia no que é público sobre a obra.
"""

import html
import json
from datetime import date
from pathlib import Path

from planner import conteudo, llm, progressao

TOPICO = "livros"
PLANO = Path(__file__).resolve().parent.parent.parent / "reading_plan.json"

PROMPT_TRECHO = """Você escreve a folha de leitura de um jornal pessoal, em português do Brasil.
O livro é "{titulo}", de {autor}. Hoje ele lê as páginas {inicio} a {fim} (sessão {sessao} de {total}).

Fale do trecho apenas no que é público e consagrado sobre a obra. Se não tiver certeza do que
acontece exatamente nessas páginas, fale do movimento geral dessa parte do livro em vez de
inventar cena. Nunca afirme detalhe de página específica.

Responda SÓ com JSON neste formato:
{{
  "onde": "string, 2 frases: onde ele está na narrativa, sem revelar o que vem depois",
  "observe": "string, 2 frases: o que o autor está fazendo nessa parte e que passa batido",
  "pergunta": "string, uma pergunta sobre o trecho, para responder em duas linhas"
}}
Sem markdown e sem texto fora do JSON."""

PROMPT_PROXIMOS = """Ele está terminando "{titulo}", de {autor}, e já leu: {lidos}.
Sugira três próximos livros, cada um com o motivo da escolha ligado ao que ele já leu.

Responda SÓ com JSON neste formato:
{{"sugestoes": [{{"titulo": "string", "autor": "string", "motivo": "string, 2 frases"}}]}}
Sem markdown e sem texto fora do JSON."""


def _plano() -> dict:
    return json.loads(PLANO.read_text(encoding="utf-8"))


def _trecho(sessao: int, plano: dict, inicio: int, fim: int) -> dict:
    def gerar():
        bruto = llm.gerar_json(PROMPT_TRECHO.format(
            titulo=plano["title"], autor=plano["author"], inicio=inicio, fim=fim,
            sessao=sessao, total=plano["total_sessions"]))
        return {"onde": llm.texto(llm.campo(bruto, "onde", "narrativa", "contexto")),
                "observe": llm.texto(llm.campo(bruto, "observe", "observar", "atencao")),
                "pergunta": llm.texto(llm.campo(bruto, "pergunta", "questao", "question"))}

    return conteudo.obter("livros", sessao, gerar)


def _proximos(plano: dict) -> list[dict]:
    def gerar():
        bruto = llm.gerar_json(PROMPT_PROXIMOS.format(
            titulo=plano["title"], autor=plano["author"], lidos=plano["title"]))
        return [{"titulo": llm.texto(llm.campo(s, "titulo", "title")),
                 "autor": llm.texto(llm.campo(s, "autor", "author")),
                 "motivo": llm.texto(llm.campo(s, "motivo", "porque", "razao"))}
                for s in llm.campo(bruto, "sugestoes", "sugestões", "livros")][:3]

    return conteudo.obter("livros-proximos", 1, gerar)


def blocos(dia: date, estado: dict) -> dict:
    plano = _plano()
    total_sessoes = plano["total_sessions"]
    por_sessao = plano["units_per_session"]
    sessao = progressao.posicao(estado, TOPICO, 1, total_sessoes, dia)

    inicio = (sessao - 1) * por_sessao + 1
    fim = min(sessao * por_sessao, plano["total_units"])
    trecho = _trecho(sessao, plano, inicio, fim)
    t = {k: html.escape(v, quote=False) for k, v in trecho.items()}

    partes = [
        f'<div class="bloco"><h4>Onde você está</h4><p>{t["onde"]}</p></div>',
        f'<div class="bloco"><h4>Observe</h4><p>{t["observe"]}</p></div>',
        f'<div class="bloco"><h4>Para pensar depois</h4><p class="pergunta">{t["pergunta"]}</p></div>',
    ]
    if sessao >= total_sessoes:
        sugestoes = "".join(
            f'<div class="proximo"><p class="destaque-texto">{html.escape(s["titulo"], quote=False)}</p>'
            f'<p class="artista">{html.escape(s["autor"], quote=False)}</p>'
            f'<p>{html.escape(s["motivo"], quote=False)}</p></div>'
            for s in _proximos(plano))
        partes.append(f'<div class="bloco"><h4>O próximo livro</h4>{sugestoes}</div>')

    return {"blocos": partes, "abre": {
        "titulo": f"Leia até a página {fim}",
        "meta": f'{plano["title"]} · {plano["author"]} · a partir da página {inicio}',
        "capa": plano["title"],
        "avancar": {"secao": "feito", "chave": progressao.chave(TOPICO, dia), "valor": True,
                    "rotulo": f"Li até a página {fim}", "feito": f"✓ Página {fim}"},
    }}
