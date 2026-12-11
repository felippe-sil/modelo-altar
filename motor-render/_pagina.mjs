// _pagina.mjs (09/12) · abre um filme (index.html) no Chrome sem renderizar, para MEDIR a composição quadro a quadro.
// Usado por scripts/conferir_regras.mjs (regras da casa) e motor-render/movimento.mjs (motion blur automático).
//   const f = await abrirFilme('<film>/index.html', { scale: 1 });
//   await f.dom(t)      -> posiciona só a animação (motion/GSAP) no tempo t, sem mexer no vídeo (rápido: ~1 ms)
//   await f.quadro(t)   -> quadro completo, com o vídeo visível no lugar (para tirar foto)
//   f.page.eval(...), f.page.shot(...), f.info = { W, H, dur, fps }, await f.fechar()
import fs from 'node:fs';
import path from 'node:path';
import { pathToFileURL } from 'node:url';
import { launchChrome } from './_cdp.mjs';

const LIB = `(() => {
  window.__pgDom = async (t) => {
    if (typeof window.__seek === 'function') await window.__seek(t);
    else if (window.__timelines && Object.keys(window.__timelines).length) { for (const tl of Object.values(window.__timelines)) { if (tl && tl.seek) { tl.pause && tl.pause(); tl.seek(t, false); } } }
    else if (window.gsap && gsap.globalTimeline) { gsap.globalTimeline.pause(); gsap.globalTimeline.seek(t, false); }
    for (const a of document.getAnimations ? document.getAnimations() : []) { if (typeof CSSTransition !== 'undefined' && a instanceof CSSTransition) continue; try { a.pause(); a.currentTime = t * 1000; } catch (e) {} }
  };
  window.__pgQuadro = async (t) => {
    await window.__pgDom(t);
    const vis = [...document.querySelectorAll('video')].filter((v) => !v.checkVisibility || v.checkVisibility({ visibilityProperty: true, opacityProperty: true }));
    await Promise.all(vis.map(async (v) => {
      v.muted = true; try { v.pause(); } catch (e) {}
      const dur = isFinite(v.duration) ? v.duration : 1e9;
      const tg = Math.min(Math.max(0, t - (parseFloat(v.dataset.start) || 0) + (parseFloat(v.dataset.mediaStart) || 0)), Math.max(0, dur - 0.001));
      if (Math.abs(v.currentTime - tg) < 0.0005 && !v.seeking) return;
      const q = v.requestVideoFrameCallback ? new Promise((r) => { let ok = false; const to = setTimeout(() => { ok = true; r(); }, 400);
        const pede = () => v.requestVideoFrameCallback((_, m) => { if (ok) return; if (m.mediaTime <= tg + 1e-3 && tg < m.mediaTime + 1 / 24) { ok = true; clearTimeout(to); r(); } else pede(); }); pede(); }) : null;
      await new Promise((r) => { const to = setTimeout(r, 3000); v.addEventListener('seeked', () => { clearTimeout(to); r(); }, { once: true }); v.currentTime = tg; });
      if (q) await q;
    }));
    await new Promise((r) => requestAnimationFrame(() => requestAnimationFrame(r)));
  };
  return true;
})()`;

export async function abrirFilme(html, { scale = 1 } = {}) {
  const url = /^(https?|file):/i.test(html) ? html : pathToFileURL(path.resolve(html)).href;
  if (!/^(https?|file):/i.test(html) && !fs.existsSync(html)) throw new Error('não achei ' + html);
  const browser = await launchChrome({ args: ['--allow-file-access-from-files'] });
  const page = await browser.newPage({ width: 1080, height: 1920, scale });
  const erros = [];
  page.on('Runtime.exceptionThrown', (p) => erros.push((p.exceptionDetails?.exception?.description || p.exceptionDetails?.text || '').split('\n')[0]));
  await page.goto(url, { timeout: 45000 });
  await page.eval(LIB);
  await page.eval(`(async () => {
    try { await document.fonts.ready; } catch (e) {}
    await Promise.all([...document.images].map((i) => (i.decode ? i.decode().catch(() => 0) : 0)));
    await Promise.all([...document.querySelectorAll('video')].map((v) => v.readyState >= 2 ? 0 : new Promise((r) => { v.addEventListener('loadeddata', r, { once: true }); v.addEventListener('error', r, { once: true }); setTimeout(r, 8000); })));
    if (window.__ready && typeof window.__ready.then === 'function') await window.__ready; else if (typeof window.__ready === 'function') await window.__ready();
    for (const m of document.querySelectorAll('video,audio')) { m.muted = true; try { m.pause(); } catch (e) {} }
  })()`, { timeout: 60000 });
  const info = await page.eval(`(() => { const m = document.querySelector('[data-composition-id="main"]');
    const dur = typeof window.__duration === 'number' ? window.__duration : (m && parseFloat(m.dataset.duration) > 0 ? parseFloat(m.dataset.duration) : (window.DUR || (window.gsap ? gsap.globalTimeline.duration() : 0)));
    return { W: (m && parseInt(m.dataset.width)) || 1080, H: (m && parseInt(m.dataset.height)) || 1920, dur, fps: 30 }; })()`);
  await page.setViewport(info.W, info.H, scale);
  await page.eval('window.__pgDom(0)');
  return {
    browser, page, info, erros,
    dom: (t) => page.eval(`window.__pgDom(${t})`),
    quadro: (t) => page.eval(`window.__pgQuadro(${t})`, { timeout: 30000 }),
    fechar: () => browser.close(),
  };
}
