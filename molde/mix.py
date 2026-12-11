"""Mix do film (molde: editar-video/moldes/legendas-capcut/mix.py). Roda na pasta do próprio film.
Voz por trecho com ganho medido (cada take nivelado em -20 LUFS e tratado pela voz pro (scripts/voz_pro.py), que devolve em -23), música escolhida pelo perfil do nicho
(catalogo/nichos.md) e nivelada MUS_REL LU abaixo da voz (medida, não % fixo: cliente achou alto, 05/11),
efeitos do sfx.json (gerado pelo scripts/sfx_auto.py a partir dos eventos do render: whoosh nos cortes, cliques, riser no reveal), -14 LUFS."""
import json, os, re, subprocess, sys
from pathlib import Path
SKILL = Path(os.environ.get("EDITAR_VIDEO_SKILL", Path(__file__).resolve().parent))   # a esteira passa a pasta da skill
sys.path.insert(0, str(SKILL / "scripts"))
try: import voz_pro   # 10/12: VOZ PRO, a receita do referência de áudio com o EQ medido (versão 3 aprovada pelo Alemão)
except ImportError: sys.exit(f"não achei {SKILL / 'scripts/voz_pro.py'}: defina EDITAR_VIDEO_SKILL com a pasta da skill editar-video")

FILM = Path(__file__).resolve().parent; MED = FILM / "media"
MUSIC = os.environ.get("MUSICA_TRILHA")   # o pacote não traz música: só se a pessoa mandar a dela
if MUSIC and not Path(MUSIC).exists(): print("aviso: não achei a música", MUSIC); MUSIC = None
MUS_REL = 14      # pregação: fundo presente, 14 LU abaixo da voz
MUS_INI = float(os.environ.get("MUSICA_INICIO", "0"))   # de que segundo da música começar
js = (FILM / "words.js").read_text(encoding="utf-8")
shots = json.loads(re.search(r"window.SHOTS = (.*?);\n", js).group(1))
DUR = float(re.search(r"window.DUR = ([\d.]+);", js).group(1))

def lufs(f):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", "ebur128", "-f", "null", "-"], capture_output=True, text=True).stderr
    return float(re.findall(r"I:\s+(-?[\d.]+) LUFS", err)[-1])
GV = {s: round(-23 - lufs(MED / f"{s}.wav"), 1) for s, *_ in shots}
print("ganho por take", GV)
VOZ = voz_pro.filtro([MED / f"{s}.wav" for s, *_ in shots])   # o mesmo EQ em todos os takes
if MUSIC:
    mus_db = round(-23 - MUS_REL - lufs(MUSIC), 1)   # voz nivelada em -23 LUFS; música MUS_REL abaixo
    print("música", Path(MUSIC).name, f"{mus_db} dB ({MUS_REL} LU abaixo da voz)")

inp, fc = [], []
for i, (s, *_) in enumerate(shots):
    inp += ["-i", str(MED / f"{s}.wav")]; fc.append(f"[{i}:a]volume={GV[s] + 3:.1f}dB,{VOZ}[v{i}]")
fc.append("".join(f"[v{i}]" for i in range(len(shots))) + f"concat=n={len(shots)}:v=0:a=1[voz]")
k = len(shots); mix = ["[voz]"]
if MUSIC:   # sem música (versão compartilhada / PC sem o cache do CapCut): só voz e efeitos
    inp += ["-stream_loop", "-1", "-ss", str(MUS_INI), "-i", MUSIC]
    fc.append(f"[{k}:a]volume={mus_db}dB,atrim=0:{DUR},afade=t=in:d=0.3,afade=t=out:st={DUR-1.2}:d=1.2[mus]"); k += 1; mix.append("[mus]")
for s in json.loads((FILM / "sfx.json").read_text(encoding="utf-8")) if (FILM / "sfx.json").exists() else []:
    tr = f"atrim=start={s['ini_arquivo']}" + (f":end={s['fim_arquivo']}" if s.get("fim_arquivo") else "") + ",asetpts=PTS-STARTPTS,"
    inp += ["-i", s["arquivo"]]
    fc.append(f"[{k}:a]{tr}aresample=48000,aformat=channel_layouts=stereo,volume={s['vol']},adelay={int(s['t'] * 1000)}:all=1[{s['id']}]")
    mix.append(f"[{s['id']}]"); k += 1
fc.append("".join(mix) + f"amix=inputs={len(mix)}:duration=first:normalize=0,loudnorm=I=-14:TP=-1.5:LRA=11,alimiter=limit=0.75:level=false,atrim=0:{DUR}[out]")
subprocess.run(["ffmpeg", "-y", "-v", "error", *inp, "-filter_complex", ";".join(fc), "-map", "[out]", "-ar", "48000", "-ac", "2", str(FILM / "audio-mix.wav")], check=True)
print("ok", DUR, f"· {len(mix) - (2 if MUSIC else 1)} efeitos")
