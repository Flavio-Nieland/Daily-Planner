"""Gera a edição do dia e publica.

Sem e-mail: a edição se refaz sozinha todo dia e fica esperando ele abrir a URL (ADR 0005).
Grava docs/index.html e o acervo docs/AAAA/MM/DD/index.html.
"""

import argparse
import html
import os
import sys
from datetime import date, datetime, timedelta, timezone
from pathlib import Path

from planner import acervo, estado, falha, render
from planner.agenda import NOMES, topicos_do_dia
from planner.paginacao import medir
from planner.topicos import (album, alongamento, biblia, comida, concurso, corrida, dieta,
                             engenharia, fazenda, ingles, listas, livros, lol, meditacao, musica,
                             peso, programacao, resumo, tempo, treino, xadrez)

BRT = timezone(timedelta(hours=-3))
DOCS = Path(__file__).resolve().parent / "docs"

# Estes desenham a folha no navegador: sem HTML pronto para repetir do acervo quando falham.
SEM_ONTEM = {"tempo", "treino", "alongamento"}

# O Resumo fica de fora: ele fala das outras folhas, então é montado depois delas.
GERADORES = {
    "tempo": lambda dia, est: tempo.caderno(),
    "peso": lambda dia, est: peso.caderno(dia),
    "corrida": lambda dia, est: corrida.caderno(dia, est),
    "xadrez": lambda dia, est: xadrez.caderno(dia, est),
    "comida": lambda dia, est: comida.blocos(dia, est),
    "album": lambda dia, est: album.caderno(dia, est),
    "dieta": lambda dia, est: dieta.caderno(dia),
    "compras": lambda dia, est: dieta.caderno_compras(dia),
    "biblia": lambda dia, est: biblia.blocos(dia),
    "alongamento": lambda dia, est: alongamento.caderno(dia),
    "treino": lambda dia, est: treino.caderno(dia),
    "musica": lambda dia, est: musica.caderno(dia, est),
    "programacao": lambda dia, est: programacao.caderno(dia, est),
    "livros": lambda dia, est: livros.caderno(dia, est),
    "ingles": lambda dia, est: ingles.caderno(dia, est),
    "meditacao": lambda dia, est: meditacao.caderno(dia),
    "concurso": lambda dia, est: concurso.caderno(dia, est),
    "engenharia": lambda dia, est: engenharia.caderno(dia, est),
    "lol": lambda dia, est: lol.caderno(dia),
    "jogos": lambda dia, est: listas.caderno("jogos", dia),
    "series": lambda dia, est: listas.caderno("series", dia),
    "fazenda": lambda dia, est: fazenda.caderno(dia, est),
}


def _folha(tid: str, conteudo, falhou: bool = False) -> dict:
    """Gerador devolve um tópico de blocos ({"blocos", "abre"}) ou um caderno
    ({"caderno", "dados"[, "abre"]}); a folha que falhou é só a lista de blocos do aviso."""
    if not isinstance(conteudo, dict):
        conteudo = {"blocos": conteudo}
    folha = {"id": tid, "nome": NOMES[tid], "blocos": [], **conteudo, "falhou": falhou}
    if "abre" in folha:
        folha["abre"] = _escapar(folha["abre"])
    return folha


def _escapar(abre: dict) -> dict:
    """A cabeça do tópico entra no HTML sem passar pelo `esc` do navegador: escapa-se aqui,
    uma vez. `avancar.chave` e `valor` são dados que vão para o Worker, ficam crus."""
    saida = {k: html.escape(v) if isinstance(v, str) else v for k, v in abre.items()}
    if "lado" in saida:
        saida["lado"] = [html.escape(x) for x in saida["lado"]]
    if "avancar" in saida:
        saida["avancar"] = {k: html.escape(v) if k in ("rotulo", "feito") else v
                            for k, v in saida["avancar"].items()}
    return saida


def montar_topicos(dia: date, est: dict | None = None) -> tuple[list[dict], list[dict]]:
    """As folhas da edição, na ordem da agenda, mais a lista do que falhou.

    Folha que falha continua na edição dizendo o que faltou — nunca desaparece.
    """
    est = {} if est is None else est
    folhas, falhas = [], []
    for tid in topicos_do_dia(dia):
        if tid not in GERADORES:
            continue                     # tópico ainda não implementado nesta fatia
        try:
            folhas.append(_folha(tid, GERADORES[tid](dia, est)))
        except Exception as erro:        # noqa: BLE001 — qualquer fonte pode falhar
            print(f"  falhou: {tid} — {erro.__class__.__name__}: {erro}", file=sys.stderr)
            falhas.append({"topico": tid, "erro": f"{erro.__class__.__name__}: {erro}"})
            anteriores = None if tid in SEM_ONTEM else acervo.blocos_de_ontem(dia, tid)
            folhas.append(_folha(tid, falha.blocos(NOMES[tid], erro, anteriores), falhou=True))
    return [_folha("resumo", resumo.caderno(dia))] + folhas, falhas


def publicar(dia: date, html: str) -> list[Path]:
    destinos = [DOCS / "index.html",
                DOCS / dia.strftime("%Y") / dia.strftime("%m") / dia.strftime("%d") / "index.html"]
    for destino in destinos:
        destino.parent.mkdir(parents=True, exist_ok=True)
        destino.write_text(html, encoding="utf-8")
    return destinos


def main() -> int:
    ap = argparse.ArgumentParser(description="Gera a edição do dia")
    ap.add_argument("--data", help="AAAA-MM-DD; padrão é hoje no fuso de Brasília")
    ap.add_argument("--sem-medir", action="store_true",
                    help="pula o Chromium; a paginação fica só do lado do navegador")
    args = ap.parse_args()

    dia = date.fromisoformat(args.data) if args.data else datetime.now(BRT).date()
    est = estado.consolidar()
    topicos, falhas = montar_topicos(dia, est)
    print(f"edição de {dia:%d/%m/%Y}: {len(topicos)} tópicos "
          f"({sum(len(t['blocos']) for t in topicos)} blocos)")

    publico = estado.publico(est, dia)
    pagina = render.montar(dia, topicos, estado=publico)
    if not args.sem_medir:
        print(f"paginação medida: {len(medir(pagina))} folhas de blocos")

    for destino in publicar(dia, pagina):
        print(f"publicado: {destino.relative_to(Path.cwd()) if destino.is_relative_to(Path.cwd()) else destino}")
    acervo.gravar(dia, topicos, falhas)
    _planilha_albuns(est)

    _resumir(dia, topicos, falhas)

    # A edição sai de qualquer jeito; a falha é ruidosa depois de publicar, nunca silenciosa.
    if falhas:
        quais = ", ".join(f["topico"] for f in falhas)
        print(f"\nFALHARAM {len(falhas)} folha(s): {quais}", file=sys.stderr)
        return 2
    return 0


def _planilha_albuns(est: dict) -> None:
    """A planilha de backtracking dos discos. Falha aqui NÃO derruba nada.

    Decisão dele no grill de 07/09/2026: falha silenciosa, só no log. Só é aceitável porque
    o envio é a tabela inteira em upsert — o dia que não entrar hoje entra na chamada
    seguinte, sem buraco permanente. Sem os secrets configurados, é no-op sem log.
    """
    from planner.topicos.album import _historico, notas
    from planner import planilha_albuns

    try:
        resultado = planilha_albuns.enviar(_historico(), notas(est))
    except Exception as erro:                  # noqa: BLE001 — a planilha nunca é bloqueante
        print(f"  planilha de álbuns não recebeu: {erro.__class__.__name__}: {erro}",
              file=sys.stderr)
        return
    if resultado:
        print(f'planilha de álbuns: +{resultado.get("inseridas", 0)} '
              f'~{resultado.get("atualizadas", 0)}')


def _resumir(dia: date, topicos: list[dict], falhas: list[dict]) -> None:
    """Resumo da execução no painel do Actions, dizendo quais tópicos falharam."""
    caminho = os.environ.get("GITHUB_STEP_SUMMARY")
    if not caminho:
        return
    linhas = [f"## Edição de {dia:%d/%m/%Y}", "",
              f"{len(topicos)} folhas geradas."]
    if falhas:
        linhas += ["", f"### {len(falhas)} folha(s) falharam", ""]
        linhas += [f"- **{NOMES[f['topico']]}** — {f['erro']}" for f in falhas]
    else:
        linhas += ["", "Nenhuma falha."]
    with open(caminho, "a", encoding="utf-8") as saida:
        saida.write("\n".join(linhas) + "\n")


if __name__ == "__main__":
    sys.exit(main())
