"""VOZ PRO (10/12/2026). O Alemão aprovou a versão 3 da comparação: "3 ajustada, esse audio foi o melhor".
Receita do referência de áudio (referencias/audio-pro), com o EQ medido em cada voz:
  limpeza  highpass 50 Hz
  EQ       corpo 120 Hz · presença 2,5 kHz · brilho em prateleira a partir de 7 kHz
  compressor do vídeo   -32,7 dB · 3,4:1 · ataque 27,7 ms · soltura 50 ms · +6,8 dB · joelho suave
  de-esser (o agudo que o brilho realça)
  ganho final medido: a voz entra em ENTRA (-20 LUFS) e sai em SAI (-23 LUFS), o nível que os mix.py esperam.
O volume final (limiter, -14 LUFS) continua no fim de cada mix.py.

EQ: a voz é comparada com a do reel (ALVO: nível por terço de oitava, igualado em 1 kHz) e corrige METADE da diferença,
no máximo ±5 dB. O brilho é +4 dB fixo (é a receita), menos se a voz já tem agudo sobrando em 6–8 kHz.
Voz sem grave próprio (feminina ou já cortada) não ganha corpo: o ALVO é voz masculina.
Na voz do Alemão (microfone USB de mesa, Instagram 1012) dá corpo +5, presença -5, brilho +4: é a versão 3 aprovada.

Uso no mix.py (na pasta do film):
    sys.path.insert(0, str(Path(os.environ.get("EDITAR_VIDEO_SKILL", SKILL_PADRAO)) / "scripts")); import voz_pro
    VOZ = voz_pro.filtro([MED / f"{s}.wav" for s in takes])      # mede tudo junto: o mesmo EQ em todos os takes
    fc.append(f"[{i}:a]volume={-20 - lufs(take):.1f}dB,{VOZ}[v{i}]")   # cada take nivelado em -20 LUFS antes
Linha de comando:
    python voz_pro.py <entrada.wav> <saida.wav>     nivela em -20 LUFS, aplica e grava (sai em ~-23 LUFS)
    python voz_pro.py --mede <a.wav> [<b.wav> ...]  só mostra o EQ e a cadeia que usaria
"""
import re, subprocess, sys
from pathlib import Path
import numpy as np

ENTRA, SAI = -20.0, -23.0
COMP = "acompressor=threshold=-32.7dB:ratio=3.4:attack=27.7:release=50:makeup=2.19:knee=6"
DEESS = "deesser=i=0.4"
CENTROS = [31.5, 40, 50, 63, 80, 100, 125, 160, 200, 250, 315, 400, 500, 630, 800, 1000, 1250, 1600, 2000, 2500, 3150,
           4000, 5000, 6300, 8000, 10000, 12500, 16000]
# voz do reel do referência de áudio (5–45 s, só onde tem fala), dB por terço de oitava, 1 kHz = 0. Medido com referencias/audio-pro/ltas.py
ALVO = [-18.3, -16.7, -5.8, -1.2, 8.4, 13.3, 15.6, 11.4, 14.6, 15.4, 11.1, 8.3, 8.5, 6.8, 5.4, 0.0, -0.8, -0.6, -0.7, -0.5, -3.3,
        -1.7, 0.4, 3.0, 5.9, 6.9, 5.2, -1.2]
BANDAS = {"corpo": [100, 125, 160], "presenca": [1600, 2000, 2500, 3150], "brilho": [6300, 8000]}

def _pcm(f, sr=44100):
    r = subprocess.run(["ffmpeg", "-v", "error", "-i", str(f), "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"], capture_output=True, check=True)
    return np.frombuffer(r.stdout, dtype=np.float32)

def espectro(arquivos, sr=44100):
    """nível por terço de oitava (dB, 1 kHz = 0) só nos trechos com fala"""
    x = np.concatenate([_pcm(f, sr) for f in arquivos])
    n, hop = 4096, 2048
    if len(x) < n * 4: return None
    fr = np.lib.stride_tricks.sliding_window_view(x, n)[::hop] * np.hanning(n)
    rms = np.sqrt((fr ** 2).mean(1)); fr = fr[rms > np.percentile(rms, 40)]
    P = (np.abs(np.fft.rfft(fr, axis=1)) ** 2).mean(0); f = np.fft.rfftfreq(n, 1 / sr)
    v = np.array([10 * np.log10(P[(f >= c / 2 ** (1 / 6)) & (f < c * 2 ** (1 / 6))].sum() + 1e-20) for c in CENTROS])
    return v - v[CENTROS.index(1000)]

def ganhos(arquivos):
    v = espectro(arquivos)
    if v is None: return {"corpo": 0.0, "presenca": 0.0, "brilho": 4.0}   # voz curta demais para medir: só a receita
    dif = {k: float(np.mean([ALVO[CENTROS.index(c)] - v[CENTROS.index(c)] for c in cs])) for k, cs in BANDAS.items()}
    g = {k: round(float(np.clip(dif[k] / 2, -5, 5)), 1) for k in ("corpo", "presenca")}
    # o ALVO é voz masculina. Voz sem nada em 100–160 Hz (feminina, ou gravação que já veio cortada; cliente 1012: -32 dB)
    # não ganha corpo: ali só subiria ruído e batida no microfone. Na voz do Alemão essa faixa está em +0,5 dB.
    if np.mean([v[CENTROS.index(c)] for c in BANDAS["corpo"]]) < -12: g["corpo"] = min(g["corpo"], 0.0)
    g["brilho"] = 4.0 if dif["brilho"] >= 0 else round(float(np.clip(4 + dif["brilho"] / 2, 0, 4)), 1)
    return g

def lufs(f, af=None):
    err = subprocess.run(["ffmpeg", "-hide_banner", "-i", str(f), "-af", (af + "," if af else "") + "ebur128", "-f", "null", "-"],
                         capture_output=True, text=True).stderr
    v = re.findall(r"I:\s+(-?[\d.]+) LUFS", err)
    return float(v[-1]) if v else -70.0

def filtro(arquivos, saida=SAI, mostra=True):
    """cadeia ffmpeg para voz que ENTRA nivelada em -20 LUFS; sai em `saida` LUFS"""
    arquivos = [Path(a) for a in arquivos if Path(a).exists()]
    g = ganhos(arquivos) if arquivos else {"corpo": 0.0, "presenca": 0.0, "brilho": 4.0}
    eq = (f"highpass=f=50:p=2,equalizer=f=120:t=q:w=1:g={g['corpo']},equalizer=f=2500:t=q:w=1.2:g={g['presenca']},"
          f"highshelf=f=7000:g={g['brilho']}")
    cadeia = f"{eq},{COMP},{DEESS}"
    # quanto a cadeia muda o volume (média dos takes que dá para medir, ponderada pela duração)
    soma, peso = 0.0, 0.0
    for a in arquivos:
        li = lufs(a)
        if li < -60: continue
        lo = lufs(a, f"volume={ENTRA - li:.2f}dB,{cadeia}")
        if lo < -60: continue
        d = len(_pcm(a, 8000)) / 8000; soma += (lo - ENTRA) * d; peso += d
    delta = soma / peso if peso else -4.5   # -4,5 dB foi o medido na voz do Alemão
    final = f"{cadeia},volume={saida - ENTRA - delta:.2f}dB"
    if mostra: print(f"voz pro: corpo {g['corpo']:+.1f} dB · presença {g['presenca']:+.1f} dB · brilho {g['brilho']:+.1f} dB · compressor do vídeo · ganho final {saida - ENTRA - delta:+.1f} dB", flush=True)
    return final

if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    a = sys.argv[1:]
    if not a or a[0] in ("-h", "--help"): sys.exit(__doc__)
    if a[0] == "--mede":
        print(filtro(a[1:]))
    else:
        ent, sai = Path(a[0]), Path(a[1])
        f = filtro([ent])
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(ent), "-af", f"volume={ENTRA - lufs(ent):.2f}dB,{f}", "-ar", "48000", str(sai)], check=True)
        print(f"ok {sai}  ({lufs(sai):.1f} LUFS)")
