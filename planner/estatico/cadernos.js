/* Os cadernos: tópicos com diagramação própria.

   Cada caderno se registra em CADERNOS com:
     paginas(topico) -> [{ nome, f: () => html, depois?: corpo => void, rola? }]
     cabeca?(topico) -> linha sob o cabeçalho (ex.: a data da Dieta); sem ela, vai o `abre`
     acao?(topico)   -> botão no cabeçalho
   Os dados vêm do build em topico.dados; o que ele registra vem de ESTADO (estado.js). */

const CADERNOS = {};

const SEM = ['dom', 'seg', 'ter', 'qua', 'qui', 'sex', 'sáb'];
const SEMANA = ['domingo', 'segunda-feira', 'terça-feira', 'quarta-feira', 'quinta-feira', 'sexta-feira', 'sábado'];
const MESES = ['janeiro', 'fevereiro', 'março', 'abril', 'maio', 'junho', 'julho', 'agosto', 'setembro', 'outubro', 'novembro', 'dezembro'];
const esc = s => String(s === undefined || s === null ? '' : s).replace(/[&<>"]/g, c => ({ '&': '&amp;', '<': '&lt;', '>': '&gt;', '"': '&quot;' }[c]));
const dt = iso => new Date(iso + 'T12:00:00');
const mais = (iso, n) => { const d = dt(iso); d.setDate(d.getDate() + n); return d.toISOString().slice(0, 10); };
const ddmm = iso => iso.slice(8, 10) + '/' + iso.slice(5, 7);
const curto = iso => SEM[dt(iso).getDay()] + ' ' + ddmm(iso);
const nf = (n, c = 1) => Number(n).toLocaleString('pt-BR', { minimumFractionDigits: c, maximumFractionDigits: c });
const maiusc = s => s.charAt(0).toUpperCase() + s.slice(1);
const juntar = l => l.length < 2 ? l.join('') : l.slice(0, -1).join(', ') + ' e ' + l[l.length - 1];
const porExtenso = iso => maiusc(SEMANA[dt(iso).getDay()]) + ', ' + dt(iso).getDate() + ' de ' + MESES[dt(iso).getMonth()];
function dadosDe(id) { const t = EDICAO.topicos.find(x => x.id === id && x.caderno); return t ? t.dados : null; }

/* A linha de data de jornal: vizinho, o dia do centro (vermelho fora de hoje), vizinho. */
function linhaData(antes, centro, depois, fora) {
  const b = (x, seta) => x ? '<button ' + x.attr + '>' + (seta < 0 ? '‹ ' : '') + x.t + (seta > 0 ? ' ›' : '') + '</button>' : '<span></span>';
  return '<div class="ldata">' + b(antes, -1) + '<strong' + (fora ? ' class="fora"' : '') + '>' + centro + '</strong>' + b(depois, 1) + '</div>';
}
