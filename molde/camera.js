/* Câmera do apresentador (fluxo-de-edicao do Lucas Leite, adaptado, 2026-11-04). Carregar depois do runtime e do rosto.js (opcional), antes do comp.js.
   Duas camadas por plano, uma coisa por vez em cada:
     #cam_<s>        (fora)   base do plano + deriva lenta linear o plano inteiro
     #cam_<s> video  (dentro) punches e trava no rosto
   Uso no comp.js, depois de criar os planos:
     const C = Camera(M, SHOTS, { zoom: { s1: 1.0 }, fechado: 1.14 });
     C.punch('s2', T('pode'), .08);           // sobe rápido (6 q) e assenta devagar num meio-termo, sem parar e recomeçar
     C.trava('s2', T('você'), T('disponíveis'), 1.22);   // zoom no rosto e a câmera segue o rosto (precisa do rosto.js do YuNet)
     C.solta('s2', t)                          // volta ao plano base devagar (~0,5 s) no meio do take
   Cada movimento ganha um código (cam01, cam02...) nos eventos do render, para o Alemão pedir "cam03 mais forte" ou "tira o cam05".
   Regras: o corte sempre muda de plano (aberto <-> fechado); nunca inverter a direção no corte; nunca escala < 1 (borda preta);
   olhos a ~35 % da altura no plano fechado (origem do zoom no rosto, não no centro). */
function Camera(M, SHOTS, opt = {}) {
  const F = (s) => Math.round(s * 30);
  const ROSTO = window.ROSTO || {};
  const FECHADO = opt.fechado || 1.14, ABERTO = opt.aberto || 1.0, DRIFT = opt.drift || .04;   // pessoa longe da câmera: subir os dois (ex.: aberto 1.2, fechado 1.4)
  let n = 0; const code = () => 'cam' + String(++n).padStart(2, '0');
  const st = {};   // por plano: chaves do video (dentro), escala atual
  const face = (s, t) => { const r = ROSTO[s]; if (!r) return null; const a = st[s].a; const i = Math.max(0, Math.min(r.length - 1, Math.round((t - a) * 30))); return r[i]; };
  const faceMed = (s) => { const r = ROSTO[s]; if (!r) return null; const m = [0, 0, 0, 0]; r.forEach(q => q.forEach((v, k) => m[k] += v / r.length)); return m; };

  /* base automática: alterna aberto e fechado a cada corte; origem do zoom no rosto médio do take */
  let prev = null;
  SHOTS.forEach(([s, a, b], i) => {
    const fm = faceMed(s);
    let z = opt.zoom && opt.zoom[s] != null ? opt.zoom[s] : (i === 0 ? ABERTO : (prev > ABERTO + .01 ? ABERTO : FECHADO));
    if (Math.abs(z - (prev || 0)) < .05 && i) z = prev > ABERTO + .01 ? ABERTO : FECHADO;   // o corte sempre muda de plano
    const o = fm ? `${fm[0].toFixed(0)}px ${(fm[1] - fm[3] * .1).toFixed(0)}px` : '540px 820px';
    const cam = document.getElementById('cam_' + s), vid = cam && cam.querySelector('video');
    if (!cam) return;
    cam.style.transformOrigin = o; if (vid) vid.style.transformOrigin = o;
    const ck = document.getElementById('camk_' + s); if (ck) { ck.style.transformOrigin = o; const kv = ck.querySelector('video'); if (kv) kv.style.transformOrigin = o; }
    M.drift('#cam_' + s + (ck ? ',#camk_' + s : ''), { prop: 'scale', from: z, to: z + DRIFT, start: F(a), end: F(b) });
    st[s] = { a, b, z, keys: [[F(a), 1]], cur: 1, xy: [] };
    M.mark(F(a), 'cam', `base ${s} ${Math.round(z * 100)}%`);
    prev = z + DRIFT;
  });

  const punch = (s, t, amt = .08) => {
    const S = st[s]; if (!S) return; const f = F(t), c = S.cur, top = c + amt, land = c + amt * .45;
    S.keys.push([f - 1, c], [f + 6, top, 'snapSettle'], [f + 36, land, 'softLand']); S.cur = land;
    M.mark(f, 'cam', `${code()} ${s} punch +${Math.round(amt * 100)}%`); if (amt >= .1) M.mark(f, 'sfx', 'whoosh_rapido');
  };
  const solta = (s, t, frames = 15) => {
    const S = st[s]; if (!S) return; const f = F(t);
    S.keys.push([f - 1, S.cur], [f + frames, 1, 'softInOut']); S.cur = 1;
    M.mark(f, 'cam', `${code()} ${s} solta`);
  };
  /* trava no rosto: aproxima em ~0,4 s e move o vídeo para o rosto ficar parado onde estava; solta devagar no fim (se o take continuar) */
  const trava = (s, t0, t1, z = 1.22) => {
    const S = st[s]; if (!S || !ROSTO[s]) { punch(s, t0, z - 1); return; }
    const f0 = F(t0), f1 = Math.min(F(t1), F(S.b)), O = (S.cur, document.getElementById('cam_' + s).style.transformOrigin.split(' ').map(parseFloat));
    S.keys.push([f0 - 1, S.cur], [f0 + 12, z, 'softInOut']);
    const p0 = face(s, t0), X = [[f0 - 1, 0]], Y = [[f0 - 1, 0]];
    for (let f = f0 + 2; f <= f1; f += 2) {
      const p = face(s, f / 30), k = Math.min(1, (f - f0) / 12), zz = 1 + (z - 1) * k;
      let tx = (p0[0] - p[0]) * zz, ty = (p0[1] - p[1]) * zz;      // compensa o quanto o rosto andou desde o início
      const mx = (zz - 1) * O[0], Mx = (zz - 1) * (1080 - O[0]), my = (zz - 1) * O[1], My = (zz - 1) * (1920 - O[1]);
      tx = Math.max(-Mx, Math.min(mx, tx)); ty = Math.max(-My, Math.min(my, ty));   // nunca mostra a borda
      X.push([f, +tx.toFixed(1)]); Y.push([f, +ty.toFixed(1)]);
    }
    const fim = f1 < F(S.b) - 2;
    if (fim) { X.push([f1 + 14, 0, 'softInOut']); Y.push([f1 + 14, 0, 'softInOut']); S.keys.push([f1, z], [f1 + 14, 1, 'softInOut']); S.cur = 1; } else S.cur = z;
    S.xy.push([X, Y]);
    M.mark(f0, 'cam', `${code()} ${s} trava no rosto ${Math.round(z * 100)}%`);   // trava e aproximação lenta não pedem som
  };
  /* grava as chaves no fim (o comp.js chama C.fim() depois de todos os movimentos) */
  const fim = () => Object.entries(st).forEach(([s, S]) => {
    const sel = `#cam_${s} video` + (document.getElementById('camk_' + s) ? `,#camk_${s} video` : '');
    if (S.keys.length > 1) M.kf(sel, 'scale', S.keys.sort((p, q) => p[0] - q[0]));
    S.xy.forEach(([X, Y]) => { M.kf(sel, 'x', X); M.kf(sel, 'y', Y); });
  });
  return { punch, trava, solta, fim, face };
}

/* Cortes entre planos, pelo perfil do nicho (catalogo/nichos.md). Cria as seções dos planos, mostra cada uma no seu tempo e faz a transição:
     'flash'    flash branco + snap (varejo popular, o padrão antigo)
     'dissolve' o plano novo aparece por cima do anterior em ~0,3 s, assentando de 1,04 (moda/beleza premium)
     'seco'     corte seco com assentamento leve (serviço profissional)
   Uso: Cortes(M, SHOTS, { tipo: 'dissolve', main, flash, media: MEDIA })  (no lugar do SHOTS.forEach que criava os planos) */
function Cortes(M, SHOTS, o) {
  const F = (s) => Math.round(s * 30), tipo = o.tipo || 'flash', D = o.frames || 9;
  const $ = (h) => { const t = document.createElement('template'); t.innerHTML = h.trim(); return t.content.firstChild; };
  /* data-start meio quadro antes: o render busca o MEIO do quadro, nunca a fronteira. Na fronteira o mp4 (tempo exato) e o webm do
     recorte (tempo em ms) caem em quadros vizinhos e aparecem "duas pessoas" (06/11). */
  const DS = (a) => (a - 1 / 60).toFixed(4);
  SHOTS.forEach(([s, a, b], i) => {
    o.main.insertBefore($(`<section id="${s}" class="shot"><div id="cam_${s}" class="cam"><video src="${o.media}/${s}.mp4" data-start="${DS(a)}" muted preload="auto"></video></div><div class="shade"></div></section>`), o.flash);
    const ini = (tipo === 'dissolve' && i) ? F(a) - D : F(a);   // no dissolve o plano novo entra um pouco antes, por cima do anterior
    M.show('#' + s, ini, F(b));
    /* recorte da pessoa (texto atrás, legenda Editorial): cópia do plano com o vídeo de alfa por cima da camada de texto de fundo */
    const k = o.cut && o.cut.includes(s);
    if (k) { o.cutHost.appendChild($(`<section id="k${s}" class="shot"><div id="camk_${s}" class="cam"><video src="${o.media}/${s}_cut.webm" data-start="${DS(a)}" muted preload="auto"></video></div></section>`)); M.show('#k' + s, ini, F(b)); }
    const SS = '#' + s + (k ? ',#k' + s : '');
    if (!i) return;
    M.mark(F(a), 'cut', s);
    if (tipo === 'dissolve') { M.kf('#' + s, 'opacity', [[ini, 0], [F(a), 1, 'softInOut']]); M.kf('#' + s, 'scale', [[ini, 1.04], [F(a) + 10, 1, 'softLand']]); }
    else if (tipo === 'seco') M.snap(SS, { at: F(a), from: { scale: 1.04 }, to: { scale: 1 }, firstFrameShare: .5, tail: 8, origin: '540px 800px' });
    else M.snap('#' + s, { at: F(a), from: { scale: 1.1 }, to: { scale: 1 }, firstFrameShare: .6, tail: 10, origin: '540px 800px' });
  });
  if (tipo === 'flash') M.kf('#flash', 'opacity', SHOTS.slice(1).flatMap(([, t]) => [[F(t) - 1, 0], [F(t), .35, 'gentleIn'], [F(t) + 5, 0, 'softLand']]));
}
