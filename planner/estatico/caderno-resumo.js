/* A capa: a data e uma linha por tópico, cada uma levando à folha dele. */

/* A próxima refeição, com 45 min de tolerância; depois do jantar, o café de amanhã. */
function proximaRefeicao(d) {
  const agora = new Date(Date.now()), min = agora.getHours() * 60 + agora.getMinutes() - 45;
  const hoje = d.dias[d.hoje].refeicoes, amanha = d.dias[mais(d.hoje, 1)];
  const i = hoje.findIndex(r => +r.hora.slice(0, 2) * 60 + +r.hora.slice(3, 5) >= min);
  if (i >= 0) return { r: hoje[i], i };
  return amanha ? { r: amanha.refeicoes[0], i: 0, dia: mais(d.hoje, 1) } : { r: hoje[hoje.length - 1], i: hoje.length - 1 };
}

/* O que cada tópico traz hoje, numa linha (já em HTML), e a página onde isso está. */
function linhaCapa(t) {
  const d = t.dados;
  if (t.falhou) return { x: 'não saiu hoje' };
  if (t.caderno === 'dieta' && d.dias[d.hoje]) {
    const n = proximaRefeicao(d);
    return { x: (n.dia ? 'Amanhã, ' : '') + esc(n.r.hora + ' · ' + pratoDe(n.r)), p: n.i + 1, dia: n.dia };
  }
  if (t.caderno === 'compras') {
    const c = d.ciclos.find(k => k.inicio >= d.hoje) || d.ciclos[0];
    return { x: (c.inicio === d.hoje ? 'Compra hoje' : 'Compra ' + curto(c.inicio)) + ', para ' + diasDe(c) };
  }
  if (t.caderno === 'album') {
    return { x: esc(['gosto', 'estilo'].map(q => d[q]).filter(Boolean)
      .map(z => z.album + (z.album === z.artista ? '' : ' (' + semParenteses(z.artista) + ')')).join(' e ')) };
  }
  if (t.caderno === 'peso') {
    const s = seriePeso();
    return { x: s.length ? quilos(s[s.length - 1].kg) + ' kg' : 'sem registro' };
  }
  return { x: t.abre ? t.abre.capa : '' };
}

function pgCapa() {
  DIETA.foco = null;
  return '<ol class="b-l">' + EDICAO.topicos.filter(t => !ehCapa(t)).map(t => {
    const l = linhaCapa(t);
    return '<li><button data-ir="' + t.id + ':' + (l.p || 0) + '"' + (l.dia ? ' data-foco="' + l.dia + '"' : '') + '><span class="b-n">' + t.nome
      + '</span><span class="b-x">' + l.x + '</span></button></li>';
  }).join('') + '</ol>';
}

CADERNOS.resumo = { paginas: () => [{ nome: 'Resumo', f: pgCapa }] };
