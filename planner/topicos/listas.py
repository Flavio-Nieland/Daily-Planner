"""Folhas de Jogos e Séries — o primeiro da lista dele que ainda não terminou.

As listas são as abas "Jogos" e "Séries" da planilha dos álbuns; ele marca "Terminou?" lá. A folha
só sugere, sem botão. A última lista lida fica em `gerado/listas.json`, para quando a planilha não
responder.
"""

import json
import sys
from datetime import date

from planner import conteudo, planilha_albuns, tarefa

ABAS = {"jogos": "Jogos", "series": "Séries"}

PROMPTS = {
    "jogos": """Ele vai jogar "{titulo}" hoje à noite, sem você saber em que ponto do jogo está.
Escreva 2 passos: o que tentar nesta sessão e uma coisa para reparar no design ou na história. Têm que
servir em qualquer ponto do jogo. Sem spoiler e sem citar nome de área, chefe, item ou personagem.
Não repita estes, de sessões anteriores: {anteriores}""",
    "series": """Ele vai assistir a "{titulo}" hoje à noite, sem você saber em que episódio está.
Escreva 2 coisas para reparar: uma na direção ou no desenho, outra na trilha ou na narrativa.
Têm que servir em qualquer ponto da série. Sem spoiler e sem citar episódio, cena ou personagem.
Não repita estes, de sessões anteriores: {anteriores}""",
}


def _listas() -> dict:
    copia = conteudo.PASTA / "listas.json"
    try:
        lidas = (planilha_albuns.enviar([]) or {}).get("listas")
    except Exception as erro:                  # noqa: BLE001 — sem a planilha, vale a última cópia
        print(f"  listas da planilha não vieram: {erro.__class__.__name__}", file=sys.stderr)
        lidas = None
    if lidas is not None:
        copia.parent.mkdir(parents=True, exist_ok=True)
        copia.write_text(json.dumps(lidas, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
        return lidas
    if copia.exists():
        return json.loads(copia.read_text(encoding="utf-8"))
    raise RuntimeError("a planilha não respondeu e ainda não há cópia das listas")


def _anteriores(topico: str, titulo: str, dia: date) -> str:
    detalhes = []
    for arquivo in sorted((conteudo.PASTA / f"tarefa-{topico}").glob("*.json")):
        dados = json.loads(arquivo.read_text(encoding="utf-8"))
        if arquivo.stem < dia.isoformat() and dados.get("titulo") == titulo:
            detalhes += [p[1] for p in dados["passos"]]
    return " | ".join(detalhes[-8:]) or "nenhum"


def caderno(topico: str, dia: date) -> dict:
    fila = _listas().get(topico) or []
    if not fila:
        return tarefa.folha("A lista acabou", [
            ["Acrescente", f"Um nome por linha na aba {ABAS[topico]} da planilha dos álbuns."]])

    titulo = fila[0]

    def gerar():
        return {"titulo": titulo, **tarefa.gerar(PROMPTS[topico].format(
            titulo=titulo, anteriores=_anteriores(topico, titulo, dia)))}

    t = conteudo.obter_por_data(f"tarefa-{topico}", dia, gerar)
    if t["titulo"] != titulo:                  # ele terminou o anterior depois do primeiro build do dia
        conteudo.caminho_por_data(f"tarefa-{topico}", dia).unlink()
        t = conteudo.obter_por_data(f"tarefa-{topico}", dia, gerar)
    return tarefa.folha(titulo, t["passos"], meta=f"Depois: {fila[1]}" if len(fila) > 1 else "")
