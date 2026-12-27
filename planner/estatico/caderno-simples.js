/* Tempo, Treino e Alongamento: uma página de tabelas. O texto já vem escapado do build. */

CADERNOS.tempo = {
  paginas: topico => [{ f: () => '<div class="tres">' + topico.dados.map(p => '<section><div class="rot">' + p.nome + '<span>' + p.faixa
    + '</span></div><table class="horas">' + p.horas.map(h => '<tr><td>' + h.join('</td><td>') + '</td></tr>').join('') + '</table></section>').join('') + '</div>' }],
};

CADERNOS.treino = {
  paginas: topico => [{ f: () => '<ol class="ficha">' + topico.dados.map(([nome, series, reps]) =>
    '<li><b>' + nome + '</b><span>' + series + '</span><span>' + reps + '</span></li>').join('') + '</ol>' }],
};

CADERNOS.alongamento = {
  paginas: topico => [{ f: () => '<div class="duas">' + topico.dados.map(s => '<section><div class="rot">' + s.titulo + '</div><ul class="pares">'
    + s.itens.map(([nome, dose]) => '<li><span>' + nome + '</span><i>' + dose + '</i></li>').join('') + '</ul></section>').join('') + '</div>' }],
};

/* A folha de tarefa: poucos passos curtos, em texto cru. O Xadrez leva o Elo embaixo. */
CADERNOS.tarefa = {
  paginas: topico => [{ f: () => '<ol class="passos">' + topico.dados.passos.map(([oque, detalhe, frases]) => '<li><b>' + esc(oque)
    + '</b><span>' + esc(detalhe) + (frases || []).map(x => '<br><span class="frase" data-falar="' + esc(x) + '">' + esc(x) + '</span>').join('')
    + '</span></li>').join('') + '</ol>' + (topico.dados.elo ? blocoElo() : '') }],
};
