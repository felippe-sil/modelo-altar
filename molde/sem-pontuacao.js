/* REGRA DA CASA (Alemão, 17/11/2026): NUNCA vírgula nem ponto na legenda, em nenhum padrão.
   Carregar no index.html DEPOIS do comp.js:  <script src="sem-pontuacao.js"></script>
   Depois que a composição está montada (window.__ready), tira "," e "." de todo texto da tela, MENOS entre dígitos
   (R$ 29,90 · 1.000 · 2.5x continuam). "?" e "!" ficam. Reticências somem. Vale para HTML e para texto em SVG.
   Exceção pontual (ex.: um site "loja.com.br" escrito na tela): pôr o elemento com a classe "com-pontuacao". */
(function () {
  const RX = /(?<!\d)[.,]+|[.,]+(?!\d)/g;
  function limpa(raiz) {
    const w = document.createTreeWalker(raiz, NodeFilter.SHOW_TEXT, {
      acceptNode: (n) => (n.parentElement && (n.parentElement.closest('script,style,.com-pontuacao')) ? NodeFilter.FILTER_REJECT : NodeFilter.FILTER_ACCEPT),
    });
    const nos = []; while (w.nextNode()) nos.push(w.currentNode);
    nos.forEach((n) => { const t = n.nodeValue.replace(RX, ''); if (t !== n.nodeValue) n.nodeValue = t; });
  }
  window.semPontuacao = limpa;
  window.__ready = Promise.resolve(window.__ready).then((v) => { limpa(document.body); return v; });
})();
