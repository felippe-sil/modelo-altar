"""Kit de efeitos sonoros GERADOS POR CÓDIGO (Alemão, 18/11/2026): sons 100% da skill, sem licença de terceiros,
para a versão de compartilhar/vender (que não leva a pasta de sons nem o cache do CapCut do Alemão).
Gera sfx/<categoria>/kit-<categoria>-<n>.wav (48 kHz, estéreo, pico -3 dBFS), 2 a 3 variações por categoria,
nas mesmas categorias que o sfx_auto.py usa. Também grava sfx/_previa-kit.wav (todos em sequência) para ouvir.
Uso: uv run --project <video-use> --with numpy --with soundfile python -I scripts/gerar_kit_sfx.py"""
import json
from pathlib import Path
import numpy as np, soundfile as sf

SR = 48000
OUT = Path(__file__).resolve().parent.parent / "sfx"
rng = np.random.default_rng(1711)

def t_(d): return np.arange(int(d * SR)) / SR
def env_ad(n, a, d, curva=4.0):   # ataque linear (s) e queda exponencial (s)
    t = np.arange(n) / SR; e = np.where(t < a, t / max(a, 1e-4), np.exp(-(t - a) / max(d, 1e-4) * curva / 4)); return e
def ruido(n): return rng.standard_normal(n)
def banda(x, f_lo, f_hi):   # passa-faixa simples pela FFT (fixo)
    X = np.fft.rfft(x); f = np.fft.rfftfreq(len(x), 1 / SR); X[(f < f_lo) | (f > f_hi)] = 0; return np.fft.irfft(X, len(x))
def varredura(x, cent_ini, cent_fim, larg=0.6, hop=256, win=1024):   # ruído com faixa que anda no tempo (whoosh, riser)
    w = np.hanning(win); out = np.zeros(len(x) + win); norm = np.zeros(len(x) + win); n = len(x)
    for i in range(0, n, hop):
        seg = np.zeros(win); s = x[i:i + win]; seg[:len(s)] = s
        k = i / max(1, n - 1); c = cent_ini * (cent_fim / cent_ini) ** k
        X = np.fft.rfft(seg * w); f = np.fft.rfftfreq(win, 1 / SR)
        g = np.exp(-0.5 * (np.log2(np.maximum(f, 1) / c) / larg) ** 2); y = np.fft.irfft(X * g, win)
        out[i:i + win] += y * w; norm[i:i + win] += w ** 2
    return (out / np.maximum(norm, 1e-6))[:n]
def seno(f, d, f2=None):
    t = t_(d); f2 = f if f2 is None else f2; fr = f * (f2 / f) ** (t / max(d, 1e-6)); return np.sin(2 * np.pi * np.cumsum(fr) / SR)
def pan_estereo(x, larg=0.15):   # leve abertura estéreo (atraso de poucos ms num canal)
    d = int(SR * 0.0035 * larg / 0.15); y = np.zeros_like(x); y[d:] = x[:len(x) - d] if d else x
    return np.stack([x, 0.85 * x + 0.15 * y], 1)
def fim(x, cauda=0.01):   # fade curto no fim e normaliza a -3 dBFS
    n = int(cauda * SR); x = x.copy(); x[-n:] *= np.linspace(1, 0, n) if n else 1
    return x / (np.abs(x).max() + 1e-9) * 10 ** (-3 / 20)
def pad(x, antes=0.0, depois=0.05): return np.concatenate([np.zeros(int(antes * SR)), x, np.zeros(int(depois * SR))])

# --- cada categoria (2-3 variações) ------------------------------------------------------------
def clique(freq, dur=0.03, corpo=0.5):
    n = int(dur * SR); x = banda(ruido(n), freq * 0.6, freq * 2.5) * env_ad(n, 0.0008, dur * 0.35)
    x += corpo * seno(freq, dur) * env_ad(n, 0.0005, dur * 0.25); return fim(x)
def mouse(d=0.07):   # aperta e solta
    a = clique(2600, 0.02, 0.3); b = 0.55 * clique(3400, 0.015, 0.2); x = np.zeros(int(d * SR) + len(b)); x[:len(a)] += a; x[int(d * SR):] += b; return fim(x)
def tick(f=4200): return clique(f, 0.012, 0.6)
def backspace():
    x = np.zeros(int(0.16 * SR)); a = clique(1800, 0.025, 0.2); b = 0.6 * clique(1500, 0.02, 0.15)
    x[:len(a)] += a; x[int(0.09 * SR):int(0.09 * SR) + len(b)] += b; return fim(x)
def whoosh(d, c0, c1, larg=0.55):
    n = int(d * SR); x = varredura(ruido(n), c0, c1, larg); t = np.arange(n) / n
    e = np.sin(np.pi * np.clip(t, 0, 1)) ** 1.6; return fim(x * e)
def whoosh_rapido(d=0.26, c0=500, c1=4500):   # pico no meio
    n = int(d * SR); x = varredura(ruido(n), c0, c1, 0.5); t = np.arange(n) / n; return fim(x * np.exp(-((t - 0.55) / 0.18) ** 2))
def shimmer(d=1.0, base=3000):
    t = t_(d); x = np.zeros(len(t))
    for _ in range(14):
        f = base * (1 + rng.random() * 2.2); ph = rng.random() * 6.28; x += np.sin(2 * np.pi * f * t + ph) * (0.5 + 0.5 * np.sin(2 * np.pi * (5 + rng.random() * 9) * t + ph))
    x = x / 14 + 0.35 * banda(ruido(len(t)), 5000, 14000)
    e = env_ad(len(t), 0.03, d * 0.7); return fim(x * e, 0.05)
def filmburn(d=1.1):
    n = int(d * SR); x = banda(ruido(n), 300, 9000) * 0.6 + shimmer(d, 2200) * 0.5
    crep = (rng.random(n) > 0.9993) * rng.standard_normal(n) * 3; x += banda(crep, 1500, 9000)
    t = np.arange(n) / n; return fim(x * np.sin(np.pi * t) ** 0.8, 0.05)
def boom(d=1.2, f0=95, f1=36):
    n = int(d * SR); x = seno(f0, d, f1) * env_ad(n, 0.004, d * 0.55)
    x += 0.5 * banda(ruido(n), 30, 180) * env_ad(n, 0.002, 0.12); return fim(np.tanh(1.6 * x))
def batida(d=0.35):
    n = int(d * SR); x = seno(140, d, 55) * env_ad(n, 0.002, 0.16) + 0.7 * banda(ruido(n), 200, 3500) * env_ad(n, 0.001, 0.04)
    return fim(np.tanh(2 * x))
def riser(d=1.8, f0=180, f1=1900):
    n = int(d * SR); t = np.arange(n) / n; x = varredura(ruido(n), 400, 7000, 0.6) * 0.8 + 0.35 * seno(f0, d, f1)
    return fim(x * t ** 2.2, 0.004)   # sobe e corta seco no fim (o pico é o fim)
def impacto():   # subida curta + golpe (o "golpe com subida antes" que o Alemão aprovou como ideia)
    r = riser(0.45, 300, 1500) * 0.55; b = boom(0.9, 110, 40); g = batida(0.3) * 0.8
    x = np.zeros(len(r) + len(b)); x[:len(r)] += r; x[len(r):len(r) + len(b)] += b; x[len(r):len(r) + len(g)] += g; return fim(np.tanh(1.3 * x))
def moeda():
    d = 0.7; t = t_(d); x = np.zeros(len(t))
    for f, a in ((2490, 1), (3720, .6), (5150, .3)): x += a * np.sin(2 * np.pi * f * t) * np.exp(-t * 7)
    s = np.zeros(len(t)); k = int(0.07 * SR); s[k:] = x[:len(x) - k] * 0.55; x = x * env_ad(len(t), 0.001, d) + s
    return fim(x)

KIT = {
    "clique":        [lambda: clique(2200), lambda: clique(2800, 0.025), lambda: clique(1900, 0.035, 0.7)],
    "clique_sub":    [lambda: clique(1300, 0.04, 0.8), lambda: clique(1600, 0.035, 0.7), lambda: clique(1150, 0.045, 0.9)],
    "clique_leg":    [lambda: clique(2400, 0.02, 0.4), lambda: clique(3000, 0.018, 0.35)],
    "clique_um":     [lambda: clique(1400, 0.04, 0.8)],
    "mouse":         [lambda: mouse(0.07), lambda: mouse(0.09)],
    "tick":          [lambda: tick(4200), lambda: tick(5200)],
    "backspace":     [backspace],
    "whoosh":        [lambda: whoosh(0.6, 300, 3500), lambda: whoosh(0.75, 250, 2800, 0.6), lambda: whoosh(0.5, 400, 4500)],
    "whoosh_rapido": [lambda: whoosh_rapido(), lambda: whoosh_rapido(0.22, 700, 6000)],
    "flow":          [lambda: whoosh(0.45, 900, 2500, 0.8), lambda: whoosh(0.55, 700, 2200, 0.9)],
    "shimmer":       [lambda: shimmer(1.0, 3000), lambda: shimmer(0.8, 3800)],
    "filmburn":      [lambda: filmburn(1.1), lambda: filmburn(0.9)],
    "boom":          [lambda: boom(1.2), lambda: boom(1.0, 120, 42)],
    "batida":        [lambda: batida(0.35), lambda: batida(0.3)],
    "impacto":       [impacto],
    "riser":         [lambda: riser(1.8), lambda: riser(1.4, 220, 2400)],
    "moeda":         [moeda],
}

if __name__ == "__main__":
    previa, lista = [], []
    for cat, fs in KIT.items():
        (OUT / cat).mkdir(parents=True, exist_ok=True)
        for i, g in enumerate(fs, 1):
            x = g(); st = pan_estereo(x); arq = OUT / cat / f"kit-{cat}-{i}.wav"
            sf.write(arq, st.astype(np.float32), SR, subtype="PCM_16")
            previa.append(pad(x, 0, 0.55)); lista.append(f"{cat}-{i}")
            print(f"{cat:14s} {arq.name:28s} {len(x) / SR:5.2f}s")
    p = np.concatenate(previa); sf.write(OUT / "_previa-kit.wav", pan_estereo(p).astype(np.float32), SR, subtype="PCM_16")
    (OUT / "_previa-kit.txt").write_text("Ordem dos sons na _previa-kit.wav (0,55 s de pausa entre eles):\n" + "\n".join(lista), encoding="utf-8")
    print("prévia ->", OUT / "_previa-kit.wav", f"({len(p) / SR:.0f} s)")
