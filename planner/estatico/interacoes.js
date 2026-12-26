/* O que ele toca nas folhas: avançar, o Elo, o pedido de estilo e a frase em voz alta.
   O envio para o Worker mora em estado.js. */

/* O botão nasce apertado quando o registro de hoje já existe. */
function apertado(avancar) {
  const v = valorDo(avancar.secao, avancar.chave);
  return !!v && (avancar.secao !== 'dominio' || v.dia === EDICAO.iso);
}

/* É isto que avança o plano, nunca o calendário. O segundo toque grava false e desfaz. */
document.addEventListener('click', ev => {
  const b = ev.target.closest('[data-avancar]');
  if (!b) return;
  const a = EDICAO.topicos[+b.dataset.avancar].abre.avancar;
  gravarEstado(a.secao, a.chave, apertado(a) ? false : a.valor);
});

function blocoElo() {
  const s = Object.entries(ESTADO.elo || {}).filter(([, v]) => v).sort(), u = s[s.length - 1];
  let curva = '';
  if (s.length > 1) {
    const v = s.map(x => +x[1]), lo = Math.min(...v), hi = Math.max(...v);
    const p = v.map((k, i) => [8 + i / (v.length - 1) * 284, 8 + (hi - k) / (hi - lo || 1) * 54]);
    curva = '<svg class="elo" viewBox="0 0 300 84" role="img" aria-label="curva do Elo"><polyline points="' + p.map(a => a.join()).join(' ')
      + '" fill="none" stroke="currentColor" stroke-width="1.8"/>' + p.map(a => '<circle cx="' + a[0] + '" cy="' + a[1] + '" r="3" fill="currentColor"/>').join('')
      + '<text x="0" y="82">' + ddmm(s[0][0]) + '</text><text x="300" y="82" text-anchor="end">' + ddmm(u[0]) + '</text></svg>';
  }
  return '<div class="bloco inteiro"><h4>Seu Elo</h4>' + (u ? '<p class="destaque">' + esc(u[1]) + '</p>' : '') + curva
    + '<p class="campo"><input type="text" inputmode="numeric" id="elo-valor" placeholder="' + esc(u ? u[1] : 1200)
    + '" aria-label="Elo de hoje"><button type="button" data-elo>Anotar</button></p></div>';
}

document.addEventListener('click', ev => {
  if (!ev.target.closest('[data-elo]')) return;
  const elo = parseInt(document.getElementById('elo-valor').value.replace(/\D/g, ''), 10);
  if (!(elo >= 100 && elo <= 3500)) return avisar('Elo inválido.');
  gravarEstado('elo', EDICAO.iso, elo);
});

/* Álbum: o estilo pedido vale a partir da edição de amanhã. */
document.addEventListener('click', async ev => {
  if (!ev.target.closest('[data-pedir]')) return;
  const estilo = document.getElementById('estilo-valor').value.trim();
  if (estilo.length < 2) return avisar('Escreva um estilo.');
  if (await gravarEstado('estilo', 'pedido', { dia: EDICAO.iso, estilo })) {
    dadosDe('album').pendente = estilo;
    redesenhar();
    avisar('Pedido: ' + estilo);
  }
});

/* Inglês, trilha da fala: o navegador lê a expressão em voz alta, offline e sem custo. */
document.addEventListener('click', ev => {
  const frase = ev.target.closest('[data-falar]');
  if (!frase || !window.speechSynthesis) return;
  const fala = new SpeechSynthesisUtterance(frase.dataset.falar);
  fala.lang = 'en-US';
  fala.rate = 0.95;
  window.speechSynthesis.cancel();
  window.speechSynthesis.speak(fala);
});
