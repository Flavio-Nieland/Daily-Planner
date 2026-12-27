"""A edição inteira no Chromium: nada cortado, sem emoji nem telefone, o WhatsApp e o avançar."""

import json
import re
from datetime import date

import pytest

import build
from planner import conteudo, render, tarefa
from planner.topicos import alongamento, biblia, dieta, livros, peso, resumo

DIA = date(2026, 8, 18)          # terça
TELAS = [(1920, 944), (1366, 625), (960, 472), (390, 700)]
FICTICIO = "5500000000000"
ITENS = [("Batata-doce", "Hortifrúti"), ("Pão francês", "Padaria"), ("Frango", "Açougue e peixaria"),
         ("Leite integral", "Laticínios e frios"), ("Arroz", "Mercearia")]


def _dieta():
    refeicao = {"nome": "Almoço", "hora": "12:30", "prato": "Frango com arroz", "kcal": 800, "proteina_g": 40,
                "carbo_g": 90, "gordura_g": 20, "preparo": "Cozinhe e sirva. " * 8, "aproveita": "Sobra para amanhã.",
                "itens": [{"alimento": f"Ingrediente {i}", "qtd": "1 colher", "gramas": 30} for i in range(9)]}
    return {"caderno": "dieta", "dados": {"hoje": DIA.isoformat(), "meta": 2800, "ciclos": [],
            "dias": {DIA.isoformat(): {"refeicoes": [dict(refeicao, nome=n) for n in
                     ("Café da manhã", "Lanche da manhã", "Almoço", "Lanche da tarde", "Jantar")]}}}}


def _compras():
    itens = [{"chave": f"{n}-{i}", "nome": f"{n} {i}", "secao": s, "g": 500, "compra": "", "qtd": "1 pacote (500 g)",
              "usos": []} for n, s in ITENS for i in range(8)]
    return {"caderno": "compras", "dados": {"hoje": DIA.isoformat(), "padrao": 0,
            "ciclos": [{"inicio": "2026-08-18", "dias": ["2026-08-18", "2026-08-19", "2026-08-20"], "itens": itens}]}}


def _album():
    disco = {"album": "A Plague of Lighthouse Keepers", "artista": "Van der Graaf Generator", "ano": "1971",
             "faixa": "Faixa — ouça isso", "historia": "palavra " * 90}
    return {"caderno": "album", "dados": {"hoje": DIA.isoformat(), "gosto": disco, "estilo": disco,
            "vigente": "jazz", "pendente": None, "planilha": "https://exemplo",
            "discoteca": [{"data": f"2026-07-{d:02d}", "origem": o, "album": "Álbum comprido", "artista": "Artista"}
                          for d in range(1, 29) for o in ("gosto", "estilo")]}}


@pytest.fixture
def topicos(tmp_path, monkeypatch):
    monkeypatch.setattr(conteudo, "PASTA", tmp_path / "gerado")
    monkeypatch.setattr(biblia, "_numero_do_dia", lambda dia: 107)          # 43 versículos
    monkeypatch.setattr(biblia.llm, "gerar_json", lambda p, **k: {
        "reflexao": "Uma reflexão. " * 12, "versiculo": "1. Dai graças",
        "onde": "Onde. " * 30, "observe": "Note. " * 30, "pergunta": "Por quê?"})
    conteudos = [("resumo", resumo.caderno(DIA)), ("dieta", _dieta()), ("compras", _compras()),
                 ("biblia", biblia.blocos(DIA)), ("album", _album()), ("peso", peso.caderno(DIA)),
                 ("alongamento", alongamento.caderno(DIA)),
                 ("treino", {"caderno": "treino", "abre": {"titulo": "Pernas", "capa": "Pernas"},
                             "dados": [["Agachamento com barra livre", "4 séries", "8 a 12 repetições"]] * 6}),
                 ("xadrez", tarefa.folha("Ruy Lopez", [["15 puzzles", "Detalhe comprido. " * 6]] * 4,
                                          avancar=tarefa.feito("xadrez", DIA), elo=True)),
                 ("ingles", tarefa.folha("Pedir <b>", [["Repita", "Ouça.", ['Say "it" again', "Two"]]])),
                 ("programacao", {"blocos": [], "abre": {"titulo": "A <b> & o resto", "capa": "A <b> & o resto",
                                  "avancar": {"secao": "dominio", "chave": "cc:A <b>",
                                              "valor": {"dia": DIA.isoformat(), "veredito": "concluido"}}}}),
                 ("livros", livros.caderno(DIA, {}))]
    return [build._folha(tid, c) for tid, c in conteudos]


@pytest.fixture
def abrir(tmp_path):
    from playwright.sync_api import sync_playwright

    with sync_playwright() as p:
        navegador = p.chromium.launch()

        def abrir(topicos, estado=None, tela=(1366, 625), token=False):
            alvo = tmp_path / "index.html"
            alvo.write_text(render.montar(DIA, topicos, estado=estado), encoding="utf-8")
            pagina = navegador.new_page(viewport={"width": tela[0], "height": tela[1]})
            erros = []
            pagina.on("pageerror", lambda e: erros.append(str(e)))
            pagina.erros = erros
            pagina.goto(alvo.as_uri())
            pagina.wait_for_selector("#palco .corpo")
            pagina.evaluate("""() => {
                window.enviados = [];
                gravarNoWorker = async (secao, chave, valor) => { enviados.push([secao, chave, valor]); };
            }""")
            return pagina

        yield abrir
        navegador.close()


def _ir(pagina, tid, p=0):
    pagina.evaluate("([id, p]) => irTopico(indiceDo(id), p)", [tid, p])


@pytest.mark.parametrize("tela", TELAS, ids=lambda t: f"{t[0]}x{t[1]}")
def test_nenhum_texto_e_cortado(topicos, abrir, tela):
    """Cada página ou cabe, ou rola; nada some para o lado nem atrás de um corte."""
    pagina = abrir(topicos, {"elo": {"2026-08-01": 1200, "2026-08-10": 1240}, "peso": {"2026-08-18": 67}}, tela)
    onde = pagina.evaluate("EDICAO.topicos.flatMap((t, i) => paginasDe(i).map((_, p) => [t.id, p]))")
    versos = 0
    for tid, p in onde:
        _ir(pagina, tid, p)
        ruim = pagina.evaluate("""() => {
            const c = document.querySelector('#palco .corpo'), ruim = [];
            if (c.scrollWidth > c.clientWidth + 2) ruim.push('de lado');
            if (c.scrollHeight > c.clientHeight + 2 && getComputedStyle(c).overflowY === 'hidden') ruim.push('embaixo');
            if (document.documentElement.scrollWidth > innerWidth + 1) ruim.push('página larga');
            document.querySelectorAll('#palco .dentro *').forEach(e => {
                const s = getComputedStyle(e);
                if (s.textOverflow === 'ellipsis' && e.scrollWidth > e.clientWidth) ruim.push('reticências ' + e.className);
            });
            return ruim;
        }""")
        assert not ruim, f"{tid}/{p}: {ruim}"
        if tid == "biblia":
            versos += pagina.locator("#palco .verso").count()
    assert versos >= 43
    assert not pagina.erros


def test_o_html_nao_leva_emoji_nem_telefone(topicos):
    pagina = render.montar(DIA, topicos, estado={"peso": {"2026-08-18": 67}})
    pagina = re.sub(r"data:[^)\"']+", "", pagina)
    emojis = [c for c in pagina if ord(c) >= 0x1F000 or (0x2300 <= ord(c) <= 0x2BFF and c not in "☰✕✓")
              or c == "\ufe0f"]
    assert not emojis, emojis[:10]
    assert not re.search(r"wa\.me/\d|\b55\d{10,11}\b", pagina)


def test_o_texto_do_cabecalho_e_escapado_uma_vez_so(topicos, abrir):
    pagina = abrir(topicos)
    assert "A <b> & o resto" in pagina.locator(".b-x").all_text_contents()
    _ir(pagina, "programacao")
    assert pagina.text_content(".abre h3") == "A <b> & o resto"
    pagina.click(".avancar")
    assert pagina.evaluate("enviados[0][1]") == "cc:A <b>", "a chave vai crua para o Worker"


def test_a_mensagem_do_whatsapp(topicos, abrir):
    pagina = abrir(topicos)
    texto = pagina.evaluate("textoZap(cicloCompras(dadosDe('compras')))")
    assert texto.startswith("\U0001F6D2 *COMPRAS · ter 18/08*\n_Para ter, qua e qui · 40 itens_\n\n\n"
                            "\U0001F96C *HORTIFRÚTI*\n\n• Batata-doce 0: 1 pacote (500 g)\n")
    assert "• Batata-doce 7: 1 pacote (500 g)\n\n\n\U0001F35E *PADARIA*\n\n• Pão francês 0" in texto


def test_o_whatsapp_usa_o_numero_guardado_e_sem_ele_deixa_escolher(topicos, abrir):
    pagina = abrir(topicos)
    _ir(pagina, "compras")
    assert pagina.get_attribute(".zapear", "href").startswith("https://api.whatsapp.com/send?text=")
    pagina.evaluate("n => { localStorage.setItem('diario.zap', n); desenhar(); }", FICTICIO)
    assert pagina.get_attribute(".zapear", "href").startswith(f"https://api.whatsapp.com/send?phone={FICTICIO}&text=")


def test_o_numero_vem_do_worker_so_com_o_token(topicos, abrir, monkeypatch):
    monkeypatch.setenv("WORKER_URL", "https://worker.exemplo")
    pagina = abrir(topicos)
    pedidos = []

    def responder(rota):
        pedidos.append(rota.request.url)
        rota.fulfill(json={"numero": FICTICIO}, headers={"Access-Control-Allow-Origin": "*",
                                                        "Access-Control-Allow-Headers": "Authorization"})

    pagina.route("https://worker.exemplo/**", responder)
    pagina.evaluate("carregarZap()")
    assert not pedidos
    pagina.evaluate("async () => { localStorage.setItem('diario.token', 't'); await carregarZap(); }")
    _ir(pagina, "compras")
    assert FICTICIO in pagina.get_attribute(".zapear", "href")


@pytest.mark.parametrize("tid,secao,chave,valor,rotulo", [
    ("livros", "feito", "livros:2026-08-18", True, ("Li até a página 15", "✓ Página 15")),
    ("programacao", "dominio", "cc:A <b>", {"dia": "2026-08-18", "veredito": "concluido"},
     ("Avançar", "✓ Avança amanhã")),
])
def test_avancar_grava_e_o_segundo_toque_desfaz(topicos, abrir, tid, secao, chave, valor, rotulo):
    pagina = abrir(topicos)
    _ir(pagina, tid)
    assert pagina.text_content(".avancar") == rotulo[0]
    pagina.click(".avancar")
    assert pagina.text_content(".avancar") == rotulo[1]
    pagina.click(".avancar")
    assert pagina.text_content(".avancar") == rotulo[0]
    assert pagina.evaluate("enviados") == [[secao, chave, valor], [secao, chave, False]]


def test_o_botao_nasce_apertado_com_o_registro_de_hoje(topicos, abrir):
    pagina = abrir(topicos, {"dominio": {"cc:A <b>": {"dia": DIA.isoformat(), "veredito": "concluido"}}})
    _ir(pagina, "programacao")
    assert pagina.get_attribute(".avancar", "aria-pressed") == "true"


def test_o_elo_anotado_entra_na_curva_na_hora(topicos, abrir):
    pagina = abrir(topicos, {"elo": {"2026-08-10": 1200}})
    _ir(pagina, "xadrez")
    assert pagina.locator("#palco .elo").count() == 0
    pagina.fill("#elo-valor", "1240")
    pagina.click("[data-elo]")
    assert pagina.locator("#palco .elo circle").count() == 2
    assert pagina.text_content("#palco .destaque") == "1240"
    assert pagina.evaluate("enviados") == [["elo", "2026-08-18", 1240]]


def test_a_tarefa_escapa_o_texto_e_deixa_ouvir_a_frase(topicos, abrir):
    pagina = abrir(topicos)
    _ir(pagina, "ingles")
    assert pagina.text_content(".abre h3") == "Pedir <b>"
    assert pagina.locator(".frase").first.get_attribute("data-falar") == 'Say "it" again'


def test_a_capa_cabe_sem_rolar_no_dia_mais_cheio(abrir):
    """Quinta tem 16 linhas: na tela do notebook e no zoom de 200% nada pode rolar."""
    from planner.agenda import topicos_do_dia
    cheia = [build._folha("resumo", resumo.caderno(DIA))] + [
        build._folha(t, tarefa.folha("Título", [["Faça", "isto"]], capa="Uma linha de capa com uns sessenta caracteres de texto aqui"))
        for t in topicos_do_dia(date(2026, 12, 31))[1:]]
    for tela in TELAS[:3]:
        pagina = abrir(cheia, tela=tela)
        sobra = pagina.evaluate("(() => { const c = document.querySelector('#palco .corpo'); return c.scrollHeight - c.clientHeight; })()")
        assert sobra <= 2, tela


def test_pedir_outro_estilo(topicos, abrir):
    pagina = abrir(topicos)
    _ir(pagina, "album", 1)
    pagina.fill("#estilo-valor", "jazz modal")
    pagina.click("[data-pedir]")
    pagina.wait_for_function("() => document.getElementById('estilo-valor').placeholder === 'jazz modal'")
    assert pagina.evaluate("enviados") == [["estilo", "pedido", {"dia": "2026-08-18", "estilo": "jazz modal"}]]


def test_o_porta_cds_poe_o_gosto_a_esquerda_em_ordem_de_data(topicos, abrir):
    pagina = abrir(topicos)
    _ir(pagina, "album", 2)
    assert pagina.locator(".porta section").count() == 2
    assert pagina.locator(".porta .rot").count() == 0
    datas = pagina.locator(".porta section").first.locator("i").all_text_contents()
    assert datas == sorted(datas) and len(datas) == 28
