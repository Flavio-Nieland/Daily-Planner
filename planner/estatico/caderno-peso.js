/* Caderno do Peso: o peso atual, o registro e a curva, numa página só.

   A série sai de ESTADO.peso — a do build mais a viva do Worker —, então o peso gravado
   agora entra na curva agora. */

const PESO = { msg: '' };

function seriePeso() {
  return Object.entries(ESTADO.peso || {})
    .map(([data, v]) => ({ data, kg: v && typeof v === 'object' ? +v.kg : +v }))
    .filter(p => /^\d{4}-\d{2}-\d{2}$/.test(p.data) && isFinite(p.kg) && p.kg > 0)
    .sort((a, b) => (a.data < b.data ? -1 : 1));
}

function metaPeso(dados) {
  const v = +valorDo('medida', 'meta:peso');
  return isFinite(v) && v > 0 ? v : dados.meta;
}

const quilos = v => nf(v).replace(',0', '');

function pgPeso(dados) {
  const s = seriePeso(), u = s[s.length - 1];
  return '<div class="pz-topo"><p class="pz-n">' + (u ? quilos(u.kg) + ' kg' : '—') + '</p><div class="pz-reg">'
    + '<button type="button" data-delta="-0.1" aria-label="menos 100 gramas">−</button>'
    + '<input id="peso-valor" inputmode="decimal" value="' + (u ? nf(u.kg) : '') + '" placeholder="70,0" aria-label="peso de hoje em quilos" data-dia="' + dados.hoje + '">'
    + '<button type="button" data-delta="0.1" aria-label="mais 100 gramas">+</button>'
    + '<button type="button" id="peso-gravar" class="cheio">Gravar</button><span id="peso-aviso" role="status">' + PESO.msg + '</span></div></div>'
    + '<div class="grafico" id="grafico"></div>';
}

function montarGrafico(dados) {
  const caixa = document.getElementById('grafico');
  if (!caixa) return;
  const pts = seriePeso(), meta = metaPeso(dados);
  if (!pts.length) { caixa.innerHTML = '<p class="vazio">Sem medidas ainda.</p>'; return; }
  // o desenho usa o tamanho que sobrou na folha, para o gráfico ocupar o resto
  const cel = CELULAR.matches, W = cel ? 360 : Math.max(500, caixa.clientWidth), H = cel ? 260 : Math.max(110, caixa.clientHeight);
  const ml = 46, mr = 16, mt = 16, mb = 30;
  const vals = pts.map(p => p.kg);
  let lo = Math.min(...vals, meta), hi = Math.max(...vals, meta);
  lo = Math.floor((lo - 0.4) * 2) / 2; hi = Math.ceil((hi + 0.4) * 2) / 2;
  // pedido dele (2026-11-04): pontos equidistantes, sem proporção de datas — a data fica no eixo e na dica
  const X = i => pts.length < 2 ? (ml + W - mr) / 2 : ml + 8 + i / (pts.length - 1) * (W - ml - mr - 16);
  const Y = v => mt + (hi - v) / (hi - lo) * (H - mt - mb);
  const xy = pts.map((p, i) => [X(i), Y(p.kg)]);
  let g = '';
  for (let v = lo; v <= hi + 1e-9; v += 0.5) {
    const y = Y(v), inteiro = Math.abs(v - Math.round(v)) < 1e-9;
    g += '<line x1="' + ml + '" x2="' + (W - mr) + '" y1="' + y + '" y2="' + y + '" stroke="' + (inteiro ? '#c6bb9d' : '#e4dcc6') + '"/>';
    if (inteiro) g += '<text class="eixo" x="' + (ml - 8) + '" y="' + (y + 4) + '" text-anchor="end">' + v + ' kg</text>';
  }
  const passo = Math.max(1, Math.ceil(pts.length / (cel ? 4 : 8)));
  pts.forEach((p, i) => {
    if (i % passo === 0) g += '<text class="eixo" x="' + X(i) + '" y="' + (H - 8) + '" text-anchor="middle">' + ddmm(p.data) + '</text>';
  });
  g += '<line class="alvo" x1="' + ml + '" x2="' + (W - mr) + '" y1="' + Y(meta) + '" y2="' + Y(meta) + '" stroke="#8a2417" stroke-width="1" stroke-dasharray="1 4"/>'
    + '<text class="eixo" x="' + (W - mr) + '" y="' + (Y(meta) - 5) + '" text-anchor="end" fill="#8a2417">alvo ' + quilos(meta) + ' kg</text>';
  // mais de 7 dias sem pesar não é "peso estável": o trecho vira pontilhado
  for (let i = 1; i < pts.length; i++) {
    const buraco = Math.round((dt(pts[i].data) - dt(pts[i - 1].data)) / 864e5) > 7;
    g += '<line x1="' + xy[i - 1][0] + '" y1="' + xy[i - 1][1] + '" x2="' + xy[i][0] + '" y2="' + xy[i][1]
      + '" stroke="#141209" ' + (buraco ? 'stroke-dasharray="1 5" opacity=".6"' : 'stroke-width="1.8"') + '/>';
  }
  g += xy.map(([x, y], i) => '<circle cx="' + x + '" cy="' + y + '" r="' + (i === xy.length - 1 ? 4.5 : 3.4)
    + '" fill="' + (i === xy.length - 1 ? '#141209' : '#fcf9f1') + '" stroke="#141209" stroke-width="1.6"/>').join('');
  g += '<circle class="foco" r="7" fill="none" stroke="#8a2417" stroke-width="2" visibility="hidden"/>'
    + '<rect class="sensor" x="' + ml + '" y="0" width="' + (W - ml - mr) + '" height="' + H + '" fill="transparent"/>';
  caixa.innerHTML = '<svg viewBox="0 0 ' + W + ' ' + H + '" role="img" aria-label="curva do peso, ' + pts.length
    + (pts.length === 1 ? ' registro' : ' registros') + '">' + g + '</svg><div class="dica" id="dica"></div>';

  const svg = caixa.querySelector('svg'), dica = caixa.querySelector('.dica'), foco = svg.querySelector('.foco');
  function mostrar(clientX) {
    const r = svg.getBoundingClientRect(), x = (clientX - r.left) / r.width * W;
    let i = 0;
    xy.forEach(([px], n) => { if (Math.abs(px - x) < Math.abs(xy[i][0] - x)) i = n; });
    const p = pts[i], escala = svg.clientWidth / W;
    foco.setAttribute('cx', xy[i][0]); foco.setAttribute('cy', xy[i][1]); foco.setAttribute('visibility', 'visible');
    dica.innerHTML = '<b>' + nf(p.kg) + ' kg</b><span>' + SEMANA[dt(p.data).getDay()] + ', ' + ddmm(p.data) + '/' + p.data.slice(0, 4) + '</span>';
    dica.style.display = 'block';
    const meia = dica.offsetWidth / 2;
    dica.style.left = Math.min(Math.max(xy[i][0] * escala, meia), caixa.clientWidth - meia) + 'px';
    dica.style.top = (xy[i][1] * escala) + 'px';
  }
  const sensor = svg.querySelector('.sensor');
  sensor.addEventListener('mousemove', ev => mostrar(ev.clientX));
  sensor.addEventListener('touchstart', ev => mostrar(ev.touches[0].clientX), { passive: true });
  sensor.addEventListener('mouseleave', () => { dica.style.display = 'none'; foco.setAttribute('visibility', 'hidden'); });
}

CADERNOS.peso = {
  paginas: topico => [{ f: () => pgPeso(topico.dados), depois: () => { montarGrafico(topico.dados); PESO.msg = ''; } }],
};

document.addEventListener('click', async ev => {
  const b = ev.target.closest('[data-delta],#peso-gravar');
  if (!b) return;
  const campo = document.getElementById('peso-valor');
  if (b.dataset.delta) {
    const v = parseFloat((campo.value || '0').replace(',', '.')) || 0;
    campo.value = nf(Math.round((v + +b.dataset.delta) * 10) / 10);
    return;
  }
  const aviso = document.getElementById('peso-aviso');
  const kg = parseFloat((campo.value || '').replace(',', '.'));
  if (!isFinite(kg) || kg <= 20 || kg > 300) { aviso.textContent = 'Peso inválido.'; return; }
  b.disabled = true;
  aviso.textContent = 'gravando…';
  const valor = { kg: Math.round(kg * 10) / 10, em: new Date().toISOString() };
  try {
    await gravarNoWorker('peso', campo.dataset.dia, valor);
    aplicarLocal('peso', campo.dataset.dia, valor);
    PESO.msg = 'Gravado';
    redesenhar();
  } catch (erro) {
    aviso.textContent = 'Não gravou: ' + erro.message;
    b.disabled = false;
  }
});
