"""Folha da Bíblia — um salmo do dia com uma reflexão curta.

O salmo é sorteado de forma determinística por hash da data, então o mesmo dia sempre cai no
mesmo salmo, sem guardar semente. O texto fica em salmos.json (Bíblia Livre, CC BY 3.0 BR):
a API usada antes tirou a tradução do ar e derrubou a folha.
"""

import hashlib
import html
import json
import re
from datetime import date
from pathlib import Path

from planner import llm

TOTAL_SALMOS = 150
SALMOS = Path(__file__).resolve().parent.parent.parent / "salmos.json"

PROMPT = """Leia este salmo e escreva uma reflexão curta para um jornal pessoal, em português do Brasil.

Salmo {numero}:
{texto}

Responda SÓ com JSON neste formato:
{{
  "reflexao": "string, 3 frases sobre o que este salmo diz e o que fazer com isso hoje",
  "versiculo": "string, o versículo do salmo que resume a passagem, com o número"
}}
Sem markdown e sem texto fora do JSON."""


def _numero_do_dia(dia: date) -> int:
    digest = hashlib.md5(dia.isoformat().encode("utf-8")).hexdigest()
    return int(digest, 16) % TOTAL_SALMOS + 1


def blocos(dia: date) -> dict:
    numero = _numero_do_dia(dia)
    versos = json.loads(SALMOS.read_text(encoding="utf-8"))[str(numero)]
    texto = "\n".join(f"{n}. {v}" for n, v in enumerate(versos, 1))

    bruto = llm.gerar_json(PROMPT.format(numero=numero, texto=texto[:4000]))
    reflexao = llm.texto(llm.campo(bruto, "reflexao", "reflexão", "reflection"))
    versiculo = llm.texto(llm.campo(bruto, "versiculo", "versículo", "verse", padrao=""))
    versiculo = re.sub(r"^\d+[.:]\s*", "", versiculo)

    corpo = "".join(f'<p class="verso">{v}</p>' for v in versos)

    partes = [f'<div class="bloco">{corpo}<p class="miudo">Bíblia Livre · CC BY 3.0 BR</p></div>',
              f'<div class="bloco"><h4>Reflexão</h4><p>{html.escape(reflexao, quote=False)}</p></div>']
    if versiculo:
        partes.insert(1, f'<div class="bloco"><p class="citacao">{html.escape(versiculo, quote=False)}</p></div>')
    return {"blocos": partes, "abre": {"titulo": f"Salmo {numero}", "capa": f"Salmo {numero}"}}
