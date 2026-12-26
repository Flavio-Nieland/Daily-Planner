"""Folha do Xadrez — duas trilhas geradas e duas prescritas.

Palavras dele: "não precisa fazer a análise por dentro de você, nem do jogo nem de tática,
somente me peça para fazer no chess.com, lá ele vai fazer muito melhor que você com uma LLM
fraca." Tática e Análise viraram prescrição; sobraram como conteúdo gerado apenas Abertura e
Fundamentos, que são texto e não exigem diagrama nem motor de xadrez — o que elimina de uma
vez o risco de posição ilegal e mate inexistente, que nenhum modelo evita.
"""

import html
from datetime import date

from planner import conteudo, esqueleto, llm, progressao

TOPICO = "xadrez"
ORDEM = ["abertura", "fundamentos"]
INICIAIS = {"abertura": 4, "fundamentos": 6}
TOTAIS = {"abertura": 16, "fundamentos": 20}

PROMPT_ESQUELETO = {
    "abertura": """Liste 16 linhas de abertura de xadrez para um jogador que está subindo de Elo,
em ordem de prioridade de estudo, alternando brancas e pretas, sem repetir sistema.

Responda SÓ com JSON neste formato:
{"itens": [{"titulo": "nome da linha, ex: Ruy Lopez, variante Berlim", "cor": "brancas ou pretas"}]}""",
    "fundamentos": """Liste 20 fundamentos de xadrez em ordem de dependência: finais elementares,
mates básicos e estruturas de peões. Nada que precise de diagrama de posição específica.

Responda SÓ com JSON neste formato:
{"itens": [{"titulo": "nome do fundamento, ex: final de rei e peão contra rei", "tipo": "final, mate ou estrutura"}]}""",
}

PROMPT_ITEM = {
    "abertura": """Escreva a folha de abertura de xadrez de um jornal pessoal, em português do Brasil.
A linha de hoje é: "{titulo}" ({cor}).

Responda SÓ com JSON neste formato:
{{
  "lances": "string, a sequência principal em notação algébrica, ex: 1.e4 e5 2.Cf3 Cc6 3.Bb5",
  "ideia": "string, 2 frases, a ideia por trás dos lances — que estruturas e planos ela busca",
  "erro": "string, 1 frase, o erro mais comum de quem joga essa linha sem entender"
}}
Sem markdown e sem texto fora do JSON.""",
    "fundamentos": """Escreva a folha de fundamentos de xadrez de um jornal pessoal, em português do Brasil.
O fundamento de hoje é: "{titulo}".

Responda SÓ com JSON neste formato:
{{
  "conceito": "string, 2 frases, o que é e por que funciona",
  "regra": "string, 1 frase, a regra prática que se leva para a partida",
  "erro": "string, 1 frase, o erro comum de quem não domina isso"
}}
Sem markdown e sem texto fora do JSON.""",
}

PRESCRICOES = [
    ("Tática", "20 puzzles no Chess.com sobre o tema de hoje."),
    ("Análise", "Na sua última partida, ache o primeiro lance em que a vantagem virou."),
]


def _esqueleto(trilha: str) -> list[dict]:
    def gerar():
        bruto = llm.gerar_json(PROMPT_ESQUELETO[trilha])
        itens = llm.campo(bruto, "itens", "lista", "linhas", "fundamentos")
        return [{"titulo": llm.texto(llm.campo(i, "titulo", "nome", "title")),
                 "extra": llm.texto(llm.campo(i, "cor", "tipo", padrao=""))}
                for i in itens][: TOTAIS[trilha]]

    return esqueleto.obter(f"xadrez-{trilha}", gerar)


def _conteudo(trilha: str, numero: int, item: dict) -> dict:
    def gerar():
        bruto = llm.gerar_json(
            PROMPT_ITEM[trilha].format(titulo=item["titulo"], cor=item.get("extra", "")))
        if trilha == "abertura":
            return {"lances": llm.texto(llm.campo(bruto, "lances", "sequencia", "moves")),
                    "ideia": llm.texto(llm.campo(bruto, "ideia", "idea", "plano")),
                    "erro": llm.texto(llm.campo(bruto, "erro", "erro_comum", "armadilha", padrao=""))}
        return {"conceito": llm.texto(llm.campo(bruto, "conceito", "concept", "explicacao")),
                "regra": llm.texto(llm.campo(bruto, "regra", "rule", "pratica")),
                "erro": llm.texto(llm.campo(bruto, "erro", "erro_comum", padrao=""))}

    return conteudo.obter(f"xadrez-{trilha}", numero, gerar)


def blocos(dia: date, estado: dict) -> dict:
    trilha = progressao.trilha_da_vez(estado, TOPICO, ORDEM, dia)
    numero = progressao.posicao_trilha(estado, TOPICO, ORDEM, trilha,
                                       INICIAIS[trilha], TOTAIS[trilha], dia)
    itens = _esqueleto(trilha)
    item = esqueleto.item(itens, numero)
    texto = {k: html.escape(v, quote=False) for k, v in _conteudo(trilha, numero, item).items()}

    if trilha == "abertura":
        partes = [
            f'<div class="bloco"><h4>Os lances</h4><p class="lances">{texto["lances"]}</p></div>',
            f'<div class="bloco"><h4>A ideia</h4><p>{texto["ideia"]}</p></div>',
        ]
    else:
        partes = [
            f'<div class="bloco"><h4>O conceito</h4><p>{texto["conceito"]}</p></div>',
            f'<div class="bloco"><h4>Na partida</h4><p>{texto["regra"]}</p></div>',
        ]
    if texto.get("erro"):
        partes.append(f'<div class="bloco"><h4>O erro comum</h4><p>{texto["erro"]}</p></div>')
    partes += [f'<div class="bloco"><h4>{titulo}</h4><p>{instrucao}</p></div>'
               for titulo, instrucao in PRESCRICOES]
    # o Elo é desenhado no navegador: o registro novo entra na curva na hora
    partes.append('<div class="bloco" data-vivo="elo"></div>')

    return {"blocos": partes, "abre": {
        "titulo": item["titulo"],
        "meta": f"{trilha.capitalize()} · {numero} de {TOTAIS[trilha]}",
        "capa": item["titulo"],
        "avancar": {"secao": "feito", "chave": progressao.chave(TOPICO, dia), "valor": True},
    }}
