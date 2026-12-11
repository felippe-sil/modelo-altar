"""RENDER TURBO (Alemão, 11-12/11): divide o filme em pedaços de ~5 s, renderiza N pedaços AO MESMO TEMPO (um Chrome por pedaço),
junta sem recodificar (concat -c copy) e põe o áudio. Os pedaços ficam guardados em <film>/_seg/<nome>/: numa correção pequena,
--so A-B refaz só os pedaços que tocam esse trecho (segundos do filme) e junta de novo em segundos.

Por que: o render tira uma foto do navegador por quadro (~1,3 quadro/s em 4K num i5-13420H); a codificação não é o gargalo.
Rodar 3 navegadores juntos usa os 12 núcleos que ficavam parados. Codificar no Quick Sync (--codec qsv) libera o processador para eles.

Uso (na pasta film, com COMSPEC e CHROME_PATH setados como no tecnico.md):
  uv run --project /d/CLAUDE/video-use python -I "<skill>/scripts/render_turbo.py" index-4k.html "<saida.mp4>" --scale 2 --crf 18 --audio audio-mix.wav
  ... --so 18-22      refaz só os pedaços entre 18 e 22 s (os outros vêm do cache; precisam ter sido feitos com as mesmas opções)
  ... --workers 2 --seg 5 --codec qsv|x264|nvenc   (padrão: 2 navegadores, pedaços de 5 s, qsv)
ATENÇÃO (12/11): com 3 navegadores em 4K o notebook do Alemão (i5-13420H, 16 GB, RTX 3050) TRAVOU E REINICIOU no 7º pedaço
(Kernel-Power 41). Medido antes de cair: 3 pedaços de 5 s em 2 min 20 s (~2,5x). Padrão agora: 2 navegadores, prioridade baixa,
e o render para sozinho se a memória livre cair abaixo de 2,5 GB. Não subir --workers sem o Alemão autorizar.
A duração vem do words.js (window.DUR) da pasta do html, ou de --dur.
MOTION BLUR (02/12, ref. Gabe Beraldo): --shutter 180 tira --subframes fotos dentro de cada quadro e tira a média (obturador de câmera):
o que se mexe borra na direção do movimento, o que está parado e os cortes secos ficam nítidos. Custa subframes x o tempo:
  ... --shutter 180 --blur-so 5.8-6.6,9.9-10.6   motion blur SÓ nesses trechos (entradas de bloco, cartões, whip); o resto sai normal
Sem --blur-so, o filme inteiro leva o obturador (caro: 8 x). Nos pedaços com blur a página nunca deve ter "smear" (blur duplo).
MOTION BLUR AUTOMÁTICO (09/12): --blur-auto mede o filme (motor-render/movimento.mjs, ~2,5 s por segundo de vídeo, sem render) e põe o
obturador SÓ nos quadros em que algo anda mais de --limiar px por quadro (padrão 20, no quadro de 1080): whip, palavra pulando,
cartão entrando de lado, riscos voando. Fade e digitação não contam; quadro com smear fica de fora. Os pedaços NÃO são mais cortados
nas bordas do blur: cada pedaço recebe a lista e o render.mjs borra só aqueles quadros (o resto sai nítido, 1 foto por quadro).
A lista fica em _seg/<nome>/blur.json: chamado SEM opção de blur (o painel, ou uma correção com --so), o render HERDA o mesmo blur
do 4K que fez o cache. --sem-blur desliga e apaga a lista.
"""
import argparse, atexit, json, os, re, shutil, subprocess, sys, time
from concurrent.futures import ThreadPoolExecutor, as_completed
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8")
RENDER = str((lambda l: l if l.exists() else Path.home() / ".claude/skills/motionmaxxing/scripts/render.mjs")(Path(__file__).resolve().parent.parent / "motor-render" / "render.mjs"))   # motor dentro da skill (motor-render/), senão a motionmaxxing
ap = argparse.ArgumentParser()
ap.add_argument("html"); ap.add_argument("out")
ap.add_argument("--scale", default="2"); ap.add_argument("--crf", default="18"); ap.add_argument("--audio")
ap.add_argument("--workers", type=int, default=2); ap.add_argument("--seg", type=float, default=5.0)
def _tem_qsv():   # pacote: Intel Quick Sync só se existir neste PC; senão o processador (x264)
    try: return subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1", "-c:v", "h264_qsv", "-f", "null", "-"], capture_output=True).returncode == 0
    except Exception: return False
ap.add_argument("--codec", default=os.environ.get("CODEC_RENDER") or ("qsv" if _tem_qsv() else "x264"), choices=["qsv", "x264", "nvenc"]); ap.add_argument("--fps", type=int, default=30)
ap.add_argument("--dur", type=float); ap.add_argument("--so", help="A-B: refazer só os pedaços que tocam esse trecho (s)")
ap.add_argument("--shutter", type=float, help="motion blur: ângulo do obturador (180 = cinema)"); ap.add_argument("--subframes", type=int, default=8)
ap.add_argument("--blur-so", help="A-B,C-D: motion blur só nesses trechos (s); sem isto, no filme inteiro")
ap.add_argument("--blur-auto", action="store_true", help="acha sozinho os trechos de movimento rápido (movimento.mjs) e borra só eles")
ap.add_argument("--limiar", type=float, default=20.0, help="--blur-auto: px por quadro (no quadro de 1080) a partir do qual borra")
ap.add_argument("--sem-blur", action="store_true", help="sem motion blur, mesmo que o cache tenha (apaga o blur.json)")
a = ap.parse_args()
MOV = str(Path(__file__).resolve().parent.parent / "motor-render" / "movimento.mjs")

html = Path(a.html).resolve(); film = html.parent; out = Path(a.out).resolve()
env = dict(os.environ)
env.setdefault("COMSPEC", r"C:\Windows\System32\cmd.exe")
env.setdefault("CHROME_PATH", "C:/Program Files/Google/Chrome/Application/chrome.exe")
if a.dur: dur = a.dur
else:
    m = re.search(r"window\.DUR\s*=\s*([\d.]+)", (film / "words.js").read_text(encoding="utf-8"))
    if not m: sys.exit("sem duração: passe --dur")
    dur = float(m.group(1))
N = round(dur * a.fps); S = max(1, round(a.seg * a.fps))
cache = film / "_seg" / re.sub(r"[^\w.-]+", "_", out.stem)
cache.mkdir(parents=True, exist_ok=True)
# trechos com motion blur (segundos). None = filme inteiro; [] = nenhum
blurf = cache / "blur.json"
lista = []
if a.sem_blur:
    blurf.unlink(missing_ok=True); a.shutter = None
elif a.blur_auto:
    a.shutter = a.shutter or 180.0
    print(f"medindo o movimento (motion blur automático, > {a.limiar:g} px por quadro)...", flush=True)
    r = subprocess.run(["node", MOV, str(html), "--limiar", f"{a.limiar:g}"], cwd=film, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace")
    if r.returncode != 0: sys.exit("movimento.mjs falhou:\n" + r.stderr[-1500:])
    print("\n".join(l for l in r.stderr.splitlines() if not re.fullmatch(r"\s+\d+ s", l)), flush=True)
    ult = r.stdout.strip().splitlines()
    lista = [tuple(float(v) for v in x.split("-")) for x in (ult[-1] if ult else "").split(",") if x]
    blurf.write_text(json.dumps({"shutter": a.shutter, "subframes": a.subframes, "trechos": lista}), encoding="utf-8")
elif a.shutter:
    lista = None if not a.blur_so else [tuple(float(v) for v in x.split("-")) for x in a.blur_so.split(",")]
    blurf.write_text(json.dumps({"shutter": a.shutter, "subframes": a.subframes, "trechos": lista}), encoding="utf-8")
elif blurf.exists():   # painel ou correção sem opção de blur: herda o blur do 4K que fez este cache
    b = json.loads(blurf.read_text(encoding="utf-8")); a.shutter, a.subframes, lista = b["shutter"], b["subframes"], b["trechos"]
    print(f"usando o motion blur do 4K anterior ({'filme inteiro' if lista is None else f'{len(lista)} trechos'}; --sem-blur desliga)", flush=True)
BL = []   # em quadros
if a.shutter:
    BL = [(0, N)] if lista is None else sorted((max(0, round(x * a.fps)), min(N, round(y * a.fps))) for x, y in lista if y > x)
cortes = sorted({0, N, *range(0, N, S)})   # 09/12: não corta mais nas bordas do blur (cada pedaço borra só os quadros da lista)
segs = []
for k0, k1 in zip(cortes, cortes[1:]):
    if k1 > k0: segs.append((len(segs), k0, k1, any(b0 < k1 and b1 > k0 for b0, b1 in BL)))
def blur_de(s):
    """trechos de blur dentro do pedaço (segundos do filme), para o --blur-so do render.mjs; '' = sem blur"""
    _, k0, k1, bl = s
    return ",".join(f"{max(b0, k0) / a.fps:.6f}-{min(b1, k1) / a.fps:.6f}" for b0, b1 in BL if b0 < k1 and b1 > k0) if bl else ""
def cfg_de(s): return json.dumps({"shutter": a.shutter if s[3] else None, "subframes": a.subframes if s[3] else None, "blur": blur_de(s)})
def cfgf(i): return cache / f"seg_{i:03d}.cfg"
# TRAVA (12/11): o painel não começa outro render enquanto este roda (2 renders 4K juntos = 4 navegadores = o PC cai).
# Renovada a cada pedaço; o painel ignora trava com mais de 10 min sem renovar (render que morreu sem apagar).
TRAVA = film / "_seg" / "rodando.txt"
TRAVA.write_text(f"{out.name} · {time.ctime()}", encoding="utf-8")
atexit.register(lambda: TRAVA.unlink(missing_ok=True))
sig ={"html": html.name, "scale": a.scale, "crf": a.crf, "codec": a.codec, "fps": a.fps, "seg": S, "N": N, "v": 2}   # 09/12: o blur vai por pedaço (seg_NNN.cfg)
sigf = cache / "opcoes.json"
mesmo = sigf.exists() and json.loads(sigf.read_text(encoding="utf-8")) == json.loads(json.dumps(sig))   # 03/12: o JSON volta tupla como lista; sem o ida-e-volta o --so nunca usava o cache com --blur-so

def livre_gb():
    """memória física livre (GB) no Windows; se não conseguir medir, devolve 99."""
    try:
        import ctypes
        class M(ctypes.Structure):
            _fields_ = [("l", ctypes.c_ulong), ("load", ctypes.c_ulong), ("tot", ctypes.c_ulonglong), ("avail", ctypes.c_ulonglong),
                        ("tp", ctypes.c_ulonglong), ("ap", ctypes.c_ulonglong), ("tv", ctypes.c_ulonglong), ("av", ctypes.c_ulonglong), ("ae", ctypes.c_ulonglong)]
        m = M(); m.l = ctypes.sizeof(M); ctypes.windll.kernel32.GlobalMemoryStatusEx(ctypes.byref(m)); return m.avail / 2**30
    except Exception:
        return 99.0

def arq(i): return cache / f"seg_{i:03d}.mp4"
if a.so:
    x0, x1 = (float(v) for v in a.so.split("-"))
    if not mesmo: print("aviso: o cache foi feito com outras opções (ou não existe): refazendo tudo")
    fazer = [s for s in segs if not mesmo or not arq(s[0]).exists() or (s[1] / a.fps < x1 and s[2] / a.fps > x0)
             or not cfgf(s[0]).exists() or cfgf(s[0]).read_text(encoding="utf-8") != cfg_de(s)]   # blur do pedaço mudou = refaz
else:
    fazer = segs
sigf.write_text(json.dumps(sig), encoding="utf-8")

def render(s):
    i, f0, f1, bl = s
    cmd = ["node", RENDER, str(html), str(arq(i)), "--scale", a.scale, "--crf", a.crf, "--fps", str(a.fps),
           "--from", f"{f0 / a.fps:.6f}", "--to", f"{f1 / a.fps:.6f}"]
    if bl:
        cmd += ["--shutter", f"{a.shutter:g}", "--subframes", str(a.subframes)]
        if BL != [(0, N)]: cmd += ["--blur-so", blur_de(s)]
    cfgf(i).unlink(missing_ok=True)
    if a.codec != "x264": cmd += ["--codec", a.codec]
    t = time.time()
    avisou = False
    while livre_gb() < 2.5:   # não começa um pedaço novo com a memória apertada
        if not avisou:        # 03/12: sem este aviso, a espera parecia render travado (outra sessão renderizando ao mesmo tempo)
            print(f"  pedaço {i:02d} esperando memória livre ({livre_gb():.1f} GB < 2.5 GB; outro render ou Chrome aberto?)", flush=True); avisou = True
        time.sleep(5)
    r = subprocess.run(cmd, cwd=film, env=env, capture_output=True, text=True, encoding="utf-8", errors="replace",
                       creationflags=0x00004000 if os.name == "nt" else 0)   # BELOW_NORMAL_PRIORITY_CLASS: o PC continua respondendo
    if r.returncode != 0 or not arq(i).exists() or arq(i).stat().st_size == 0:
        raise RuntimeError(f"pedaço {i} falhou:\n{r.stderr[-1500:]}")
    cfgf(i).write_text(cfg_de(s), encoding="utf-8")
    return i, time.time() - t

t0 = time.time()
print(f"render turbo: {len(segs)} pedaços de até {S} quadros ({dur:.2f} s), refazendo {len(fazer)}, {a.workers} ao mesmo tempo, codec {a.codec}"
      + (f", motion blur {a.shutter:g}° x {a.subframes} em {sum(b1 - b0 for b0, b1 in BL) / a.fps:.1f} s" if a.shutter else ""), flush=True)
def custo(s):
    _, k0, k1, bl = s
    q = sum(max(0, min(b1, k1) - max(b0, k0)) for b0, b1 in BL) if bl else 0
    return (k1 - k0) + q * (a.subframes - 1)
fazer = sorted(fazer, key=lambda s: -custo(s))   # os mais caros primeiro; CÓPIA (segs fica na ordem do filme)
with ThreadPoolExecutor(max_workers=a.workers) as ex:
    futs = [ex.submit(render, s) for s in fazer]
    for f in as_completed(futs):
        i, el = f.result(); print(f"  pedaço {i:02d} pronto em {el:.0f} s", flush=True); TRAVA.touch()

lista = cache / "lista.txt"
lista.write_text("".join(f"file '{arq(i).as_posix()}'\n" for i, *_ in sorted(segs, key=lambda s: s[1])), encoding="utf-8")
cmd = ["ffmpeg", "-y", "-v", "error", "-f", "concat", "-safe", "0", "-i", str(lista)]
if a.audio: cmd += ["-i", str((film / a.audio) if not Path(a.audio).is_absolute() else a.audio)]
cmd += ["-map", "0:v"] + (["-map", "1:a", "-c:a", "aac", "-b:a", "320k", "-ar", "48000"] if a.audio else []) + \
       ["-c:v", "copy", "-t", f"{N / a.fps:.6f}", "-movflags", "+faststart", str(out)]
subprocess.run(cmd, check=True)
ev = cache / "seg_000.mp4.events.json"
if ev.exists(): shutil.copy(ev, out.with_name(out.name + ".events.json"))   # os eventos são do filme inteiro (iguais em todo pedaço)
pr = subprocess.run(["ffprobe", "-v", "error", "-count_packets", "-select_streams", "v:0", "-show_entries", "stream=nb_read_packets,width,height",
                     "-of", "csv=p=0", str(out)], capture_output=True, text=True).stdout.strip()
print(f"ok em {time.time() - t0:.0f} s -> {out}  ({pr}; esperado {N} quadros)")
