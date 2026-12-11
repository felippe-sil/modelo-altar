"""Acerta o INÍCIO das palavras do Whisper pelo áudio da voz (10/12/2026, Modelo 19 cliente:
"algumas legendas estão fora do tempo da fala, às vezes elas adiantam").

O Whisper põe o começo de uma palavra logo no fim da anterior, mesmo quando há uma pausa no meio,
e a legenda aparece no silêncio, antes da fala. Este script olha o envelope da voz (janelas de 20 ms,
highpass 120 Hz + lowpass 4 kHz) de cada plano e, quando o começo da palavra cai em silêncio, empurra
o começo para onde a voz realmente volta. Só empurra para FRENTE (nunca adianta).

Mais importante (medido no mesmo dia): o large-v3 marca as palavras ~0,16 s ANTES da fala (mediana; até 0,9 s
depois de pausa). O medium acerta o tempo (~30 ms da ElevenLabs, teste de 09/12) mas erra mais o texto. Então,
com --medium <vo.json>: transcrever a voz JÁ MONTADA (vo.wav na linha do tempo) com o medium e usar os TEMPOS
dele com o TEXTO do large-v3 (palavras casadas em sequência; as que não casam andam junto com as vizinhas).

Uso (pasta do molde film, com words.js e media/<plano>.wav alinhados à imagem do plano):
    uv run --project /d/CLAUDE/video-use --with numpy --with soundfile python -I acerta_palavras.py <pasta_film> [--medium <vo.json>] [--aplicar]
Sem --aplicar só mostra a tabela. Com --aplicar guarda words.whisper.js e reescreve words.js.
"""
import difflib, io, json, re, subprocess, sys, unicodedata
from pathlib import Path
import numpy as np, soundfile as sf

FILM = Path(sys.argv[1]); APLICAR = "--aplicar" in sys.argv
MEDIUM = sys.argv[sys.argv.index("--medium") + 1] if "--medium" in sys.argv else None
JAN = .02

src = (FILM / "words.js").read_text(encoding="utf-8")
if (FILM / "words.whisper.js").exists(): src = (FILM / "words.whisper.js").read_text(encoding="utf-8")   # sempre parte do original
SHOTS = json.loads(re.search(r"window\.SHOTS\s*=\s*(\[.*?\]);", src, re.S).group(1))
WORDS = json.loads(re.search(r"window\.WORDS\s*=\s*(\[.*?\]);", src, re.S).group(1))

if MEDIUM:   # tempos do medium, texto do large-v3
    M = [w for w in json.load(open(MEDIUM, encoding="utf-8"))["words"] if w.get("type", "word") == "word"]
    nz = lambda s: unicodedata.normalize("NFD", s.lower()).encode("ascii", "ignore").decode().strip(".,?!;:… ")
    novo = [None] * len(WORDS)
    for tag, i1, i2, j1, j2 in difflib.SequenceMatcher(a=[nz(w[0]) for w in WORDS], b=[nz(w["text"]) for w in M], autojunk=False).get_opcodes():
        if tag == "equal" or (tag == "replace" and i2 - i1 == j2 - j1):
            for k in range(i2 - i1): novo[i1 + k] = M[j1 + k]["start"]
    desl = [n - w[1] if n is not None else None for n, w in zip(novo, WORDS)]
    for i, d in enumerate(desl):
        if d is None:   # sem par: anda o mesmo que as vizinhas casadas
            viz = [x for x in desl[max(0, i - 3):i + 4] if x is not None]
            novo[i] = WORDS[i][1] + (float(np.median(viz)) if viz else 0)
    for i, w in enumerate(WORDS):
        d = novo[i] - w[1]; w[1] = round(novo[i], 3); w[2] = round(w[2] + d, 3)   # começo e fim andam juntos
    for i in range(len(WORDS)):
        if i and WORDS[i][1] <= WORDS[i - 1][1]: WORDS[i][1] = round(WORDS[i - 1][1] + .06, 3)
    for i in range(len(WORDS)):
        prox = WORDS[i + 1][1] if i + 1 < len(WORDS) else 1e9
        WORDS[i][2] = round(max(WORDS[i][1] + .06, min(WORDS[i][2], prox)), 3)
    print("medium aplicado:", sum(1 for d in desl if d is not None), "palavras casadas, mediana",
          round(float(np.median([d for d in desl if d is not None])), 3), "s")

def envelope(wav):
    raw = subprocess.run(["ffmpeg", "-v", "error", "-i", str(wav), "-af", "highpass=f=120,lowpass=f=4000", "-ac", "1", "-ar", "16000", "-f", "wav", "-"], capture_output=True, check=True).stdout
    x, sr = sf.read(io.BytesIO(raw)); h = int(JAN * sr); n = len(x) // h
    return 20 * np.log10(np.sqrt((x[:n * h].reshape(n, h) ** 2).mean(1)) + 1e-9)

ENV = {}
for nome, t0, t1, *_ in SHOTS:
    e = envelope(FILM / "media" / (nome + ".wav"))
    fala, chao = np.percentile(e, 90), np.percentile(e, 10)
    ENV[nome] = (e, t0, t1, max(chao + 8, fala - 22))   # limiar: 22 dB abaixo da fala, e acima do chão de ruído

def plano(t):
    for nome, t0, t1, *_ in SHOTS:
        if t0 - 1e-6 <= t < t1: return nome
    return SHOTS[-1][0]

mudou = []
for i, w in enumerate(WORDS):
    txt, a = w[0], w[1]
    b = w[2] if len(w) > 2 else (WORDS[i + 1][1] if i + 1 < len(WORDS) else a + .5)   # words.js do prep_base só tem o início (10/12, cliente 1012)
    e, t0, t1, lim = ENV[plano(a)]
    k = lambda t: int(round((t - t0) / JAN))
    ia, ib = max(0, k(a)), min(len(e) - 1, k(b) - 2)
    if ia >= len(e) or e[ia:ia + 3].mean() >= lim: continue        # começa com voz: deixa
    j = next((j for j in range(ia, max(ia, ib)) if e[j] >= lim and e[j + 1] >= lim), None)
    if j is None: continue
    novo = round(t0 + j * JAN - .02, 3)
    if novo - a >= .06:
        mudou.append((txt, a, novo)); w[1] = novo
        if i > 0 and len(WORDS[i - 1]) > 2 and WORDS[i - 1][2] > novo: WORDS[i - 1][2] = novo

print(f"{len(mudou)} de {len(WORDS)} palavras começavam no silêncio:")
for txt, a, n in mudou: print(f"  {txt:<14} {a:7.2f} -> {n:7.2f}  (+{n - a:.2f} s)")
if APLICAR and (mudou or MEDIUM):
    bk = FILM / "words.whisper.js"
    if not bk.exists(): bk.write_text(src, encoding="utf-8")
    novo_src = re.sub(r"window\.WORDS\s*=\s*\[.*?\];", "window.WORDS = " + json.dumps(WORDS, ensure_ascii=False) + ";", src, count=1, flags=re.S)
    (FILM / "words.js").write_text(novo_src, encoding="utf-8")
    print("words.js reescrito (original em words.whisper.js)")
