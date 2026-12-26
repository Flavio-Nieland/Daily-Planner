/* Caderno da Dieta: "O dia" e uma página por refeição.

   Pedido dele (2026-11-03): a folha com as cinco refeições juntas ficava poluída; cada
   refeição ganha a própria página. A linha de data no topo vale para todas elas. Dia gerado
   antes de 04/11/2026 não tem prato, macros nem preparo: a página mostra o que houver. */

const DIETA = { foco: null };

function focoDieta(d) { return DIETA.foco && d.dias[DIETA.foco] ? DIETA.foco : d.hoje; }
function pratoDe(r) { return r.prato || (r.itens && r.itens[0] ? r.itens[0].alimento : r.nome); }

function macros(r) {
  return r.proteina_g === undefined ? '' : r.proteina_g + ' g de proteína · ' + r.carbo_g + ' g de carboidrato · ' + r.gordura_g + ' g de gordura';
}

function pgDia(refs) {
  const soma = c => refs.reduce((n, r) => n + (+r[c] || 0), 0);
  return '<ol class="dia">' + refs.map((r, i) => '<li><button data-pag="' + (i + 1) + '"><i>' + esc(r.hora) + '</i><span class="dn">' + esc(r.nome)
    + '</span><b>' + esc(pratoDe(r)) + '</b><i class="dk">' + (+r.kcal || 0) + ' kcal</i></button></li>').join('') + '</ol>'
    + '<p class="soma"><b>' + soma('kcal').toLocaleString('pt-BR') + ' kcal</b>'
    + (soma('proteina_g') ? '<span>' + soma('proteina_g') + ' g de proteína</span><span>' + soma('carbo_g') + ' g de carboidrato</span><span>' + soma('gordura_g') + ' g de gordura</span>' : '') + '</p>';
}

function pgRefeicao(r) {
  return '<div class="ref"><p class="kick">' + esc(r.hora) + ' · ' + (+r.kcal || 0) + ' kcal</p><h3>' + esc(pratoDe(r)) + '</h3>'
    + '<div class="duas"><section><div class="rot">Ingredientes</div><ul class="pares">' + r.itens.map(x => '<li><span>' + esc(x.alimento)
      + '</span><i>' + esc(x.qtd) + (x.gramas ? ' ·\u00a0' + Math.round(x.gramas) + '\u00a0g' : '') + '</i></li>').join('') + '</ul></section>'
    + '<section>' + (r.preparo ? '<div class="rot">Preparo</div><p>' + esc(r.preparo) + '</p>' : '')
    + (r.aproveita ? '<div class="rot mt2">Aproveitamento</div><p>' + esc(r.aproveita) + '</p>' : '')
    + (macros(r) ? '<p class="macro">' + macros(r) + '</p>' : '') + '</section></div></div>';
}

CADERNOS.dieta = {
  cabeca: topico => {
    const d = topico.dados, foco = focoDieta(d);
    const viz = n => {
      const iso = mais(foco, n);
      return d.dias[iso] && Math.abs(dt(iso) - dt(d.hoje)) < 1.5 * 864e5 ? { attr: 'data-foco="' + iso + '"', t: SEM[dt(iso).getDay()] + ' ' + dt(iso).getDate() } : null;
    };
    return linhaData(viz(-1), porExtenso(foco), viz(1), foco !== d.hoje);
  },
  paginas: topico => {
    const d = topico.dados, refs = d.dias[focoDieta(d)].refeicoes;
    return [{ nome: 'O dia', f: () => pgDia(refs) }].concat(refs.map(r => ({ nome: r.nome, f: () => pgRefeicao(r) })));
  },
};

document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-foco]');
  if (!b) return;
  DIETA.foco = b.dataset.foco;
  redesenhar();
});
