#!/usr/bin/env node
// movimento.mjs (09/12/2026) · ACHA SOZINHO os trechos que pedem MOTION BLUR (obturador do render), para não marcar --blur-so à mão.
// Abre o filme no Chrome sem render, anda quadro a quadro só na animação e mede quanto cada elemento visível ANDOU desde o quadro
// anterior (texto, cartão, imagem, o plano inteiro num whip). Conta: deslocamento (as duas bordas indo para o mesmo lado) e
// crescimento proporcional (punch/pop). NÃO conta: fade (só opacidade), digitação/contador (só uma borda muda), giro de ícone pequeno.
// Quadro com smear ativo (motion.js) fica FORA (smear + obturador = blur duplo, regra do tecnico.md).
// Uso:
//   node movimento.mjs <film>/index.html [--limiar 20] [--de S --ate S]
// Saída: última linha = trechos em segundos "A-B,C-D" (vazio se nada), pronta para --blur-so; resumo no stderr.
// O render_turbo.py chama sozinho com --blur-auto.
import path from 'node:path';
import { fileURLToPath } from 'node:url';
import { parseArgs, die } from './_cdp.mjs';
import { abrirFilme } from './_pagina.mjs';

const { pos, opt } = parseArgs(process.argv.slice(2), { limiar: 's', de: 's', ate: 's', folga: 's', junta: 's', help: 'bool' });
if (opt.help || !pos[0]) { console.log('uso: node movimento.mjs <index.html> [--limiar 20 (px por quadro, no quadro de 1080)] [--de S --ate S]'); process.exit(opt.help ? 0 : 1); }
const LIM = Number(opt.limiar || 20), FOLGA = Number(opt.folga || 1), JUNTA = Number(opt.junta || 6);

const MEDE = `(() => {
  const vis = (el) => !el.checkVisibility || el.checkVisibility({ visibilityProperty: true, opacityProperty: true });
  const ids = new WeakMap(), porId = new Map(); let nid = 0; const idOf = (el) => { if (!ids.has(el)) { ids.set(el, ++nid); porId.set(nid, el); } return ids.get(el); };
  window.__mvDesc = (k) => { const e = porId.get(k); if (!e) return '?'; return e.tagName.toLowerCase() + (e.id ? '#' + e.id : '') + (e.classList.length ? '.' + [...e.classList].join('.') : '') + ' "' + (e.textContent || '').trim().slice(0, 24) + '"'; };
  const smearAtivo = (el) => { const m = /url\\(["']?#(mf\\d+)/.exec(el.style.filter || ''); if (!m) return false;
    const g = document.getElementById(m[1]); const sd = g && g.querySelector('feGaussianBlur'); return !!sd && sd.getAttribute('stdDeviation').split(' ').some((v) => parseFloat(v) > 0.05); };
  window.__mvMede = () => {
    const out = [], W = innerWidth, H = innerHeight; let smear = false;
    for (const el of document.body.querySelectorAll('*')) {
      const tg = el.tagName; if (tg === 'SCRIPT' || tg === 'STYLE' || (el.ownerSVGElement && tg !== 'svg')) continue;
      if (el.style.filter && smearAtivo(el) && vis(el)) smear = true;
      const r = el.getBoundingClientRect(); if (r.width * r.height < 400 || r.right < 0 || r.bottom < 0 || r.left > W || r.top > H) continue;
      if (!vis(el)) continue;
      out.push([idOf(el), +r.left.toFixed(1), +r.top.toFixed(1), +r.right.toFixed(1), +r.bottom.toFixed(1)]);
    }
    return { els: out, smear };
  };
  return true;
})()`;

const f = await abrirFilme(pos[0], { scale: 1 });
const { dur, fps } = f.info;
if (!(dur > 0)) die('sem duração');
await f.page.eval(MEDE);
const q0 = Math.round(Number(opt.de || 0) * fps), q1 = Math.round(Math.min(Number(opt.ate || dur), dur) * fps);
const vel = new Float32Array(q1 + 1), sm = new Uint8Array(q1 + 1), quem = new Array(q1 + 1).fill(0);
let ant = null;
for (let q = q0; q <= q1; q++) {
  await f.dom(q / fps);
  const { els, smear } = await f.page.eval('window.__mvMede()');
  sm[q] = smear ? 1 : 0;
  const agora = new Map(els.map((e) => [e[0], e]));
  if (ant) {
    let mx = 0, id = 0;
    for (const [k, b] of agora) {
      const a = ant.get(k); if (!a) continue;
      const dL = b[1] - a[1], dT = b[2] - a[2], dR = b[3] - a[3], dB = b[4] - a[4];
      const tx = Math.sign(dL) === Math.sign(dR) ? Math.sign(dL) * Math.min(Math.abs(dL), Math.abs(dR)) : 0;
      const ty = Math.sign(dT) === Math.sign(dB) ? Math.sign(dT) * Math.min(Math.abs(dT), Math.abs(dB)) : 0;
      const w0 = a[3] - a[1], w1 = b[3] - b[1], h0 = a[4] - a[2], h1 = b[4] - b[2];
      const kw = w1 / w0, kh = h1 / h0;
      const esc = Math.abs(kw - kh) < 0.03 && Math.abs(kw - 1) > 0.004 ? Math.max(Math.abs(w1 - w0), Math.abs(h1 - h0)) / 2 : 0;
      const v = Math.max(Math.hypot(tx, ty), esc);
      if (v > mx) { mx = v; id = k; }
    }
    vel[q] = mx; quem[q] = id;
  }
  ant = agora;
  if ((q - q0) % 300 === 299) console.error(`  ${(q / fps).toFixed(0)} s`);
}
const desc = new Map(); for (let q = q0; q <= q1; q++) if (vel[q] > LIM && !desc.has(quem[q])) desc.set(quem[q], await f.page.eval('window.__mvDesc(' + quem[q] + ')'));
if (process.env.MV_DEBUG) for (let q = q0; q <= q1; q++) if (vel[q] > LIM) console.error('    q' + q + ' ' + (q / fps).toFixed(2) + ' s  ' + vel[q].toFixed(0) + ' px  ' + desc.get(quem[q]));
await f.fechar();

// quadros rápidos -> trechos (folga de 1 quadro, junta buracos de até 6 quadros), sem os quadros com smear
const mexe = new Uint8Array(q1 + 1);
for (let q = q0; q <= q1; q++) if (vel[q] > LIM) for (let k = Math.max(q0, q - FOLGA); k <= Math.min(q1, q + FOLGA); k++) mexe[k] = 1;
for (let q = q0; q <= q1; q++) if (sm[q]) mexe[q] = 0;
const tr = [];
for (let q = q0; q <= q1; q++) {
  if (!mexe[q]) continue;
  const u = tr[tr.length - 1];
  if (u && q - u[1] <= JUNTA + 1 && !sm.slice(u[1], q).some(Boolean)) u[1] = q + 1; else tr.push([q, q + 1]);
}
const fim = tr.filter(([a, b]) => b - a >= 2);
const seg = fim.reduce((s, [a, b]) => s + (b - a), 0) / fps;
console.error(`movimento: ${fim.length} trechos rápidos (> ${LIM} px por quadro), ${seg.toFixed(1)} s de ${((q1 - q0) / fps).toFixed(1)} s` +
  ` (${(100 * seg / Math.max(1e-6, (q1 - q0) / fps)).toFixed(0)} %); quadros com smear fora: ${sm.reduce((s, v) => s + v, 0)}`);
for (const [a, b] of fim) { let p = a; for (let q = a; q < b; q++) if (vel[q] > vel[p]) p = q; console.error(`  ${(a / fps).toFixed(2)}-${(b / fps).toFixed(2)} s  pico ${vel[p].toFixed(0)} px/quadro em ${(p / fps).toFixed(2)} s  (${desc.get(quem[p])})`); }
console.log(fim.map(([a, b]) => `${(a / fps).toFixed(3)}-${(b / fps).toFixed(3)}`).join(','));
