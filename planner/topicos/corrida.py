"""Folha da Corrida — 10 km contínuos, sem prazo.

O `running_plan.json` já é o esqueleto: 32 sessões com a instrução objetiva de cada uma.
Ele entra como está; o modelo só escreve o detalhe do dia a partir do título da sessão da
vez. A progressão é por conclusão — faltar não queima sessão (ADR 0001, TOPICOS.md).
"""

import html
import json
import re
from datetime import date
from pathlib import Path

from planner import conteudo, llm, progressao

PLANO = Path(__file__).resolve().parent.parent.parent / "running_plan.json"
SESSAO_INICIAL = 6          # onde ele estava quando o v2 começou; editável à mão

PROMPT = """Você escreve a folha de corrida de um jornal pessoal, em português do Brasil.

A sessão de hoje é a número {numero} de {total} de um plano para chegar a 10 km contínuos.
A instrução objetiva dela é: "{instrucao}"

Escreva o detalhe do dia. Responda SÓ com um objeto JSON exatamente neste formato:

{{
  "aquecimento": "string, 1 frase, o que fazer antes de começar a correr",
  "esforco": "string, 1 frase, o esforço-alvo descrito em SENSAÇÃO (por exemplo: falar frases curtas, não cantar). Nunca use pace, batimento ou ritmo em números",
  "tecnica": "string, 1 frase, um único ponto de técnica para observar durante a corrida",
  "porque": "string, 1 frase, por que esta sessão existe dentro do plano"
}}

Sem markdown, sem comentários, sem texto fora do JSON."""


def _esqueleto() -> dict:
    return json.loads(PLANO.read_text(encoding="utf-8"))


def _sessao(plano: dict, numero: int) -> dict:
    for sessao in plano["sessions"]:
        if sessao["session"] == numero:
            return sessao
    return plano["sessions"][-1]


def _detalhe(numero: int, total: int, instrucao: str) -> dict:
    def gerar():
        bruto = llm.gerar_json(
            PROMPT.format(numero=numero, total=total, instrucao=instrucao)
        )
        return {
            "aquecimento": llm.texto(llm.campo(bruto, "aquecimento", "warmup", "aquecer")),
            "esforco": llm.texto(llm.campo(bruto, "esforco", "esforço", "effort", "intensidade")),
            "tecnica": llm.texto(llm.campo(bruto, "tecnica", "técnica", "technique", "forma")),
            "porque": llm.texto(llm.campo(bruto, "porque", "por_que", "porquê", "motivo", padrao="")),
        }

    return conteudo.obter("corrida", numero, gerar)


def _titulo(instrucao: str) -> str:
    """'Alterne: 4 min correndo + 1 min caminhando × 4 séries (20 min total)' sem o que se repete."""
    curto = re.sub(r"\s*\([^)]*\)$", "", instrucao.removeprefix("Alterne: "))
    return re.sub(r" × (\d+) séries", r", \1 vezes", curto)


def blocos(dia: date, estado: dict) -> dict:
    plano = _esqueleto()
    total = plano.get("total_sessions") or len(plano["sessions"])
    numero = progressao.posicao(estado, "corrida", SESSAO_INICIAL, total, dia)
    sessao = _sessao(plano, numero)
    instrucao = sessao.get("goal_description", "")
    detalhe = {k: html.escape(v, quote=False) for k, v in _detalhe(numero, total, instrucao).items()}

    partes = [
        f'<div class="bloco"><h4>Antes de sair</h4><p>{detalhe["aquecimento"]}</p></div>',
        f'<div class="bloco"><h4>O esforço de hoje</h4><p>{detalhe["esforco"]}</p></div>',
        f'<div class="bloco"><h4>Observe na corrida</h4><p>{detalhe["tecnica"]}</p></div>',
    ]
    if detalhe["porque"]:
        partes.append(f'<div class="bloco"><h4>Para que serve</h4><p>{detalhe["porque"]}</p></div>')

    meta = f"sessão {numero} de {total}"
    if sessao.get("duration_minutes"):
        meta = f'{sessao["duration_minutes"]} minutos · {meta}'
    return {"blocos": partes, "abre": {
        "titulo": _titulo(instrucao), "meta": meta, "capa": _titulo(instrucao),
        "avancar": {"secao": "feito", "chave": progressao.chave("corrida", dia), "valor": True},
    }}
