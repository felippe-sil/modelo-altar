/* MODELO 20 ALTAR (aprovado 11/12/2026, nome do Alemão) · legenda tipográfica vermelha de pregação
   Os efeitos e o comp.js estão explicados no estilo.md.
   Só legenda e efeitos: a cor e o cenário do vídeo ficam os do cliente.

   Uso no comp.js:  const L = RefTeo(M, main, BLOCOS, { pb: [[a, b], ...] });
   palavra@segundo = tempo da FALA (Whisper medium) · _ = espaço dentro do token
   BLOCOS (um por frase, nunca dois na tela):
     { m: 'dest', w: 'cruz@2.02', ap: ['e@0 o@.2 poste@.42'], dp: ['de@3.1'], fx: 'digita'|'emb'|'col', faixa: true }
          E1 destaque vermelho (Anton, brilho) no peito · E2 apoio pequeno colado: ap em cima à esquerda, dp embaixo à direita
          fx: digita (letra por letra) · emb (E6: símbolos que viram letra) · col (E5: >PALAVRA< digitando, colchetes saem no fim)
          faixa: E9 faixa vermelha desfocada sobe e revela o destaque
     { m: 'corr', l: ['por@2.3 isso', 'que@2.7 se@2.8'], lado }   E3 minúscula empilhada, cada palavra nasce desfocada
     { m: 'pilha', l: [...], lado }                               E4 caixa alta pequena empilhada
     { m: 'emb', l: [...], lado }                                 E6 minúscula branca embaralhada (símbolos que viram letra)
     { m: 'peq', l: ['morte@0.15 e@0.90 morte@1.25 de@1.60'], w: 'cruz@1.95', lado: 'dir', y: 820 }
          legenda pequena de plano aberto: frase branca + palavra-chave vermelha um pouco maior, colada embaixo, no lado vazio
     { m: 'pix', l: ['dia@19.38', 'após@20.12', 'dia@21.22'] }    E8 três partes em letra pixelada, uma em cada lugar
          tras: [1] = essa parte passa ATRÁS da pessoa (recorte_seq.py → media/<plano>_cut + media/cuts.js)
     { m: 'esp', l: ['dia@37.64 após@38.08'], w: 'dia@38.86' }    E10 frase espaçada branca com o destaque vermelho atrás
   lado: 'esq' | 'dir' | 'meio' | (padrão) o lado vazio, oposto ao rosto · y: centro do bloco em px (opcional) · ate: s (opcional)
   o.pb: trechos em preto e branco (E7), de corte a corte */
function RefTeo(M, main, BLOCOS, o = {}) {
  const FPS = 30, F = t => Math.round(t * FPS), DUR = window.DUR;
  const SH = window.SHOTS || [], RO = window.ROSTO || {};
  const rostoEm = t => { const s = SH.find(([, a, b]) => t >= a && t < b); if (!s || !RO[s[0]]) return null; const r = RO[s[0]]; return r[Math.max(0, Math.min(r.length - 1, Math.round((t - s[1]) * FPS)))] || null; };
  const host = document.createElement('div'); host.id = 'rt'; main.appendChild(host);
  const CUTS = window.CUTS || {}, cutSet = Object.fromEntries(Object.entries(CUTS).map(([s, c]) => [s, new Set(c.f)]));
  let tras = null;
  if (Object.keys(CUTS).length) {
    const MEDIA = window.MEDIA || 'media';
    const plate = document.createElement('img'); plate.className = 'rtplate'; plate.alt = '';
    tras = document.createElement('div'); tras.className = 'rttras';
    const cut = document.createElement('img'); cut.className = 'rtcut'; cut.alt = '';
    main.insertBefore(plate, host); main.insertBefore(tras, host); main.insertBefore(cut, host);
    const _seek = window.__seek;
    window.__seek = async (t) => {
      await _seek(t);
      const s = Object.keys(CUTS).find(k => cutSet[k].has(Math.round((t - CUTS[k].a) * FPS)));
      if (!s) { plate.style.visibility = cut.style.visibility = 'hidden'; return; }
      const i = Math.round((t - CUTS[s].a) * FPS), src = `${MEDIA}/${s}_cut/${i}.webp`, psrc = `${MEDIA}/${s}_cut/p${i}.jpg`;
      const ld = [];
      if (cut.getAttribute('src') !== src) { cut.src = src; ld.push(cut.decode().catch(() => {})); }
      if (plate.getAttribute('src') !== psrc) { plate.src = psrc; ld.push(plate.decode().catch(() => {})); }
      await Promise.all(ld);
      plate.style.visibility = cut.style.visibility = 'visible';
    };
  }
  const R = []; const clk = {}; let cur = 0;
  Object.defineProperty(clk, 't', { get: () => cur, set: t => { cur = t; const fr = Math.floor(t * FPS + 1e-3); for (const r of R) r(fr); } });
  M.tl.fromTo(clk, { t: 0 }, { t: DUR, duration: DUR, ease: 'none', immediateRender: false, lazy: false }, 0);
  const cl = (v, a, b) => Math.max(a, Math.min(b, v));
  const hash = a => { const x = Math.sin(a * 127.1 + 311.7) * 43758.5453; return x - Math.floor(x); };
  const SIMB = '*$+#&/\\=<>~%-!';
  const MARG = 100, ZTOP = 300, ZBASE = 1400, LARG = 800;   // LARG: destaque centrado até x 940 (coluna dos botões começa em 960)

  const parse = s => s.trim().split(/\s+/).map(tok => {
    const m = tok.match(/^(.+)@([\d.]+)$/); if (!m) throw new Error('RefTeo: palavra sem tempo: ' + tok);
    return { txt: m[1].replace(/_/g, ' '), t: +m[2] };
  });
  const linhasDe = l => (Array.isArray(l) ? l : [l]).filter(Boolean).map(parse);
  const ap = w => F(w.t) - 1;
  const $ = (tag, cls, txt) => { const e = document.createElement(tag); if (cls) e.className = cls; if (txt != null) e.textContent = txt; return e; };

  /* lado vazio: oposto ao rosto; abaixo do queixo */
  const lugar = (b, t) => {
    const r = rostoEm(t + .1);
    let lado = b.lado;
    if (!lado) lado = r ? (r[0] + r[2] / 2 > 560 ? 'esq' : 'dir') : 'esq';
    const queixo = r ? r[1] + r[3] : 760;
    return { lado, queixo, r };
  };

  /* letras em spans (para digitar e embaralhar) */
  const letras = (el, txt) => [...txt].map(ch => { const s = $('span', 'rtc', ch); s.dataset.c = ch; el.appendChild(s); return s; });
  const digita = (spans, f0, f1) => {   // revela as letras igualmente entre f0 e f1
    const n = spans.length, fr = spans.map((_, i) => f0 + Math.floor((f1 - f0) * i / Math.max(1, n)));
    R.push(f => spans.forEach((s, i) => { s.style.opacity = f >= fr[i] ? 1 : 0; }));   // opacidade (visibility no filho furava o M.show do bloco)
    return fr[n - 1];
  };
  const embaralha = (spans, f0, f1) => {   // todas aparecem como símbolo em f0 e viram letra da esquerda para a direita até f1
    const n = spans.length, fr = spans.map((_, i) => f0 + 2 + Math.floor((f1 - f0 - 2) * (i + 1) / n));
    R.push(f => spans.forEach((s, i) => {
      const c = s.dataset.c;
      s.style.opacity = f >= f0 ? 1 : 0;
      s.textContent = (f >= fr[i] || c === ' ') ? c : SIMB[Math.floor(hash(i * 7.3 + Math.floor(f / 2) * 1.7 + n) * SIMB.length)];
    }));
    return fr[n - 1];
  };
  const nasce = (el, f, fe) => {   // E3: nasce desfocada e fica nítida (5 quadros)
    M.kf(el, 'opacity', [[f, 0], [f + 3, 1, 'softLand'], [Math.max(f + 4, fe - 1), 1], [Math.max(f + 5, fe), 0]]);
    M.kf(el, '--b', [[f, 14], [f + 6, 0, 'softLand']], { fmt: v => v + 'px' });
  };
  const aparece = (el, f, fe) => M.kf(el, 'opacity', [[f, 0], [f + 1, 1], [Math.max(f + 2, fe - 1), 1], [Math.max(f + 3, fe), 0]]);

  /* bloco com linhas de palavras (corr, pilha, emb) */
  const linhas = (b, cls, modo, f0, fe) => {
    const L = linhasDe(b.l), ws = L.flat();
    const { lado, queixo } = lugar(b, ws[0].t);
    const el = $('div', 'rtb ' + cls + ' ' + lado);
    L.forEach(lw => {
      const ln = $('div', 'rtl');
      lw.forEach((w, i) => {
        if (i) ln.appendChild(document.createTextNode(' '));
        const s = $('span', 'rtw'); ln.appendChild(s);
        if (modo === 'emb') { const sp = letras(s, w.txt); embaralha(sp, ap(w), ap(w) + 12); aparece(s, ap(w), fe); }
        else if (modo === 'pilha') { s.textContent = w.txt; aparece(s, ap(w), fe); }
        else { s.textContent = w.txt; nasce(s, ap(w), fe); }
      });
      el.appendChild(ln);
    });
    const alt = L.length * (cls === 'corr' ? 62 : 46);
    const y = b.y || cl(queixo + 230, 900, ZBASE - alt / 2 - 20);
    el.style.top = Math.round(y - alt / 2) + 'px';
    host.appendChild(el); M.show(el, f0, fe);
    M.mark(f0, 'sfx', (modo === 'emb' ? 'glitch:' : 'clique_sub:') + ws.map(w => w.txt).join(' '));
    return el;
  };

  /* E2 colado no destaque: a tinta do apoio encosta na tinta da palavra grande (medida no canvas quando as fontes carregam).
     Só "antes" → centralizado em cima. "antes" + "depois" → antes começa na 1ª letra, depois termina na última (Alemão 10/12). */
  const c2d = document.createElement('canvas').getContext('2d');
  const mede = (font, txt, ls = 0) => { c2d.font = font; if ('letterSpacing' in c2d) c2d.letterSpacing = ls + 'px'; const m = c2d.measureText(txt); if ('letterSpacing' in c2d) c2d.letterSpacing = '0px'; return m; };
  const base = (m, L) => (L - (m.fontBoundingBoxAscent + m.fontBoundingBoxDescent)) / 2 + m.fontBoundingBoxAscent;   // baseline dentro da caixa da linha
  const cola = (txt, tam, apEl, apL, tA, dpEl, dpL, tD, centro, forca, lay) => {
    let ok = false;
    R.push(() => {
      const fB = `${tam}px "RT Anton"`, fA = `700 ${tA}px "RT Helv"`, fD = `700 ${tD}px "RT Helv"`;
      if (ok || !document.fonts || !document.fonts.check(fB) || !document.fonts.check(fA)) return; ok = true;
      const mb = mede(fB, txt, -.005 * tam), Lb = .86 * tam, bB = base(mb, Lb);
      const capB = mede(fB, 'H').actualBoundingBoxAscent, capTop = bB - capB;
      const topo = bB - mb.actualBoundingBoxAscent, pe = bB + Math.max(0, mb.actualBoundingBoxDescent);
      const gap = Math.round(tam * .045), LA = .92 * tA, LD = .92 * tD, lsA = -.09 * tA, lsD = -.09 * tD;
      const inkL = -mb.actualBoundingBoxLeft, inkR = mb.actualBoundingBoxRight, inkW = inkR - inkL;
      const esqB = inkL, dirB = mb.width - inkR;   // folga entre a caixa e a tinta
      const ms = (L, f, ls) => L.map(s => mede(f, s, ls)), maisLarga = A => A.reduce((a, m) => (m.width > a.width ? m : a));
      if (lay === 'embaixo') {   // antes e depois na MESMA linha logo embaixo da palavra grande, mesmo tamanho: antes no começo, depois no fim (Alemão 10/12, "e CRUCIFICAR o nosso eu")
        const linha = (el, L, f, ls, Lh, dir) => {
          el.classList.add('livre'); if (dir) el.classList.add('dir');
          const m = mede(f, L[0], ls), cap = mede(f, 'H').actualBoundingBoxAscent;
          el.style.top = Math.round(pe + gap - (base(m, Lh) - cap)) + 'px';
          el.style.left = Math.round(dir ? inkR - maisLarga(ms(L, f, ls)).actualBoundingBoxRight : inkL + m.actualBoundingBoxLeft) + 'px';
        };
        if (apEl) linha(apEl, apL, fA, lsA, LA, false);
        if (dpEl) linha(dpEl, dpL, fD, lsD, LD, true);
        return;
      }
      if (lay === 'lados' || lay === 'cantos') {
        /* apoio POR CIMA da palavra grande, em lugares certos (ref.):
           lados  = "VAI TE / A UNÇÃO / TIRAR DO": antes no meio da altura, colado no começo; depois um pouco abaixo, colado no fim
           cantos = "UMA IRA / SANTA / DENTRO DO TEU CORAÇÃO": antes no canto de cima à esquerda (a última linha pega o topo da palavra),
                    depois no canto de baixo à direita (a 1ª linha pega a base da palavra) */
        if (apEl) {
          apEl.classList.add('livre');
          const MA = ms(apL, fA, lsA), bA = base(MA[0], LA), capA = mede(fA, 'H').actualBoundingBoxAscent, n = MA.length;
          const b1 = lay === 'lados' ? capTop + .45 * capB - ((n - 1) * LA + capA) / 2 + capA : capTop + .1 * capB - (n - 1) * LA;
          apEl.style.top = Math.round(b1 - bA) + 'px';
          apEl.style.left = Math.round(inkL - (lay === 'lados' ? .015 * inkW : 0) + MA[0].actualBoundingBoxLeft) + 'px';
        }
        if (dpEl) {
          dpEl.classList.add('livre', lay === 'lados' ? 'dir' : 'esq');
          const MD = ms(dpL, fD, lsD), bD = base(MD[0], LD), capD = mede(fD, 'H').actualBoundingBoxAscent, n = MD.length, w = maisLarga(MD);
          const b1 = lay === 'lados' ? capTop + .6 * capB - ((n - 1) * LD + capD) / 2 + capD : bB - .18 * capB + capD;
          dpEl.style.top = Math.round(b1 - bD) + 'px';
          dpEl.style.left = Math.round((lay === 'lados' ? inkR + .015 * inkW : inkR - .03 * inkW) - w.actualBoundingBoxRight) + 'px';
        }
        return;
      }
      // apoio largo (mais de 60 % do destaque) centraliza; curto se prende nas pontas (Alemão 10/12: "a / LEMBRAR / da cruz" nas pontas, "vai ter que / NEGAR / a si mesmo" centralizado)
      const larg = (L, f, ls) => Math.max(...L.map(s => mede(f, s, ls).width));
      const largo = (L, f, ls) => forca === 'centro' || (forca !== 'pontas' && larg(L, f, ls) > .6 * inkW);
      if (apEl && !centro && largo(apL, fA, lsA)) { centro = true; apEl.classList.add('centro'); }
      const dpCentro = dpEl && largo(dpL, fD, lsD); if (dpCentro) dpEl.classList.add('centro');
      if (apEl) {
        const ma = mede(fA, apL[apL.length - 1], lsA), bA = base(ma, LA);
        apEl.style.bottom = Math.round(Lb - (topo - gap) - (LA - bA - Math.max(0, ma.actualBoundingBoxDescent))) + 'px';
        if (!centro) { const m1 = mede(fA, apL[0], lsA); apEl.style.left = Math.round(esqB + m1.actualBoundingBoxLeft) + 'px'; }
      }
      if (dpEl) {
        const md = mede(fD, dpL[0], lsD), bD = base(md, LD), mu = mede(fD, dpL[dpL.length - 1], lsD);
        dpEl.style.top = Math.round(pe + gap - (bD - md.actualBoundingBoxAscent)) + 'px';
        if (!dpCentro) dpEl.style.right = Math.round(dirB - (mu.width - mu.actualBoundingBoxRight)) + 'px';
      }
    });
  };
  const maiusc = lns => lns.map(lw => lw.map(w => w.txt.toUpperCase()).join(' '));
  const apoio = (lns, cls, tamA, fe) => {
    const d = $('div', 'rtap ' + cls); d.style.fontSize = tamA + 'px';
    lns.forEach(lw => { const ln = $('div', 'rtl'); lw.forEach((w, i) => { if (i) ln.appendChild(document.createTextNode(' ')); const s = $('span', 'rtw', w.txt.toUpperCase()); ln.appendChild(s); nasce(s, ap(w), fe); }); d.appendChild(ln); });
    return d;
  };

  /* E1 destaque vermelho (+ E2 apoio, E5 colchetes, E6 embaralhado, E9 faixa) */
  const destaque = (b, f0, fe) => {
    const W = parse(b.w), AP = linhasDe(b.ap), DP = linhasDe(b.dp), ws = [...AP.flat(), ...W, ...DP.flat()];
    const { queixo } = lugar(b, ws[0].t);
    const txt = W.map(w => w.txt).join(' ').toUpperCase();
    const el = $('div', 'rtb dest');
    const tam = Math.round(Math.min(o.destTam || 250, LARG / ((txt.length + (b.fx === 'col' ? 2 : 0)) * .5)));   // cabe entre as colunas (botões do app à direita)
    const tamA = Math.round(cl(tam * .33, 54, 88));   // apoio ~1/3 do destaque (Alemão 10/12: "estão minúsculos")
    const kAp = L => { const n = L.flat().map(w => w.txt).join(' ').length; return n <= 2 ? 1.4 : n <= 5 ? 1.2 : 1; };   // apoio de uma letra ou palavra curta cresce um pouco (Alemão 10/12)
    const lay = b.lay, tA = lay === 'embaixo' ? Math.round(tamA * 1.15) : Math.round(tamA * kAp(AP)), tD = lay === 'embaixo' ? tA : Math.round(tamA * kAp(DP));   // embaixo: os dois do mesmo tamanho
    const cx = $('div', 'rtcx'); el.appendChild(cx);
    const big = $('div', 'rtbig' + (b.faixa ? ' revela' : '')); big.style.fontSize = tam + 'px'; cx.appendChild(big);
    const centro = !DP.length && !lay;
    const apEl = AP.length ? cx.appendChild(apoio(AP, 'antes' + (centro ? ' centro' : ''), tA, fe)) : null;
    const dpEl = DP.length ? cx.appendChild(apoio(DP, 'depois', tD, fe)) : null;
    cola(txt, tam, apEl, maiusc(AP), tA, dpEl, maiusc(DP), tD, centro && b.alinha !== 'pontas', b.alinha, lay);
    const fd = ap(W[0]);
    const fFim = Math.max(fd + 6, Math.min(F(W[W.length - 1].t + .5), (W.length > 1 ? F(W[W.length - 1].t) + 10 : fd + Math.min(14, 3 + txt.length * 2))));
    if (b.fx === 'col') {
      const a = $('span', 'rtcol', '>'), z = $('span', 'rtcol', '<'); big.appendChild(a); const sp = letras(big, txt); big.appendChild(z);
      const fim = digita(sp, fd, fFim);
      R.push(f => sp.forEach(x => { x.style.display = +x.style.opacity ? '' : 'none'; }));   // E5: os colchetes abraçam só o que já foi digitado (cresce do centro, como na referência)
      R.push(f => { a.style.opacity = z.style.opacity = f >= fd ? 1 : 0; a.style.display = z.style.display = f < fim + 4 ? '' : 'none'; });
    } else if (b.fx === 'emb') embaralha(letras(big, txt), fd, fFim + 4);
    else if (b.faixa) {   /* E9 (ref. "DENTRO" 33,4 s e "MAIS" 38,1 s): não existe faixa separada. A PRÓPRIA palavra sobe de baixo, tão desfocada
                             que parece uma faixa vermelha, e vai ficando nítida enquanto freia, num movimento só (Alemão 11/12: "não tá contínuo") */
      big.classList.remove('revela'); big.textContent = txt;
      M.enter(big, { at: fd - 6, frames: 14, from: { y: 190, opacity: 0, blur: 26 }, ease: 'softInOut', fadeFrames: 4, smear: { axis: 'y', px: 120, frames: 8 } });
    } else digita(letras(big, txt), fd, fFim);
    const y = b.y || cl(queixo + 280, 950, 1250);
    host.appendChild(el);
    el.style.top = Math.round(y) + 'px';
    M.show(el, f0, fe);
    if (b.faixa) M.mark(fd - 6, 'sfx', 'whoosh_rapido:faixa');
    M.mark(fd, 'sfx', (b.fx === 'emb' ? 'glitch:' : 'tick:') + txt);
    return el;
  };

  /* legenda pequena de plano aberto (muito cenário): frase branca em caixa alta e a palavra-chave um pouco maior em vermelho,
     no mesmo estilo, colada embaixo, alinhada no lado vazio (Alemão 10/12, abertura do 1º teste: destaque grandão só com a câmera fechada) */
  const peq = (b, f0, fe) => {
    const L = linhasDe(b.l), W = parse(b.w), lado = b.lado || 'dir';
    const t1 = o.peqTam || 54, t2 = Math.round(t1 * 1.8);   // chave em Anton vermelho (Alemão 10/12: "mais grosso, no estilo dos destaques")
    const el = $('div', 'rtb peq ' + lado);
    const fr = apoio(L, 'frase', t1, fe); fr.classList.remove('rtap'); el.appendChild(fr);
    const kw = apoio([W], 'chave', t2, fe); kw.classList.remove('rtap'); el.appendChild(kw);
    let ok = false;
    R.push(() => {
      const fA = `700 ${t1}px "RT Helv"`, fK = `${t2}px "RT Anton"`;
      if (ok || !document.fonts || !document.fonts.check(fA) || !document.fonts.check(fK)) return; ok = true;
      const ult = maiusc(L).pop(), kt = maiusc([W])[0];
      const ma = mede(fA, ult, -.09 * t1), mk = mede(fK, kt, -.005 * t2), La = .92 * t1, Lk = .86 * t2;
      const bA = base(ma, La), bK = base(mk, Lk), gap = Math.round(t1 * .14);
      kw.style.marginTop = Math.round(gap - (La - bA - Math.max(0, ma.actualBoundingBoxDescent)) - (bK - mk.actualBoundingBoxAscent)) + 'px';
      const rbA = ma.width - ma.actualBoundingBoxRight, rbK = mk.width - mk.actualBoundingBoxRight;
      if (lado === 'dir') kw.style.marginRight = Math.round(rbK - rbA) + 'px';
      else kw.style.marginLeft = Math.round(-mk.actualBoundingBoxLeft + ma.actualBoundingBoxLeft) + 'px';
    });
    el.style.top = Math.round(b.y || 820) + 'px';
    host.appendChild(el); M.show(el, f0, fe);
    M.mark(ap(L[0][0]), 'sfx', 'clique_sub:' + maiusc(L).join(' '));
    M.mark(ap(W[0]), 'sfx', 'tick:' + W.map(w => w.txt).join(' ').toUpperCase());
    return el;
  };

  /* E9: faixa vermelha desfocada subindo até o destaque */
  const faixa = (f, y) => {
    const d = $('div', 'rtfaixa'); main.insertBefore(d, host);
    M.show(d, f - 7, f + 3);
    M.kf(d, 'y', [[f - 7, 1650 - y], [f, 0, 'softLand']]);
    M.kf(d, 'opacity', [[f - 7, 0], [f - 5, .9], [f, .85], [f + 3, 0]]);
    d.style.top = Math.round(y - 90) + 'px';
    M.mark(f - 3, 'sfx', 'whoosh_rapido:faixa');
  };

  /* E8: três partes em letra pixelada (fonte Jersey 10, a mais parecida com a do referência), digitando */
  const pix = (b, f0, fe) => {
    const P = linhasDe(b.l);
    const POS = b.pos || [[MARG + 20, 640, 'l'], [1080 - 140, 960, 'r'], [MARG + 50, 1280, 'l']];
    const TAM = o.pixTam || 250;
    P.forEach((lw, i) => {
      const txt = lw.map(w => w.txt).join(' ').toUpperCase();
      const [x, y, al, tm = TAM] = POS[i % POS.length];   // 4º valor opcional: tamanho só dessa parte
      const d = $('div', 'rtpix'); d.style.fontSize = tm + 'px';
      const letras = [...txt].map(c => { const s = document.createElement('span'); s.textContent = c; s.style.opacity = 0; d.appendChild(s); return s; });
      d.style.top = Math.round(y - tm * .5) + 'px';
      if (al === 'r') d.style.right = (1080 - x) + 'px'; else d.style.left = x + 'px';
      const atras = tras && (b.tras === true || (Array.isArray(b.tras) && b.tras.includes(i)));
      (atras ? tras : host).appendChild(d);
      const f1 = ap(lw[0]), n = letras.length, ult = lw[lw.length - 1];
      const fFim = Math.max(f1 + 3, Math.min(F(ult.t + .45), f1 + 2 + n * 2));
      let last = -1;
      R.push(f => {
        const k = f < f1 ? 0 : Math.min(n, 1 + Math.floor((f - f1) * n / Math.max(1, fFim - f1)));
        if (k === last) return; last = k;
        letras.forEach((s, j) => { s.style.opacity = j < k ? 1 : 0; });
      });
      M.show(d, f1, fe);
      M.mark(f1, 'sfx', 'tick:' + txt);
    });
  };


  /* E6 escadinha decifrando (ref. "foram / dois dias / cheios / do fogo / pentecostal"): minúscula, alinhada para fora no lado livre;
     as linhas entram como símbolos em cascata, de cima para baixo (0,1 s por linha), e cada uma se decifra da esquerda para a direita
     até a hora da sua última palavra (Alemão 10/12: "de forma fluida") */
  const escada = (b, f0, fe) => {
    const L = linhasDe(b.l), ws = L.flat(), lado = b.lado || 'dir', t0 = ap(ws[0]);
    const el = $('div', 'rtb escada ' + lado);
    L.forEach((lw, i) => {
      const ln = $('div', 'rtl'), s = $('span', 'rtw'); ln.appendChild(s); el.appendChild(ln);
      const sp = letras(s, lw.map(w => w.txt).join(' ')), n = sp.length;
      const sI = t0 - 1 + i * 3, rs = Math.max(sI + 4, ap(lw[0]) - 6), re = Math.max(rs + 6, F(lw[lw.length - 1].t) + 3);
      const fa = sp.map((_, k) => sI + Math.floor(k * 4 / n)), fr = sp.map((_, k) => rs + Math.floor((re - rs) * (k + 1) / n));
      R.push(f => sp.forEach((x, k) => {
        const c = x.dataset.c, h = hash(k * 3.1 + i * 17.7 + Math.floor(f / 2) * 1.3), feito = f >= fr[k] || c === ' ';
        x.style.opacity = f < fa[k] ? 0 : (feito ? 1 : (h < .35 ? .5 : 1));
        x.textContent = feito ? c : SIMB[Math.floor(h * SIMB.length)];
      }));
    });
    const alt = L.length * 76 * .95, y = b.y || 1110;
    el.style.top = Math.round(y - alt / 2) + 'px';
    host.appendChild(el); M.show(el, f0, fe);
    M.mark(t0, 'sfx', 'glitch:' + ws.map(w => w.txt).join(' '));
  };

  /* E11 palavra com a tradução em inglês embaixo (ref. "porque / because", "a minha / my", "oração / prayer"): cada palavra num lugar
     livre, sobe de baixo com mola (passa um pouco e volta), desfocada → nítida; a tradução vermelha menor vem 2 quadros depois */
  const mola = (el, f, fe) => {
    M.kf(el, 'opacity', [[f, 0], [f + 2, 1], [Math.max(f + 3, fe - 1), 1], [Math.max(f + 4, fe), 0]]);
    M.kf(el, 'y', [[f, 64], [f + 4, -10, 'softLand'], [f + 7, 3], [f + 9, 0]]);
    M.kf(el, '--b', [[f, 12], [f + 5, 0, 'softLand']], { fmt: v => v + 'px' });
  };
  const trad = (b, f0, fe) => {
    const L = linhasDe(b.l), EN = b.en || [], P = b.pos || [];
    L.forEach((lw, i) => {
      const [x, y, al = 'esq'] = P[i] || [540, 960, 'meio'];
      const d = $('div', 'rtb trad t' + al);
      if (al === 'dir') d.style.right = Math.round(1080 - x) + 'px'; else d.style.left = Math.round(x) + 'px';
      d.style.top = Math.round(y) + 'px';
      const pt = $('div', 'rtpt'), s = $('span', 'rtw', lw.map(w => w.txt).join(' ')); pt.appendChild(s); d.appendChild(pt);
      const en = $('div', 'rten'), se = $('span', 'rtw', EN[i] || ''); en.appendChild(se); d.appendChild(en);
      const f = ap(lw[0]); mola(s, f, fe); mola(se, f + 2, fe);
      host.appendChild(d); M.show(d, f0, fe);
      M.mark(f, 'sfx', 'clique_sub:' + lw.map(w => w.txt).join(' '));
    });
  };

  /* legenda simples: poucas palavras no meio, um pedaço troca o outro, sem efeito (ref.: "é que" → "você" → "saia" → "daqui").
     Poucos momentos, para não ser legenda animada atrás de legenda animada (Alemão 10/12) */
  const simp = (b, f0, fe) => {
    const L = linhasDe(b.l), { queixo } = lugar(b, L[0][0].t), y = b.y || cl(queixo + 200, 900, 1250);
    L.forEach((lw, i) => {
      const a = i ? ap(lw[0]) : f0, z = L[i + 1] ? ap(L[i + 1][0]) : fe;
      const d = $('div', 'rtb simp'); d.style.top = Math.round(y - 40) + 'px';
      lw.forEach((w, k) => { if (k) d.appendChild(document.createTextNode(' ')); const s = $('span', 'rtw', w.txt); d.appendChild(s); if (k) M.kf(s, 'opacity', [[ap(w) - 1, 0], [ap(w), 1]]); });
      host.appendChild(d); M.show(d, a, z);
    });
    M.mark(ap(L[0][0]), 'sfx', 'clique_sub:' + L.flat().map(w => w.txt).join(' '));
  };

  /* E12 bloco encaixado em retângulo (ref. "A MINHA / ORAÇÃO" + "É QUE VOCÊ SAIA DAQUI" + "COM MUITO MAIS PERGUNTAS",
     "SIMPLESMENTE FALANDO"): duas linhas de palavra grande vermelha, uma deslocada da outra, e a frase branca
     encaixada no espaço que sobra ao lado (rows[i].fill, lado 'esq' ou 'dir'; just = cada linha enche a largura) */
  const caixa = (b, f0, fe) => {
    const RW = b.rows.map(r => ({ ...r, W: parse(r.w), FL: linhasDe(r.fill || []) }));
    const tudo = RW.flatMap(r => [...r.W, ...r.FL.flat()]);
    const { queixo } = lugar(b, Math.min(...tudo.map(w => w.t)));
    const el = $('div', 'rtb caixa'); host.appendChild(el);
    const io = $('div', 'rtcxin'); el.appendChild(io);   // a visibilidade do bloco é do M.show; aqui só se esconde o miolo até medir
    const LW = b.larg || 820;
    const bigs = RW.map(r => {
      const txt = r.W.map(w => w.txt).join(' ').toUpperCase(), d = $('div', 'rtbig'); io.appendChild(d);
      const sp = letras(d, txt), fd = ap(r.W[0]);
      const fFim = Math.max(fd + 6, F(r.W[r.W.length - 1].t) + (r.W.length > 1 ? 8 : Math.min(12, 2 + txt.length)));
      if (r.fx === 'emb') embaralha(sp, fd, fFim + 4); else digita(sp, fd, fFim);
      M.mark(fd, 'sfx', (r.fx === 'emb' ? 'glitch:' : 'tick:') + txt);
      return { d, txt };
    });
    const fills = RW.map(r => r.FL.map(lw => {
      const ln = $('div', 'rtfl'); io.appendChild(ln);
      lw.forEach((w, i) => { if (i) ln.appendChild(document.createTextNode(' ')); const s = $('span', 'rtw', w.txt.toUpperCase()); ln.appendChild(s); nasce(s, ap(w), fe); });
      return { ln, txt: lw.map(w => w.txt).join(' ').toUpperCase() };
    }));
    RW.forEach(r => { if (r.FL.length) M.mark(ap(r.FL[0][0]), 'sfx', 'clique_sub:' + r.FL.flat().map(w => w.txt).join(' ')); });
    io.style.visibility = 'hidden';
    let ok = false;
    R.push(() => {
      if (ok || !document.fonts || !document.fonts.check('100px "RT Anton"') || !document.fonts.check('700 100px "RT Helv"')) return; ok = true;
      const fB = T => `${T}px "RT Anton"`, fH = s => `700 ${s}px "RT Helv"`;
      const b1 = bigs.map(g => { const m = mede(fB(100), g.txt, -.5); return (m.actualBoundingBoxLeft + m.actualBoundingBoxRight) / 100; });
      const T = Math.round(Math.min(...RW.map((r, i) => (r.FL.length ? .62 : 1) * LW / b1[i]), o.destTam || 260));
      const capH = mede(fB(T), 'H').actualBoundingBoxAscent, gx = Math.round(T * .07), gy = Math.round(capH * .1), W = LW;
      const G = []; let y = 0;
      RW.forEach((r, i) => {
        const m = mede(fB(T), bigs[i].txt, -.005 * T), dsc = Math.max(0, m.actualBoundingBoxDescent), sobe = Math.max(0, m.actualBoundingBoxAscent - capH);
        if (i) y += gy + Math.round(sobe * .6 + G[i - 1].dsc * .6);
        const top = y, bl = y + capH, bw = m.actualBoundingBoxLeft + m.actualBoundingBoxRight;
        const fl = r.FL.length ? (r.lado || (i ? 'esq' : 'dir')) : null;
        const xl = fl === 'dir' ? 0 : fl === 'esq' ? W - bw : r.alin === 'dir' ? W - bw : r.alin === 'centro' ? (W - bw) / 2 : 0;
        const d = bigs[i].d; d.style.fontSize = T + 'px'; d.style.lineHeight = '1';
        d.style.left = Math.round(xl + m.actualBoundingBoxLeft) + 'px'; d.style.top = Math.round(bl - base(m, T)) + 'px';
        G.push({ top, bl, dsc, xl, bw, fl }); y = bl;
      });
      const capOf = s => .717 * s, entre = (a, c) => Math.round(.24 * Math.min(capOf(a), capOf(c)));
      RW.forEach((r, i) => {
        const g = G[i]; if (!g.fl) return;
        const free = W - g.bw - gx, tx = fills[i].map(x => x.txt);
        const w1 = tx.map(s => { const m = mede(fH(100), s, -9); return (m.actualBoundingBoxLeft + m.actualBoundingBoxRight) / 100; });
        let S = r.just ? w1.map(w => free / w) : tx.map(() => free / Math.max(...w1));
        const altura = A => A.reduce((a, s, j) => a + capOf(s) + (j ? entre(A[j - 1], s) : 0), 0);
        let h = altura(S); if (h > capH * 1.2) S = S.map(s => s * capH * 1.2 / h);
        S = S.map(s => Math.round(Math.max(44, Math.min(s, 120)))); h = altura(S);
        const folga = capH - h; let yt = g.top + folga / 2 + (RW.length > 1 ? (i === 0 ? 1 : -1) * folga * .25 : 0);   // encosta um pouco no meio do bloco
        fills[i].forEach((x, j) => {
          const s = S[j], m = mede(fH(s), x.txt, -.09 * s);
          if (j) yt += entre(S[j - 1], s);
          const blj = yt + capOf(s);
          x.ln.style.fontSize = s + 'px'; x.ln.style.lineHeight = '1'; x.ln.style.top = Math.round(blj - base(m, s)) + 'px';
          const X = g.fl === 'dir' ? g.xl + g.bw + gx : W - g.bw - gx;
          x.ln.style.left = Math.round(g.fl === 'dir' ? X + m.actualBoundingBoxLeft : X - m.actualBoundingBoxRight) + 'px';
          yt = blj;
        });
      });
      const H = G[G.length - 1].bl + G[G.length - 1].dsc * .5, yc = b.y || cl(queixo + 280 + H / 2 - 120, 900, ZBASE - H / 2);
      el.style.width = W + 'px'; el.style.height = Math.round(H) + 'px';
      el.style.left = Math.round(520 - W / 2) + 'px'; el.style.top = Math.round(yc - H / 2) + 'px';
      io.style.visibility = '';
    });
    M.show(el, f0, fe);
  };

  /* E10: frase espaçada branca com o destaque vermelho atrás */
  const esp = (b, f0, fe) => {
    const L = linhasDe(b.l).flat(), W = parse(b.w), txt = W.map(w => w.txt).join(' ').toUpperCase();
    const { queixo } = lugar(b, L[0].t);
    const el = $('div', 'rtb esp');
    const big = $('div', 'rtbig atras'); big.style.fontSize = Math.round(Math.min(o.destTam || 300, LARG / (txt.length * .5))) + 'px'; el.appendChild(big);
    const ln = $('div', 'rtesp'); const nEsp = L.map(w => w.txt).join(' ').length; if (nEsp > 9) ln.style.fontSize = Math.floor(Math.min(56, 740 / (nEsp * 1.05))) + 'px'; L.forEach((w, i) => { if (i) ln.appendChild(document.createTextNode(' ')); const s = $('span', 'rtw', w.txt.toUpperCase()); ln.appendChild(s); aparece(s, ap(w), fe); }); el.appendChild(ln);
    digita(letras(big, txt), ap(W[0]), Math.max(ap(W[0]) + 4, F(W[W.length - 1].t + .35)));
    const y = b.y || cl(queixo + 300, 980, 1250);
    el.style.top = Math.round(y) + 'px';
    host.appendChild(el); M.show(el, f0, fe);
    M.mark(ap(L[0]), 'sfx', 'clique_sub:' + L.map(w => w.txt).join(' '));
    M.mark(ap(W[0]), 'sfx', 'boom:' + txt);
  };

  /* E7: preto e branco (só a imagem; a legenda fica por cima, colorida) */
  (o.pb || []).forEach(([a, b], i) => { const d = $('div', 'rtpb'); main.insertBefore(d, host); M.show(d, F(a), F(b)); if (!o.pbSom || o.pbSom[i] !== false) M.mark(F(a), 'sfx', 'boom:P&B'); });   // pbSom[i] = false: entra sem impacto (Alemão 11/12, 1º P&B do 1º teste)

  const dasRows = b => (b.rows || []).flatMap(r => [...parse(r.w), ...linhasDe(r.fill || []).flat()]);
  const inicio = b => { const ws = [...linhasDe(b.l || []).flat(), ...(b.w ? parse(b.w) : []), ...linhasDe(b.ap || []).flat(), ...dasRows(b)]; return Math.min(...ws.map(ap)); };
  const ultimo = b => Math.max(...[...linhasDe(b.l || []).flat(), ...(b.w ? parse(b.w) : []), ...linhasDe(b.ap || []).flat(), ...linhasDe(b.dp || []).flat(), ...dasRows(b)].map(w => w.t));
  /* palavra dita logo DEPOIS de um corte (até 0,5 s), quando o resto do bloco veio antes: ela entra 0,1 s antes do corte
     e o bloco termina no corte (1º teste, 10/12: "o nosso EU" falado 0,04 s depois do corte invadia o P&B) */
  const CTs = o.cortes || [];
  BLOCOS.forEach(b => {
    if (b.ate != null || b.cruza) return;
    const toks = ['l', 'ap', 'dp'].flatMap(k => (Array.isArray(b[k]) ? b[k] : b[k] ? [b[k]] : []).join(' ').split(/\s+/)).concat(b.w ? b.w.split(/\s+/) : []);
    const ts = toks.map(x => +(x.split('@')[1])).filter(x => !isNaN(x)); if (!ts.length) return;
    const t0 = Math.min(...ts), t1 = Math.max(...ts);
    const c = CTs.find(c => c > t0 + .3 && c < t1 && t1 - c <= .5); if (c == null) return;
    const mexe = s => s.replace(/@([\d.]+)/g, (m, v) => (+v > c ? '@' + (c - .1).toFixed(2) : m));
    ['l', 'ap', 'dp'].forEach(k => { if (Array.isArray(b[k])) b[k] = b[k].map(mexe); else if (b[k]) b[k] = mexe(b[k]); });
    if (b.w) b.w = mexe(b.w);
    b.ate = c;
  });
  BLOCOS.forEach((b, i) => {
    let f0 = inicio(b); const prox = BLOCOS[i + 1] ? inicio(BLOCOS[i + 1]) : F(DUR);
    let fe = b.ate != null ? F(b.ate) : Math.min(prox, F(ultimo(b) + 1.3));
    /* legenda não atravessa corte (regras.md), nem os que já vêm no vídeo: nasce depois do corte que cai antes da 1ª palavra
       e sai no 1º corte depois da última (frase que continua depois do corte segue junto, como na referência; palavra dita
       a menos de 0,5 s do corte vai até o corte seguinte, para dar tempo de ler) */
    const CT = (o.cortes || []).map(F);
    const fw = F(Math.min(...[...linhasDe(b.l || []).flat(), ...(b.w ? parse(b.w) : []), ...linhasDe(b.ap || []).flat(), ...dasRows(b)].map(w => w.t)));
    const cIni = CT.filter(c => c > f0 && c <= fw + 2); if (cIni.length) f0 = Math.max(...cIni);
    const fu = F(ultimo(b)), cFim = CT.find(c => c > fu && c - fu >= 15);
    if (cFim != null && b.ate == null && !b.cruza) fe = Math.min(fe, cFim);
    fe = Math.max(fe, f0 + 8);
    if (b.m === 'dest') destaque(b, f0, fe);
    else if (b.m === 'peq') peq(b, f0, fe);
    else if (b.m === 'pix') pix(b, f0, fe);
    else if (b.m === 'esp') esp(b, f0, fe);
    else if (b.m === 'caixa') caixa(b, f0, fe);
    else if (b.m === 'trad') trad(b, f0, fe);
    else if (b.m === 'simp') simp(b, f0, fe);
    else if (b.m === 'emb' && b.escada) escada(b, f0, fe);
    else linhas(b, b.m === 'emb' ? 'corr' : b.m, b.m, f0, fe);
  });
  return { host };
}
