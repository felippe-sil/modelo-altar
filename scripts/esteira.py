"""ESTEIRA (09/12/2026) · UM COMANDO SÓ para montar e conferir um vídeo, refazendo só o que mudou desde a última vez.

  uv run --project /d/CLAUDE/video-use python -I "<skill>/scripts/esteira.py" "<film>"                    (até a folha de prévia)
  ... "<film>" --ate previa                                                                                  (+ prévia 720p)
  ... "<film>" --ate 4k --saida "<pasta>/edit/<Cliente> NN - editado DDMM.mp4" [--blur-auto]                 (+ planos 4K + render 4K)
  opções: --refaz prep,rosto,...   força etapas · --anuncio   regras de anúncio na conferência
          --segue   não para quando a conferência acha FALHA · --out <pasta>   onde vão folha/regras/prévia (padrão <film>/_conferencia)

Etapas, nesta ordem. Cada uma só roda se o que ela LÊ mudou (tamanho/data dos arquivos; estado em <film>/_esteira.json) ou se o
que ela GRAVA sumiu. Etapa sem o arquivo dela no film (sem prep.py, sem mix.py, index.html sem rosto.js) é pulada.
  prep      film/prep.py              -> media/*.mp4, media/*.wav, words.js (+ acerta_palavras.py: começo das palavras pela voz)
  rosto     scripts/rosto_yunet.py    -> rosto.js         (só se o index.html carrega rosto.js)
  sfx       scripts/sfx_auto.py       -> sfx.json         (só se o mix.py usa o sfx.json)
  mix       film/mix.py               -> audio-mix.wav
  regras    scripts/conferir_regras.mjs -> <out>/regras.jpg  (FALHA para a esteira; corrigir e rodar de novo)
  folha     scripts/folha_previa.py   -> <out>/folha.jpg
  previa    render_turbo index.html   -> <out>/previa 720p.mp4      (--ate previa ou 4k)
  prep4k    film/prep.py --4k         -> media4k/ (confere: todo plano do words.js, com a duração do 720p)   (--ate 4k)
  render4k  render_turbo index-4k.html -> --saida (2 navegadores; com --blur-auto, motion blur só onde algo anda rápido)
Antes de renderizar, confere se já tem render rodando no PC (nunca 2 ao mesmo tempo) e espera ele acabar.
"""
import argparse, hashlib, json, os, re, subprocess, sys, time
from pathlib import Path

sys.stdout.reconfigure(encoding="utf-8"); sys.stderr.reconfigure(encoding="utf-8")
SKILL = Path(__file__).resolve().parent.parent
VU = str(SKILL / "transcricao")   # pacote: a transcrição e as dependências moram dentro da skill
UV = ["uv", "run", "-q", "--project", VU]
ETAPAS = ["prep", "rosto", "sfx", "mix", "regras", "folha", "previa", "prep4k", "render4k"]
ap = argparse.ArgumentParser()
ap.add_argument("film"); ap.add_argument("--ate", default="folha", choices=["folha", "previa", "4k"])
ap.add_argument("--refaz", default=""); ap.add_argument("--anuncio", action="store_true"); ap.add_argument("--segue", action="store_true")
ap.add_argument("--blur-auto", action="store_true"); ap.add_argument("--saida"); ap.add_argument("--out")
a = ap.parse_args()
film = Path(a.film).resolve()
if not (film / "index.html").exists(): sys.exit(f"não achei {film / 'index.html'}")
out = Path(a.out).resolve() if a.out else film / "_conferencia"; out.mkdir(parents=True, exist_ok=True)
if a.ate == "4k" and not a.saida: sys.exit("--ate 4k precisa de --saida \"<pasta>/edit/<Cliente> NN - editado DDMM.mp4\"")
env = dict(os.environ, PYTHONIOENCODING="utf-8", EDITAR_VIDEO_SKILL=str(SKILL))   # 10/12: os mix.py acham o scripts/voz_pro.py por aqui
env.setdefault("COMSPEC", r"C:\Windows\System32\cmd.exe"); env.setdefault("CHROME_ARGS", "--disable-gpu")
env.setdefault("CHROME_PATH", next((str(c) for c in (Path(os.environ.get("ProgramFiles", "C:/Program Files")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("ProgramFiles(x86)", "C:/Program Files (x86)")) / "Google/Chrome/Application/chrome.exe",
    Path(os.environ.get("LOCALAPPDATA", "")) / "Google/Chrome/Application/chrome.exe") if c.exists()), "C:/Program Files/Google/Chrome/Application/chrome.exe"))
estf = film / "_esteira.json"
est = json.loads(estf.read_text(encoding="utf-8")) if estf.exists() else {}
refaz = {x.strip() for x in a.refaz.split(",") if x.strip()}

def arquivos(*padroes):
    fs = []
    for p in padroes: fs += sorted(film.glob(p))
    return [f for f in fs if f.is_file() and not f.name.startswith("_")]
def assinatura(fs):
    h = hashlib.sha1()
    for f in fs:
        s = f.stat(); h.update(f"{f.relative_to(film)}|{s.st_size}|{s.st_mtime_ns}\n".encode())
    return h.hexdigest()
def le(f): return (film / f).read_text(encoding="utf-8", errors="ignore") if (film / f).exists() else ""
COMP = ("index.html", "*.js", "*.css")   # o que muda a composição

def roda(nome, cmd, cwd=film, ok=(0,)):
    t = time.time(); print(f"\n== {nome}: {' '.join(str(c) for c in cmd[-4:])}", flush=True)
    r = subprocess.run([str(c) for c in cmd], cwd=cwd, env=env)
    print(f"   {nome} em {time.time() - t:.0f} s (código {r.returncode})", flush=True)
    if r.returncode not in ok: sys.exit(f"etapa {nome} falhou (código {r.returncode}); nada depois dela rodou")
    return r.returncode

def render_rodando():
    """outro render (render.mjs) rodando no PC? (Windows)"""
    try:
        r = subprocess.run(["powershell", "-NoProfile", "-Command",
                            "Get-CimInstance Win32_Process -Filter \"Name='node.exe'\" | Where-Object { $_.CommandLine -match 'render\\.mjs' } | Measure-Object | Select-Object -ExpandProperty Count"],
                           capture_output=True, text=True, timeout=30)
        return int((r.stdout or "0").strip() or 0)
    except Exception:
        return 0
def espera_render():
    avisou = False
    while render_rodando():
        if not avisou: print("   já tem um render rodando no PC; esperando ele acabar (nunca 2 renders juntos)...", flush=True); avisou = True
        time.sleep(15)

def etapa(nome, entradas, saidas, faz):
    """roda se: pedida em --refaz, ou entradas mudaram, ou alguma saída sumiu"""
    sig = assinatura(entradas)
    falta = [s for s in saidas if not s.exists()]
    if nome not in refaz and est.get(nome) == sig and not falta:
        print(f"-- {nome}: nada mudou, pulei", flush=True); return False
    faz()
    est[nome] = assinatura(entradas)   # de novo: a própria etapa pode ter mexido nas entradas (ex.: words.js)
    estf.write_text(json.dumps(est, indent=1), encoding="utf-8")
    return True

def shots():
    m = re.search(r"window\.SHOTS\s*=\s*(\[.*?\]);", le("words.js"), re.S)
    return [s[0] for s in json.loads(m.group(1))] if m else []
def dur(f):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True)
    try: return float(r.stdout.strip())
    except ValueError: return -1.0

T0 = time.time()
print(f"esteira: {film}  (até {a.ate}; saídas de conferência em {out})", flush=True)

# 1 prep
if (film / "prep.py").exists():
    def prep():
        roda("prep", UV + ["--with", "pillow", "--with", "numpy", "python", "-I", "prep.py"])
        # 10/12 (regras.md, "Legenda no tempo da fala"): o prep regrava o words.js; o words.whisper.js antigo ficou velho. Apaga e
        # acerta o começo das palavras que caem no silêncio pela energia da voz (acerta_palavras.py; guarda o novo words.whisper.js).
        (film / "words.whisper.js").unlink(missing_ok=True)
        roda("acerta_palavras", UV + ["--with", "numpy", "--with", "soundfile", "python", "-I", str(SKILL / "scripts" / "acerta_palavras.py"), str(film), "--aplicar"])
    etapa("prep", arquivos("prep.py"), [film / "words.js"], prep)
# 2 rosto
if "rosto.js" in le("index.html"):
    etapa("rosto", arquivos("words.js", "media/*.mp4"), [film / "rosto.js"],
          lambda: roda("rosto", UV + ["--with", "opencv-python-headless", "--with", "numpy", "python", "-I", SKILL / "scripts/rosto_yunet.py", film]))
# 3 sfx
if "sfx.json" in le("mix.py"):
    etapa("sfx", arquivos(*COMP, "sfx_perfil.json", "sfx_ajustes.json"), [film / "sfx.json"],
          lambda: roda("sfx", UV + ["--with", "numpy", "--with", "soundfile", "python", "-I", SKILL / "scripts/sfx_auto.py", film]))
# 4 mix
if (film / "mix.py").exists():
    etapa("mix", arquivos("mix.py", "sfx.json", "sfx_ajustes.json", "words.js", "media/*.wav"), [film / "audio-mix.wav"],
          lambda: roda("mix", UV + ["--with", "numpy", "--with", "soundfile", "python", "-I", "mix.py"]))
# 5 regras (código 2 = achou FALHA)
falhou = []
def regras():
    c = roda("regras", ["node", SKILL / "scripts/conferir_regras.mjs", "index.html", "--out", out] + (["--anuncio"] if a.anuncio else []), ok=(0, 2))
    if c == 2: falhou.append(1)
mudou = etapa("regras", arquivos(*COMP, "media/*.mp4"), [], regras)
if falhou and not a.segue:
    est.pop("regras", None); estf.write_text(json.dumps(est, indent=1), encoding="utf-8")   # roda de novo na próxima vez
    sys.exit(f"\nA CONFERÊNCIA ACHOU FALHA (lista acima; fotos em {out / 'regras.jpg'}). Corrija no comp.js e rode a esteira de novo "
             "(ou --segue, se a quebra for de propósito: nesse caso marque o elemento com data-conferir=\"ignorar\").")
# 6 folha
if (SKILL / "scripts/folha_previa.py").exists():
    etapa("folha", arquivos(*COMP, "sfx.json", "media/*.mp4"), [out / "folha.jpg"],
          lambda: roda("folha", UV + ["python", "-I", SKILL / "scripts/folha_previa.py", film, out / "folha.jpg"]))
# 7 prévia 720p
if a.ate == "previa":   # o 4K vem depois do ok na prévia: --ate 4k não refaz a prévia
    prev = out / "previa 720p.mp4"
    def previa():
        espera_render()
        roda("previa", UV + ["python", "-I", SKILL / "scripts/render_turbo.py", "index.html", prev, "--scale", "0.6667", "--crf", "23"]
             + (["--audio", "audio-mix.wav"] if (film / "audio-mix.wav").exists() else []))
    etapa("previa", arquivos(*COMP, "audio-mix.wav", "media/*.mp4"), [prev], previa)
# 8-9 4K
if a.ate == "4k":
    def prep4k():
        roda("prep4k", UV + ["--with", "pillow", "--with", "numpy", "python", "-I", "prep.py", "--4k"])
    if (film / "prep.py").exists():
        etapa("prep4k", arquivos("prep.py", "words.js"), [film / "media4k" / f"{s}.mp4" for s in shots()], prep4k)
    ruins = [s for s in shots() if not (film / "media4k" / f"{s}.mp4").exists() or abs(dur(film / "media4k" / f"{s}.mp4") - dur(film / "media" / f"{s}.mp4")) > 0.07]
    if ruins: sys.exit(f"media4k incompleto ou com duração diferente do 720p: {', '.join(ruins)}. Rode com --refaz prep4k (ou prep.py --4k --so {','.join(ruins)}).")
    if not (film / "index-4k.html").exists():
        h = le("index.html")
        if "window.MEDIA" in h: sys.exit("index-4k.html não existe e o index.html já define window.MEDIA: crie o index-4k.html à mão")
        (film / "index-4k.html").write_text(re.sub(r"(<script\b)", '<script>window.MEDIA = "media4k";</script>\n\\1', h, count=1), encoding="utf-8")
        print("   criei o index-4k.html (window.MEDIA = \"media4k\" antes do 1º script); conferir se o padrão usa window.MEDIA", flush=True)
    saida = Path(a.saida).resolve()
    def render4k():
        espera_render()
        roda("render4k", UV + ["python", "-I", SKILL / "scripts/render_turbo.py", "index-4k.html", saida, "--scale", "2", "--crf", "18"]
             + (["--audio", "audio-mix.wav"] if (film / "audio-mix.wav").exists() else []) + (["--blur-auto"] if a.blur_auto else []))
    etapa("render4k", arquivos(*COMP, "index-4k.html", "audio-mix.wav", "media4k/*.mp4"), [saida], render4k)

print(f"\nesteira pronta em {time.time() - T0:.0f} s.  Folha: {out / 'folha.jpg'}" + (f"  ·  regras: {out / 'regras.jpg'}" if (out / "regras.jpg").exists() else ""), flush=True)
