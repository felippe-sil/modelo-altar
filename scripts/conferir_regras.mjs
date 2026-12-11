#!/usr/bin/env node
// conferir_regras.mjs (09/12/2026) · CONFERÊNCIA AUTOMÁTICA DAS REGRAS DA CASA, antes de mandar a folha de prévia.
// Abre o filme no Chrome (sem render: só a animação, sem posicionar vídeo), anda pela linha do tempo a cada 0,1 s e mede
// cada texto que está na tela (caixa real depois de todas as transformações, rotação, tamanho da letra, pontuação):
//   ZONA    FALHA  base abaixo de 1440 px, topo acima de 220 px, ou nos 120 px da direita na metade de baixo (regras.md, zona segura)
//   CORTE   FALHA  texto saindo do quadro de 1080x1920
//   ROSTO   FALHA  texto cobrindo mais de 25 % da caixa do rosto de quem fala (rosto.js do rosto_yunet.py); não conta a camada atrás da pessoa (.cam)
//   QUEIXO  AVISO  texto encostando no rosto (8-25 % da caixa: queixo/testa); posição gola/peito costuma dar isso, olhar a foto
//   TORTO   FALHA  texto girado mais de 1° (também balanço de entrada). Itálico/skew pode. Logo/produto (img) girado = AVISO
//   PONTO   FALHA  vírgula, ponto, ponto e vírgula ou dois-pontos (número como 29,90 e 1.000 pode; marca em .com-pontuacao pode)
//   CARTAO  FALHA  texto passando da borda (dos lados) do cartão/pílula/etiqueta em que está
//   LARGO   AVISO  texto com mais de 85 % da largura (918 px)
//   PEQUENO AVISO  letra com fonte menor que 40 px no quadro de 1080
//   REPETE  AVISO  a mesma palavra em dois lugares da tela ao mesmo tempo (legenda repetindo destaque)
//   APP     AVISO  (só com --anuncio) texto abaixo de 1250 px: no Meta Ads a interface cobre ~35 % de baixo
// Só entra o que dura pelo menos 0,3 s (TORTO e PONTO: 0,2 s): passagem rápida de entrada/saída não conta.
//
// Uso (na pasta film, com CHROME_PATH setado):
//   node "<skill>/scripts/conferir_regras.mjs" index.html --out "<scratchpad>/regras-<cliente>" [--anuncio] [--passo 0.1] [--de S --ate S]
// Saída: lista no terminal; com --out, regras.json e regras.jpg (foto de cada problema: caixa vermelha no texto, azul no rosto,
// código R01... em cima). Código de saída 2 se houver FALHA, 0 se não. Rode ANTES da folha_previa.py e corrija o que der FALHA.
// Peça que quebra uma regra DE PROPÓSITO (pedido do Alemão): atributo data-conferir="ignorar" no elemento.
import fs from 'node:fs';
import path from 'node:path';
import { spawnSync } from 'node:child_process';
import { fileURLToPath } from 'node:url';
const AQUI = path.dirname(fileURLToPath(import.meta.url));
const { parseArgs, die } = await import('file:///' + path.join(AQUI, '..', 'motor-render', '_cdp.mjs').replace(/\\/g, '/'));
const { abrirFilme } = await import('file:///' + path.join(AQUI, '..', 'motor-render', '_pagina.mjs').replace(/\\/g, '/'));

const { pos, opt } = parseArgs(process.argv.slice(2), { out: 's', passo: 's', anuncio: 'bool', de: 's', ate: 's', help: 'bool' });
if (opt.help || !pos[0]) { console.log(fs.readFileSync(fileURLToPath(import.meta.url), 'utf8').split('\n').filter((l) => l.startsWith('//')).map((l) => l.slice(3)).join('\n')); process.exit(opt.help ? 0 : 1); }
const passo = Number(opt.passo || 0.1);

const MEDE = `(() => {
  const IGN = '[data-conferir="ignorar"], script, style, noscript, template, #__crOverlay';
  const vis = (el) => !el.checkVisibility || el.checkVisibility({ visibilityProperty: true, opacityProperty: true });
  const opac = (el) => { let o = 1; for (let e = el; e && e.nodeType === 1; e = e.parentElement) { o *= parseFloat(getComputedStyle(e).opacity); if (!(o > 0.02)) return 0; } return o; };
  const ids = new WeakMap(); let nid = 0; const idOf = (el) => { if (!ids.has(el)) ids.set(el, ++nid); return ids.get(el); };
  const matriz = (el) => {   // transformação acumulada (inclui as propriedades soltas rotate/scale do CSS)
    const chain = []; for (let e = el; e && e.nodeType === 1; e = e.parentElement) chain.push(e);
    let m = new DOMMatrix();
    for (let i = chain.length - 1; i >= 0; i--) {
      const cs = getComputedStyle(chain[i]);
      if (cs.transform && cs.transform !== 'none') m = m.multiply(new DOMMatrix(cs.transform));
      if (cs.rotate && cs.rotate !== 'none') { const g = parseFloat(cs.rotate.trim().split(/\\s+/).pop()); if (g) m = m.rotate(0, 0, cs.rotate.includes('rad') ? g * 180 / Math.PI : cs.rotate.includes('turn') ? g * 360 : g); }
      if (cs.scale && cs.scale !== 'none') { const s = cs.scale.trim().split(/\\s+/).map(parseFloat); m = m.scale(s[0], s[1] ?? s[0]); }
    }
    return m;
  };
  const peca = (el) => {   // a "peça" do texto: o 1º ancestral posicionado ou em bloco (letras e palavras soltas viram uma peça só)
    for (let e = el; e && e !== document.body; e = e.parentElement) {
      const cs = getComputedStyle(e);
      if (cs.position === 'absolute' || cs.position === 'fixed' || !cs.display.startsWith('inline')) return e;
    }
    return el;
  };
  const temFundo = (cs) => { const bg = cs.backgroundColor; const a = bg.startsWith('rgba') ? parseFloat(bg.split(',')[3]) : (bg === 'transparent' ? 0 : 1);
    return a > 0.05 || (cs.backgroundImage && cs.backgroundImage !== 'none') || parseFloat(cs.borderLeftWidth) > 0; };
  const cartao = (el) => { for (let e = el; e && e !== document.body; e = e.parentElement) { const cs = getComputedStyle(e); if (!temFundo(cs)) continue;
    const r = e.getBoundingClientRect(); if (r.width < 1000 && r.height < 1700 && r.width > 20) return { x0: r.left, x1: r.right }; return null; } return null; };
  const cv = document.createElement('canvas').getContext('2d'), cacheT = new Map();
  const tinta = (el, tx) => {   // fração da caixa da fonte onde a tinta começa (t) e termina (b)
    const cs = getComputedStyle(el), s = (cs.textTransform === 'uppercase' ? tx.toUpperCase() : cs.textTransform === 'lowercase' ? tx.toLowerCase() : tx).trim();
    const font = cs.fontStyle + ' ' + cs.fontWeight + ' 100px ' + cs.fontFamily, k = font + '|' + s;
    let v = cacheT.get(k);
    if (!v) { cv.font = font; const mm = cv.measureText(s || 'x'), fa = mm.fontBoundingBoxAscent, fd = mm.fontBoundingBoxDescent, h = fa + fd;
      v = h > 0 ? { t: Math.max(0, (fa - mm.actualBoundingBoxAscent) / h), b: Math.min(1, (fa + mm.actualBoundingBoxDescent) / h) } : { t: 0, b: 1 }; cacheT.set(k, v); }
    return v;
  };
  window.__crMede = (T) => {
    const out = { pecas: [], rostos: [], imgs: [] }, ag = new Map(), range = document.createRange();
    const w = document.createTreeWalker(document.body, NodeFilter.SHOW_TEXT);
    for (let n = w.nextNode(); n; n = w.nextNode()) {
      const tx = n.nodeValue; if (!tx || !tx.trim()) continue;
      const el = n.parentElement; if (!el || el.closest(IGN) || !vis(el)) continue;
      const op = opac(el); if (op < 0.15) continue;
      range.selectNodeContents(n); const r = range.getBoundingClientRect(); if (r.width < 1 || r.height < 1) continue;
      const pc = peca(el); let a = ag.get(pc);
      if (!a) { a = { id: idOf(pc), x0: 1e9, y0: 1e9, x1: -1e9, y1: -1e9, rot: 0, fpx: 1e9, op: 0, txt: '', isen: '', cam: !!pc.closest('.cam,[id^="camk_"],.bk,[data-atras]'), card: cartao(pc), el: pc }; ag.set(pc, a); }
      const m = matriz(el), ang = Math.atan2(m.b, m.a) * 180 / Math.PI; if (Math.abs(ang) > Math.abs(a.rot)) a.rot = ang;
      // TINTA, não a caixa da fonte: a caixa sobra ~20-35 % acima e abaixo das letras (Poppins, Anton). Por linha: topo e base da
      // tinta pela medida da fonte no canvas (actualBoundingBox), na proporção da caixa. Girado mais de 20°: fica a caixa.
      const tm = Math.abs(ang) < 20 ? tinta(el, tx) : null;
      for (const f of range.getClientRects()) {
        if (f.width < 1 || f.height < 1) continue;
        const y0 = tm ? f.top + tm.t * f.height : f.top, y1 = tm ? f.top + tm.b * f.height : f.bottom;
        a.x0 = Math.min(a.x0, f.left); a.y0 = Math.min(a.y0, y0); a.x1 = Math.max(a.x1, f.right); a.y1 = Math.max(a.y1, y1);
      }
      a.fpx = Math.min(a.fpx, parseFloat(getComputedStyle(el).fontSize) * Math.sqrt(Math.abs(m.a * m.d - m.b * m.c)));
      a.op = Math.max(a.op, op); a.txt += tx; a.isen += (el.closest('.com-pontuacao') ? '1' : '0').repeat(tx.length);
    }
    // texto ATRÁS da pessoa: vem antes, na página, de um recorte visível (media/<plano>_cut.webm do matte.py) e encosta nele
    const cortes = [...document.querySelectorAll('video, img')].filter((c) => (/_cut|recorte/i.test(c.currentSrc || c.src || '') || c.classList.contains('cut')) && vis(c) && opac(c) > 0.3).map((c) => [c, c.getBoundingClientRect()]);
    for (const a of ag.values()) {
      if (!a.cam) a.cam = cortes.some(([c, r]) => (a.el.compareDocumentPosition(c) & Node.DOCUMENT_POSITION_FOLLOWING) && !c.contains(a.el) && r.left < a.x1 && r.right > a.x0 && r.top < a.y1 && r.bottom > a.y0);
      const s = a.txt, pont = [];
      for (let i = 0; i < s.length; i++) {
        if (!'.,;:'.includes(s[i]) || a.isen[i] === '1') continue;
        let p = i - 1; while (p >= 0 && /\\s/.test(s[p])) p--; let q = i + 1; while (q < s.length && /\\s/.test(s[q])) q++;
        if (p >= 0 && q < s.length && /\\d/.test(s[p]) && /\\d/.test(s[q]) && q === i + 1 && p === i - 1) continue;   // 29,90 · 1.000 · 18:00
        pont.push(s.slice(Math.max(0, i - 8), i + 6).replace(/\\s+/g, ' '));
      }
      out.pecas.push({ id: a.id, txt: s.replace(/\\s+/g, ' ').trim().slice(0, 60), x0: a.x0, y0: a.y0, x1: a.x1, y1: a.y1, rot: a.rot, fpx: a.fpx, op: a.op, cam: a.cam, card: a.card, pont });
    }
    const RO = window.ROSTO || {};
    for (const v of document.querySelectorAll('video')) {
      if (!vis(v) || opac(v) < 0.3) continue;
      const sec = v.closest('section'), cam = v.closest('[id^="cam_"],[id^="camk_"]');
      const sid = (sec && RO[sec.id] && sec.id) || (cam && cam.id.replace(/^camk?_/, ''));
      const arr = RO[sid]; if (!arr || !arr.length) continue;
      const f = arr[Math.max(0, Math.min(arr.length - 1, Math.round((T - (parseFloat(v.dataset.start) || 0)) * 30)))]; if (!f) continue;
      const r = v.getBoundingClientRect(), kx = r.width / 1080, ky = r.height / 1920;
      out.rostos.push({ x0: r.left + (f[0] - f[2] / 2) * kx, y0: r.top + (f[1] - f[3] / 2) * ky, x1: r.left + (f[0] + f[2] / 2) * kx, y1: r.top + (f[1] + f[3] / 2) * ky });
    }
    for (const im of document.querySelectorAll('img, svg')) {
      if (im.closest(IGN) || im.closest('.cam') || (im.tagName === 'svg' && im.closest('svg') !== im) || !vis(im) || opac(im) < 0.3) continue;
      const r = im.getBoundingClientRect(); if (r.width < 150 || r.height < 150 || r.width > 1000) continue;
      const m = matriz(im), ang = Math.atan2(m.b, m.a) * 180 / Math.PI;
      if (Math.abs(ang) > 1) out.imgs.push({ id: 'i' + idOf(im), txt: (im.getAttribute('alt') || im.getAttribute('src') || im.id || im.tagName).toString().split('/').pop().slice(0, 40), x0: r.left, y0: r.top, x1: r.right, y1: r.bottom, rot: ang });
    }
    return out;
  };
  return true;
})()`;

const STOP = new Set('para como mais você voce aqui esse essa isso este esta isto pelo pela com sem que uma umas uns dos das nos nas tem ter ser são sao foi vai vem seu sua seus suas meu minha muito muita'.split(' '));
const norm = (s) => s.toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g, '').replace(/[^\w\s]/g, ' ');
const area = (a) => Math.max(0, a.x1 - a.x0) * Math.max(0, a.y1 - a.y0);
const inter = (a, b) => area({ x0: Math.max(a.x0, b.x0), y0: Math.max(a.y0, b.y0), x1: Math.min(a.x1, b.x1), y1: Math.min(a.y1, b.y1) });
const R1 = (v) => v.toFixed(1).replace('.', ',');

const f = await abrirFilme(pos[0], { scale: 1 });
const { W, H, dur } = f.info;
if (!(dur > 0)) die('não achei a duração do filme (window.__duration / DUR / data-duration)');
await f.page.eval(MEDE);
const t0 = Number(opt.de || 0), t1 = Math.min(Number(opt.ate || dur), dur);
const nAmostras = Math.floor((t1 - t0) / passo) + 1;
console.error(`conferindo ${R1(t1 - t0)} s a cada ${passo} s (${nAmostras} amostras), quadro ${W}x${H}${opt.anuncio ? ', regras de anúncio' : ''}`);

const runs = new Map();   // chave -> {cod, grav, id, txt, ts:[], det:[], rect, rosto}
const marca = (cod, grav, id, txt, t, det, rect, rosto) => {
  const k = cod + '|' + id; let r = runs.get(k);
  if (!r || t - r.ts[r.ts.length - 1] > passo * 1.6) { if (r) fecha(k, r); r = { cod, grav, id, txt, ts: [], det: [], rects: [], rostos: [] }; runs.set(k, r); }
  if (r.ts.length && r.ts[r.ts.length - 1] === t) return;   // mesma amostra já marcada (vários pares da mesma palavra)
  r.ts.push(t); r.det.push(det); r.rects.push(rect); r.rostos.push(rosto || null);
};
const grupos = [];
const fecha = (k, r) => { const min = (r.cod === 'TORTO' || r.cod === 'PONTO') ? 2 : Math.max(2, Math.round(0.3 / passo)); if (r.ts.length >= min) grupos.push(r); runs.delete(k); };

for (let i = 0; i < nAmostras; i++) {
  const t = +(t0 + i * passo).toFixed(4);
  await f.dom(t);
  const m = await f.page.eval(`window.__crMede(${t})`);
  for (const p of m.pecas) {
    const rc = { x0: p.x0, y0: p.y0, x1: p.x1, y1: p.y1 };
    if (p.y1 > 1440 + 2) marca('ZONA', 'FALHA', p.id, p.txt, t, `base em ${Math.round(p.y1)} px (máx. 1440)`, rc);
    else if (p.y0 < 220 - 2) marca('ZONA', 'FALHA', p.id, p.txt, t, `topo em ${Math.round(p.y0)} px (mín. 220)`, rc);
    else if (p.x1 > W - 120 + 2 && p.y1 > H / 2) marca('ZONA', 'FALHA', p.id, p.txt, t, `entra ${Math.round(p.x1 - (W - 120))} px na coluna dos botões (direita, metade de baixo)`, rc);
    if (p.x0 < -2 || p.x1 > W + 2 || p.y0 < -2 || p.y1 > H + 2) marca('CORTE', 'FALHA', p.id, p.txt, t, 'sai do quadro', rc);
    if (p.x1 - p.x0 > W * 0.85 + 2) marca('LARGO', 'AVISO', p.id, p.txt, t, `${Math.round((p.x1 - p.x0) / W * 100)} % da largura (máx. 85 %)`, rc);
    if (Math.abs(p.rot) > 1) marca('TORTO', 'FALHA', p.id, p.txt, t, `girado ${R1(p.rot)}°`, rc);
    if (p.pont.length) marca('PONTO', 'FALHA', p.id, p.txt, t, `pontuação: "${p.pont[0]}"`, rc);
    if (p.card && (p.x0 < p.card.x0 - 3 || p.x1 > p.card.x1 + 3)) marca('CARTAO', 'FALHA', p.id, p.txt, t, `passa ${Math.round(Math.max(p.card.x0 - p.x0, p.x1 - p.card.x1))} px da borda do cartão`, rc);
    if (p.fpx < 40 && p.op > 0.5) marca('PEQUENO', 'AVISO', 't:' + p.txt, p.txt, t, `fonte de ${Math.round(p.fpx)} px`, rc);
    if (opt.anuncio && p.y1 > 1250 + 2) marca('APP', 'AVISO', p.id, p.txt, t, `base em ${Math.round(p.y1)} px (anúncio: até 1250)`, rc);
    if (!p.cam) for (const ro of m.rostos) {
      const c = inter(rc, ro) / Math.max(1, area(ro));
      if (c > 0.25) { marca('ROSTO', 'FALHA', p.id, p.txt, t, `cobre ${Math.round(c * 100)} % do rosto`, rc, ro); break; }
      if (c > 0.08) { marca('QUEIXO', 'AVISO', p.id, p.txt, t, `encosta no rosto (${Math.round(c * 100)} % da caixa do rosto; boca e nariz livres)`, rc, ro); break; }
    }
  }
  for (const im of m.imgs) marca('TORTO', 'AVISO', im.id, '[imagem] ' + im.txt, t, `girada ${R1(im.rot)}°`, { x0: im.x0, y0: im.y0, x1: im.x1, y1: im.y1 });
  // a mesma palavra (4+ letras) em duas peças longe uma da outra
  const pals = m.pecas.map((p) => ({ p, w: new Set(norm(p.txt).split(/\s+/).filter((x) => x.length >= 4 && !STOP.has(x))) }));
  for (let a = 0; a < pals.length; a++) for (let b = a + 1; b < pals.length; b++) {
    const A = pals[a], B = pals[b]; const d = Math.hypot((A.p.x0 + A.p.x1 - B.p.x0 - B.p.x1) / 2, (A.p.y0 + A.p.y1 - B.p.y0 - B.p.y1) / 2);
    if (d < 200) continue;
    if (norm(A.p.txt).trim() === norm(B.p.txt).trim()) continue;   // cópia idêntica = efeito de eco, não é repetição
    const comum = [...A.w].find((x) => B.w.has(x));
    if (comum) marca('REPETE', 'AVISO', 'p:' + comum, `"${comum}" em "${A.p.txt}" e "${B.p.txt}"`, t, 'palavra repetida na tela',
      { x0: Math.min(A.p.x0, B.p.x0), y0: Math.min(A.p.y0, B.p.y0), x1: Math.max(A.p.x1, B.p.x1), y1: Math.max(A.p.y1, B.p.y1) });
  }
  if (i % 100 === 99) console.error(`  ${R1(t)} s`);
}
for (const [k, r] of [...runs]) fecha(k, r);
grupos.sort((a, b) => (a.grav === b.grav ? a.ts[0] - b.ts[0] : a.grav === 'FALHA' ? -1 : 1));
grupos.forEach((g, i) => { g.cod2 = 'R' + String(i + 1).padStart(2, '0'); });
const falhas = grupos.filter((g) => g.grav === 'FALHA').length;
const linha = (g) => `${g.grav.padEnd(5)} ${g.cod2} ${g.cod.padEnd(7)} ${R1(g.ts[0])}–${R1(g.ts[g.ts.length - 1] + passo)} s  "${g.txt}"  ${g.det[Math.floor(g.det.length / 2)]}`;
console.log(grupos.length ? grupos.map(linha).join('\n') : 'nenhum problema encontrado');
console.log(`\n${falhas} FALHA, ${grupos.length - falhas} AVISO` + (f.erros.length ? `  ·  ${f.erros.length} erro(s) de JavaScript na página: ${f.erros[0]}` : ''));

if (opt.out && grupos.length) {
  const out = path.resolve(opt.out); fs.mkdirSync(out, { recursive: true });
  fs.writeFileSync(path.join(out, 'regras.json'), JSON.stringify(grupos.map((g) => ({ codigo: g.cod2, regra: g.cod, gravidade: g.grav, de: g.ts[0], ate: +(g.ts[g.ts.length - 1] + passo).toFixed(3), texto: g.txt, detalhe: g.det[Math.floor(g.det.length / 2)] })), null, 1));
  const mostra = grupos.slice(0, 24);
  const fotos = [];
  for (const [i, g] of mostra.entries()) {
    const k = Math.floor(g.ts.length / 2), t = g.ts[k], rc = g.rects[k], ro = g.rostos[k];
    await f.quadro(t);
    await f.page.eval(`(() => { const o = document.createElement('div'); o.id = '__crOverlay'; o.style.cssText = 'position:fixed;left:0;top:0;width:${W}px;height:${H}px;z-index:2147483647;pointer-events:none';
      const cx = (r, c, w) => { const d = document.createElement('div'); d.style.cssText = 'position:absolute;box-sizing:border-box;border:' + w + 'px solid ' + c + ';left:' + (r.x0 - w) + 'px;top:' + (r.y0 - w) + 'px;width:' + (r.x1 - r.x0 + 2 * w) + 'px;height:' + (r.y1 - r.y0 + 2 * w) + 'px'; o.appendChild(d); };
      cx(${JSON.stringify(rc)}, '#ff1f1f', 8); ${ro ? `cx(${JSON.stringify(ro)}, '#1f8bff', 8);` : ''}
      [[0, 1440], [0, 220]].forEach(([x, y]) => { const l = document.createElement('div'); l.style.cssText = 'position:absolute;left:0;width:${W}px;top:' + y + 'px;border-top:4px dashed rgba(255,230,0,.8)'; o.appendChild(l); });
      const tag = document.createElement('div'); tag.textContent = ${JSON.stringify(`${g.cod2} ${g.cod} ${R1(t)} s`)};
      tag.style.cssText = 'position:absolute;left:0;top:0;right:0;padding:18px 24px;font:700 64px Arial,sans-serif;color:#fff;background:${g.grav === 'FALHA' ? '#d00000' : '#c77700'}'; o.appendChild(tag);
      document.body.appendChild(o); })()`);
    const r = await f.page.send('Page.captureScreenshot', { format: 'jpeg', quality: 85, clip: { x: 0, y: 0, width: W, height: H, scale: 0.3 } }, 60000);
    const arq = path.join(out, `r_${String(i).padStart(3, '0')}.jpg`); fs.writeFileSync(arq, Buffer.from(r.data, 'base64')); fotos.push(arq);
    await f.page.eval(`document.getElementById('__crOverlay')?.remove()`);
  }
  const col = Math.min(6, fotos.length), lin = Math.ceil(fotos.length / col);
  spawnSync('ffmpeg', ['-y', '-v', 'error', '-framerate', '1', '-i', path.join(out, 'r_%03d.jpg'), '-vf', `tile=${col}x${lin}:padding=6:color=white`, '-frames:v', '1', path.join(out, 'regras.jpg')]);
  for (const a of fotos) fs.rmSync(a, { force: true });
  console.log(path.join(out, 'regras.jpg'));
}
await f.fechar();
process.exit(falhas ? 2 : 0);
