/* Caderno das Compras: a lista do ciclo numa página só, e a mesma lista no WhatsApp.

   Compra a cada três dias (decisão dele em 2026-11-03). A lista é a soma exata do cardápio
   do ciclo, feita no build — sai igual nos dois builds do dia —, e a quantidade curta de
   cada item também vem pronta de lá. */

const COMPRAS = { ciclo: null };
// emoji só na mensagem, e escrito por código: a página não leva nenhum
const EMOJI = { 'Hortifrúti': '\u{1F96C}', 'Padaria': '\u{1F35E}', 'Açougue e peixaria': '\u{1F969}',
  'Laticínios e frios': '\u{1F9C0}', 'Mercearia': '\u{1F96B}' };
const CARRINHO = '\u{1F6D2}';

function cicloCompras(d) { return d.ciclos[COMPRAS.ciclo === null ? d.padrao : COMPRAS.ciclo] || d.ciclos[0]; }
function secoesDe(c) { return [...new Set(c.itens.map(i => i.secao))]; }
function diasDe(c) { return juntar(c.dias.map(i => SEM[dt(i).getDay()])); }

function textoZap(c) {
  return CARRINHO + ' *COMPRAS · ' + curto(c.inicio) + '*\n_Para ' + diasDe(c) + ' · ' + c.itens.length + ' itens_'
    + secoesDe(c).map(s => '\n\n\n' + (EMOJI[s] || CARRINHO) + ' *' + s.toUpperCase() + '*\n\n'
      + c.itens.filter(i => i.secao === s).map(i => '• ' + i.nome + ': ' + i.qtd).join('\n')).join('');
}

/* Sem o número (aparelho sem token), o WhatsApp abre para escolher a conversa.
   Não usar wa.me: o redirecionamento dele troca os emojis por "\uFFFD". */
function zapLink(c) {
  const numero = numeroZap();
  return 'https://api.whatsapp.com/send?' + (numero ? 'phone=' + numero + '&' : '') + 'text=' + encodeURIComponent(textoZap(c));
}

function pgCompra(c) {
  if (!c.itens.length) return '<p class="vazio">Sem lista para esta compra.</p>';
  return '<div class="merc">' + secoesDe(c).map(s => '<section><div class="rot">' + esc(s) + '</div><ul class="pares">'
    + c.itens.filter(i => i.secao === s).map(i => '<li><span>' + esc(i.nome) + '</span><i>' + esc(i.qtd) + '</i></li>').join('') + '</ul></section>').join('') + '</div>';
}

CADERNOS.compras = {
  acao: topico => {
    const c = cicloCompras(topico.dados);
    return c.itens.length ? '<a class="zapear" href="' + esc(zapLink(c)) + '" target="_blank" rel="noopener">Mandar para o WhatsApp</a>' : '';
  },
  cabeca: topico => {
    const d = topico.dados, c = cicloCompras(d), n = d.ciclos.indexOf(c);
    const viz = i => d.ciclos[i] && d.ciclos[i].itens.length ? { attr: 'data-ciclo="' + i + '"', t: curto(d.ciclos[i].inicio) } : null;
    return linhaData(viz(n - 1), 'Compra de ' + curto(c.inicio) + '<span class="largo">, para ' + diasDe(c) + '</span>', viz(n + 1), false);
  },
  paginas: topico => [{ f: () => pgCompra(cicloCompras(topico.dados)) }],
};

document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-ciclo]');
  if (!b) return;
  COMPRAS.ciclo = +b.dataset.ciclo;
  redesenhar();
});
