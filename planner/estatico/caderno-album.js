/* Caderno do Álbum: um disco por página, e o Porta CDs com o link da planilha.

   Pedido dele (2026-11-03): uma página para o disco do gosto, outra para o do estilo
   pedido, e o histórico à mão. */

const semParenteses = s => s.replace(/ \([^)]*\)$/, '');

function pgDisco(d, qual) {
  const x = d[qual];
  if (!x) return '<p class="vazio">O disco de hoje não saiu.</p>';
  const capa = x.capa ? '<img class="capa" src="' + esc(x.capa) + '" alt="capa de ' + esc(x.album) + '">'
    : '<div class="capa sem">' + esc(x.album) + '</div>';
  const ouvir = x.id ? '<a class="ouvir2" href="https://open.spotify.com/album/' + esc(x.id) + '" target="_blank" rel="noopener">Ouvir no Spotify</a>' : '';
  const pedir = qual === 'estilo' ? '<p class="pedir"><label for="estilo-valor">Pedir outro estilo</label><input id="estilo-valor" placeholder="'
    + esc(d.pendente || d.vigente) + '"><button type="button" data-pedir>Pedir</button></p>' : '';
  return '<div class="lp"><div>' + capa + ouvir + '</div><div><h3>' + esc(x.album) + '</h3><p class="lp-art">' + esc(x.artista)
    + (x.ano ? ', ' + esc(x.ano) : '') + '</p><p>' + esc(x.historia) + '</p>' + (x.faixa ? '<p class="lp-fx">' + esc(x.faixa) + '</p>' : '')
    + pedir + '</div></div>';
}

/* Esquerda o gosto, direita o pedido, sem rótulo (pedido dele). */
function pgPortaCds(d) {
  const coluna = origem => '<section><ul class="cds">' + d.discoteca.filter(r => r.origem === origem)
    .sort((a, b) => a.data < b.data ? -1 : 1)
    .map(r => '<li><i>' + ddmm(r.data) + '</i><span>' + esc(r.album) + ' <em>' + esc(semParenteses(r.artista)) + '</em></span></li>').join('') + '</ul></section>';
  return '<div class="duas porta">' + coluna('gosto') + coluna('estilo') + '</div>'
    + '<p class="plan"><a href="' + esc(d.planilha) + '" target="_blank" rel="noopener">planilha</a></p>';
}

CADERNOS.album = {
  paginas: topico => [
    { nome: 'Pelo seu gosto', f: () => pgDisco(topico.dados, 'gosto') },
    { nome: 'Pelo estilo pedido', f: () => pgDisco(topico.dados, 'estilo') },
    { nome: 'Porta CDs', f: () => pgPortaCds(topico.dados), rola: true },
  ],
};
