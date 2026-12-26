/* Paginação e navegação da edição — o MESMO código roda nos dois lados:
   no build, o Chromium headless chama window.__paginar() e o resultado é gravado no HTML;
   no cliente, a folha re-pagina ao abrir e ao redimensionar, porque a tela dele não é a do build.

   Armadilha do ADR 0001: multi-coluna transborda na HORIZONTAL. O teste é scrollWidth,
   não scrollHeight — medir altura não detecta nada e a paginação silenciosamente não acontece.

   Desde 2026-11-03 há dois tipos de tópico:
   - o tópico de BLOCOS, que a paginação distribui em folhas por transbordo (o de sempre);
   - o CADERNO, com diagramação própria (Dieta, Compras, Álbum, Peso, Tempo, Treino,
     Alongamento e a capa). Quem desenha cada página é cadernos.js; aqui só se navega. A queixa que deu
     origem: a folha da Dieta com as cinco refeições juntas ficava poluída.

   Navegação: ←/→ passam as páginas (atravessando tópicos), ↑/↓ trocam de tópico, as
   fila de tópicos pula de um para outro e cada tópico lembra a página em que ele parou. */

const SETA_ESQ = '<svg viewBox="0 0 36 30"><path d="M14 6 L5 15 L14 24 M5 15 H31" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';
const SETA_DIR = '<svg viewBox="0 0 36 30"><path d="M22 6 L31 15 L22 24 M31 15 H5" fill="none" stroke="currentColor" stroke-width="1.6"/></svg>';

const BASE_FS = 15, TETO_FS = 20;      // px; o corpo de blocos cresce até o teto, não mais
const CELULAR = window.matchMedia('(max-width:760px)');

/* A folha inteira cresce com a janela, para ler sem zoom do navegador. */
function escalar() {
  const z = CELULAR.matches ? 1 : Math.min(1.7, Math.max(1, Math.min(innerWidth / 1180, innerHeight / 640)));
  document.documentElement.style.setProperty('--z', z.toFixed(3));
}

function transborda(el) { return el.scrollWidth > el.clientWidth + 2; }
function ehCaderno(topico) { return !!(topico.caderno && typeof CADERNOS !== 'undefined' && CADERNOS[topico.caderno]); }
function ehCapa(topico) { return topico.id === 'resumo'; }

/* A capa só tem a data; as folhas de dentro, a fila de tópicos. */
function barra(ti) {
  if (ehCapa(EDICAO.topicos[ti])) return '<header class="mast"><h1>' + porExtenso(EDICAO.iso) + ' de ' + EDICAO.iso.slice(0, 4) + '</h1></header>';
  return '<div class="barra-nav"><button class="menu" aria-label="tópicos" aria-expanded="false">☰</button>'
    + '<span class="menu-nome">' + EDICAO.topicos[ti].nome + '</span>'
    + '<nav class="topicos" aria-label="tópicos">' + EDICAO.topicos.map((t, i) =>
      '<button data-cad="' + i + '" aria-current="' + (i === ti) + '">' + t.nome + '</button>').join('') + '</nav></div>';
}

/* O título grande do tópico e o botão de avançar. O texto já vem escapado do build. */
function abre(ti) {
  const a = EDICAO.topicos[ti].abre;
  if (!a) return '';
  let botao = '';
  if (a.avancar) {
    const ok = apertado(a.avancar);
    botao = '<button class="avancar" data-avancar="' + ti + '" aria-pressed="' + ok + '">'
      + (ok ? a.avancar.feito || '✓ Avança amanhã' : a.avancar.rotulo || 'Avançar') + '</button>';
  }
  return '<div class="abre"><div><h3>' + a.titulo + '</h3>' + (a.meta ? '<p>' + a.meta + '</p>' : '')
    + (a.alerta ? '<p class="alerta">' + a.alerta + '</p>' : '') + '</div>' + botao
    + (a.lado ? '<div class="abre-lado"><b>' + a.lado[0] + '</b><span>' + a.lado[1] + '</span></div>' : '') + '</div>';
}

function cabeca(topico, abas, acao, extra) {
  if (ehCapa(topico)) return '';
  return '<div class="cab"><h2>' + topico.nome + '</h2>' + abas + acao + '</div>' + extra;
}

/* Blocos que dependem do que ele registrou são desenhados aqui, não no build. */
function vivos(blocos) { return blocos.map(h => h.includes('data-vivo="elo"') ? blocoElo() : h); }

/* Bloco maior que a folha (um salmo comprido) é partido entre os filhos; o resto volta para
   a fila. Se nem o primeiro filho cabe, a folha rola: texto nunca é cortado. */
function partir(no, corpo) {
  const casca = no.cloneNode(false), titulo = no.querySelector(':scope > h4');
  casca.classList.add('partido');
  corpo.appendChild(casca);
  let postos = 0;
  while (no.firstChild) {
    const filho = no.firstChild;
    casca.appendChild(filho);
    if (transborda(corpo)) { no.insertBefore(filho, no.firstChild); break; }
    if (filho !== titulo) postos++;
  }
  if (!postos) {
    while (casca.lastChild) no.insertBefore(casca.lastChild, no.firstChild);
    casca.remove();
    return { parte: no.outerHTML, resto: null, rola: true };
  }
  if (titulo && no.firstChild) {
    const h = document.createElement('h4');
    h.textContent = titulo.textContent.replace(/ · continuação$/, '') + ' · continuação';
    no.insertBefore(h, no.firstChild);
  }
  return { parte: casca.outerHTML, resto: no.firstChild ? no.outerHTML : null, rola: false };
}

/* Distribui os blocos de cada tópico em folhas, medindo numa folha invisível. No celular
   não há folha: o tópico é uma página só, que rola. */
function __paginar() {
  escalar();
  const folhas = [];
  if (CELULAR.matches) {
    EDICAO.topicos.forEach((t, ti) => {
      if (!ehCaderno(t)) folhas.push({ topico: ti, blocos: t.blocos.map((_, i) => i), htmls: vivos(t.blocos), cont: 0 });
    });
    return folhas;
  }
  const medidor = document.getElementById('medidor');
  medidor.innerHTML = '<div class="folha"><div class="dentro"><div class="topo"></div><div class="corpo"></div>'
    + '<div class="rodape"><button class="seta">x</button></div></div></div>';
  const topo = medidor.querySelector('.topo'), corpo = medidor.querySelector('.corpo');
  corpo.style.setProperty('--fs', BASE_FS + 'px');
  EDICAO.topicos.forEach((topico, ti) => {
    if (ehCaderno(topico)) return;
    const fila = vivos(topico.blocos).map((html, i) => ({ i, html }));
    let cont = 0;
    do {
      topo.innerHTML = barra(ti) + cabeca(topico, '', '', cont ? '' : abre(ti));
      corpo.innerHTML = '';
      const cabem = [];
      let rola = false;
      while (fila.length) {
        const item = fila[0];
        const caixa = document.createElement('div');
        caixa.innerHTML = item.html;
        const no = caixa.firstElementChild;
        corpo.appendChild(no);
        if (!transborda(corpo)) { cabem.push(item); fila.shift(); continue; }
        no.remove();
        if (!cabem.length) {
          const r = partir(no, corpo);
          rola = r.rola;
          cabem.push({ i: item.i, html: r.parte });
          if (r.resto) fila[0] = { i: item.i, html: r.resto }; else fila.shift();
        }
        break;
      }
      folhas.push({ topico: ti, blocos: cabem.map(x => x.i), htmls: cabem.map(x => x.html), cont, rola });
      cont++;
    } while (fila.length);
  });
  medidor.innerHTML = '';
  return folhas;
}

/* ---------- navegação por (tópico, página) ---------- */

let LEGADO = null;                     // folhas medidas dos tópicos de blocos
const NAV = { t: 0, p: 0, ultima: {} };

/* As páginas de um tópico. Caderno pode mudar de páginas conforme o estado (a Compras
   troca de seções quando ele escolhe outro ciclo), por isso é calculado a cada desenho. */
function paginasDe(ti) {
  const topico = EDICAO.topicos[ti];
  if (ehCaderno(topico)) return CADERNOS[topico.caderno].paginas(topico, ti);
  return LEGADO.filter(f => f.topico === ti).map(f => ({ legado: f }));
}

function posicao() {
  let antes = 0, total = 0;
  EDICAO.topicos.forEach((_, i) => {
    const n = paginasDe(i).length;
    if (i < NAV.t) antes += n;
    total += n;
  });
  return { indice: antes + NAV.p, total };
}

/* Nome da página ao lado, para as setas dizerem aonde vão. */
function vizinha(n) {
  const p = NAV.p + n, aqui = paginasDe(NAV.t), topico = EDICAO.topicos[NAV.t];
  if (p >= 0 && p < aqui.length) return aqui[p].nome || topico.nome;
  const outro = EDICAO.topicos[NAV.t + n];
  return outro ? outro.nome : '';
}

function redesenhar() { abrir(); }

function desenhar() {
  const topico = EDICAO.topicos[NAV.t];
  const paginas = paginasDe(NAV.t);
  if (NAV.p >= paginas.length) NAV.p = paginas.length - 1;
  if (NAV.p < 0) NAV.p = 0;
  const pg = paginas[NAV.p];
  const { indice, total } = posicao();
  const palco = document.getElementById('palco');
  const mesma = palco.dataset.onde === NAV.t + ':' + NAV.p;
  const rolagem = palco.querySelector('.corpo.pagina');
  const manterRolagem = rolagem && mesma ? rolagem.scrollTop : 0;

  const folha = document.createElement('div');
  folha.className = 'folha';
  const grao = document.createElement('div');
  grao.className = 'grao';
  const moldura = document.createElement('div');
  moldura.className = 'moldura';
  const dentro = document.createElement('div');
  dentro.className = 'dentro';

  const corpo = document.createElement('div');
  if (pg.legado) {
    const f = pg.legado;
    dentro.innerHTML = barra(NAV.t) + cabeca(topico, '', '', f.cont ? '' : abre(NAV.t));
    if (!f.htmls.length) dentro.classList.add('so-abre');
    corpo.className = 'corpo' + (f.rola ? ' rola' : '');
    corpo.innerHTML = f.htmls.join('');
  } else {
    const cad = CADERNOS[topico.caderno];
    const abas = paginas.length > 1 ? '<nav class="sumario-cad" aria-label="páginas do caderno">' + paginas.map((p, i) =>
      '<button data-pag="' + i + '" aria-current="' + (i === NAV.p) + '">' + p.nome + '</button>').join('') + '</nav>' : '';
    const extra = cad.cabeca ? cad.cabeca(topico) : NAV.p ? '' : abre(NAV.t);
    dentro.innerHTML = barra(NAV.t) + cabeca(topico, abas, cad.acao ? cad.acao(topico) : '', extra);
    corpo.className = 'corpo pagina' + (ehCapa(topico) ? ' capa' : '');
    corpo.dataset.t = topico.id;
    corpo.innerHTML = pg.f();
  }
  dentro.appendChild(corpo);

  const pe = document.createElement('div');
  pe.className = 'rodape';
  const antes = vizinha(-1), depois = vizinha(1);
  pe.innerHTML = '<button class="seta" data-passo="-1"' + (antes ? '' : ' disabled') + ' aria-label="página anterior">' + SETA_ESQ + '<span>' + antes + '</span></button>'
    + '<span class="numero">' + (indice + 1) + ' / ' + total + '</span>'
    + '<button class="seta" data-passo="1"' + (depois ? '' : ' disabled') + ' aria-label="próxima página"><span>' + depois + '</span>' + SETA_DIR + '</button>';
  dentro.appendChild(pe);

  folha.append(grao, moldura, dentro);
  palco.innerHTML = '';
  palco.appendChild(folha);
  palco.dataset.onde = NAV.t + ':' + NAV.p;

  const aba = palco.querySelector('.sumario-cad [aria-current="true"]');
  if (aba && CELULAR.matches) aba.parentNode.scrollLeft = aba.offsetLeft - 60;
  if (CELULAR.matches && !mesma) window.scrollTo(0, 0);

  if (pg.legado && (CELULAR.matches || pg.legado.rola)) {
    // uma coluna que rola: nada a ajustar
  } else if (pg.legado) {
    // colunas adaptativas: folha com pouco conteúdo não merece 3 colunas.
    // A paginação foi medida em 3 colunas, então 2 colunas pode não caber — daí a volta atrás.
    corpo.style.columnCount = 2;
    if (transborda(corpo)) corpo.style.columnCount = 3;
    // auto-fit tipográfico: o corpo cresce até quase estourar, com teto.
    let fs = BASE_FS;
    corpo.style.setProperty('--fs', fs + 'px');
    while (fs < TETO_FS) {
      const passo = +(fs + 0.4).toFixed(2);
      corpo.style.setProperty('--fs', passo + 'px');
      if (transborda(corpo)) { corpo.style.setProperty('--fs', fs + 'px'); break; }
      fs = passo;
    }
  } else {
    if (!CELULAR.matches && !ehCapa(topico) && !pg.rola && !pg.depois) encher(corpo);
    if (pg.depois) pg.depois(corpo);
    corpo.scrollTop = manterRolagem;
  }

  NAV.ultima[topico.id] = NAV.p;
  try { localStorage.setItem('diario.ultima.' + EDICAO.iso, JSON.stringify(NAV.ultima)); } catch (e) { /* sem storage */ }
  if (history.replaceState) history.replaceState(null, '', '#' + topico.id + '/' + (NAV.p + 1));
}

/* Nas páginas de caderno a letra cresce até a folha ficar cheia. */
function encher(corpo) {
  const cabe = v => { corpo.style.fontSize = v + 'px'; return corpo.scrollHeight <= corpo.clientHeight && corpo.scrollWidth <= corpo.clientWidth + 1; };
  let fs = innerHeight < 560 ? 10.5 : 12.5;
  while (fs < 19 && cabe(fs + .5)) fs += .5;
  corpo.style.fontSize = fs + 'px';
}

function passo(n) {
  let t = NAV.t, p = NAV.p + n;
  if (p < 0) {
    if (t === 0) return;
    t--; p = paginasDe(t).length - 1;
  } else if (p >= paginasDe(t).length) {
    if (t === EDICAO.topicos.length - 1) return;
    t++; p = 0;
  }
  NAV.t = t; NAV.p = p;
  desenhar();
}

/* Trocar de tópico volta para a página em que ele parou naquele tópico. */
function irTopico(t, p) {
  if (t < 0 || t >= EDICAO.topicos.length) return;
  NAV.t = t;
  NAV.p = p !== undefined ? p : (NAV.ultima[EDICAO.topicos[t].id] || 0);
  desenhar();
}

function indiceDo(id) { return EDICAO.topicos.findIndex(t => t.id === id); }

function pelaUrl() {
  const [id, pg] = decodeURIComponent(location.hash.slice(1)).split('/');
  const t = indiceDo(id);
  if (t < 0) return false;
  NAV.t = t; NAV.p = Math.max(0, (+pg || 1) - 1);
  return true;
}

function abrir() {
  // as folhas do build servem de primeira leitura; a medição local manda, porque a tela muda
  LEGADO = __paginar();
  desenhar();
}

if (typeof window !== 'undefined') {
  window.__paginar = __paginar;
  window.addEventListener('DOMContentLoaded', () => {
    LEGADO = __paginar();
    try { NAV.ultima = JSON.parse(localStorage.getItem('diario.ultima.' + EDICAO.iso) || '{}') || {}; } catch (e) { NAV.ultima = {}; }
    pelaUrl();                             // sem endereço, abre no Resumo
    desenhar();
    requestAnimationFrame(abrir);          // confere a medição na tela real
    carregarEstadoVivo();
    carregarZap();
  });
  window.addEventListener('hashchange', () => { if (pelaUrl()) desenhar(); });
  let t;
  window.addEventListener('resize', () => {
    // no celular o teclado redimensiona a janela: redesenhar tiraria o campo de baixo do dedo
    if (CELULAR.matches && document.activeElement && document.activeElement.tagName === 'INPUT') return;
    clearTimeout(t); t = setTimeout(abrir, 180);
  });
  // o gabarito aberto pode passar do fim da folha: ela passa a rolar em vez de cortar
  document.addEventListener('toggle', ev => {
    const c = ev.target.closest('#palco .corpo');
    if (c && ev.target.open) c.classList.add('rola');
  }, true);
  window.addEventListener('keydown', ev => {
    if (ev.target.closest && ev.target.closest('input,textarea,select')) return;
    if (ev.key === 'ArrowLeft') passo(-1);
    if (ev.key === 'ArrowRight') passo(1);
    if (ev.key === 'ArrowDown') { ev.preventDefault(); irTopico(NAV.t + 1); }
    if (ev.key === 'ArrowUp') { ev.preventDefault(); irTopico(NAV.t - 1); }
  });
  let toque = null;
  document.addEventListener('touchstart', ev => { toque = [ev.touches[0].clientX, ev.touches[0].clientY]; }, { passive: true });
  document.addEventListener('touchend', ev => {
    if (toque === null || (ev.target.closest && ev.target.closest('.grafico,input,table,nav'))) { toque = null; return; }
    const dx = ev.changedTouches[0].clientX - toque[0], dy = ev.changedTouches[0].clientY - toque[1];
    toque = null;
    if (Math.abs(dx) > 70 && Math.abs(dy) < 50) passo(dx < 0 ? 1 : -1);
  });
  // a navegação escuta o documento inteiro: a fila mora no topo e os links nas páginas
  document.addEventListener('click', ev => {
    const b = ev.target.closest('button,[data-ir]');
    if (!b || !b.closest('#palco')) return;
    if (b.classList.contains('menu')) {
      const aberto = b.parentNode.classList.toggle('aberta');
      b.setAttribute('aria-expanded', aberto);
      b.textContent = aberto ? '✕' : '☰';
      return;
    }
    if (b.dataset.passo) return passo(+b.dataset.passo);
    if (b.dataset.cad !== undefined) return irTopico(+b.dataset.cad);
    if (b.dataset.pag !== undefined) { NAV.p = +b.dataset.pag; return desenhar(); }
    if (b.dataset.ir) {
      const [id, p] = b.dataset.ir.split(':');
      const t = indiceDo(id);
      if (t >= 0) irTopico(t, p === undefined || p === '' ? undefined : +p);
    }
  });
}
