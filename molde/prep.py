"""MOLDE · prepara os planos de um vídeo novo para os padrões de legenda (styles/MODELOS.md).   Uso: prep.py [--4k]
Copiar a pasta molde-film para <pasta dos vídeos>/edit/film/ e preencher SEG (trechos escolhidos da transcrição).
Faz: corte de cada trecho a 30 fps começando em 0,000 s, grade leve, HDR do iPhone (HLG) → SDR bt709 pela LUT hlg2sdr.cube,
sombras de tela ASSADAS no plano (topo e baixo; tirar se o padrão não precisar), voz por trecho e words.js (SHOTS/WORDS/DUR).
Transcrição antes: video-use/helpers/transcribe_batch.py <pasta dos vídeos> --edit-dir <pasta dos vídeos>/edit"""
import glob, json, subprocess, sys
from pathlib import Path
FILM = Path(__file__).resolve().parent; P = FILM.parent.parent          # <pasta dos vídeos>/edit/film  ->  <pasta dos vídeos>
HI = "--4k" in sys.argv
OUT = FILM / ("media4k" if HI else "media"); OUT.mkdir(parents=True, exist_ok=True)
W, H = (2160, 3840) if HI else (720, 1280)
G = "unsharp=5:5:" + ("0.5" if HI else "0.3")   # 26/11: sem eq de cor (Alemão: "mantenha as cores do vídeo originais")
SEG = [  # (id do plano, arquivo sem extensão, início s, fim s): PREENCHER com os trechos escolhidos. Ex.: ("s1", "MEU_VIDEO", 12.40, 58.10),
]
EXT = next((f.suffix for s in SEG for f in sorted(P.glob(glob.escape(s[1]) + ".*")) if f.suffix.lower() in (".mp4", ".mov", ".m4v", ".mkv", ".webm")), ".mp4")   # extensão dos brutos, achada sozinha
# sombra no topo (fundo de parede branca): o texto branco da colagem precisa de contraste. Vai "assada" no plano,
# para o recorte da pessoa (texto atrás) sair do mesmo quadro já escurecido e casar com o fundo.
from PIL import Image
import numpy as np
GRAD = FILM / f"topo_{W}.png"
yy = np.linspace(0, 1, H)[:, None]
al = np.clip(np.where(yy < .36, .58 * (1 - yy / .36) ** 1.6, 0), 0, 1) * 0   # sem sombra: este modelo não usa (a legenda tem brilho próprio)
Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), np.repeat((al * 255).astype(np.uint8), W, 1)]), "RGBA").save(GRAD)
# sombra de baixo (antes era o .shade do CSS, por cima do plano): agora assada no plano DEPOIS da LUT, igual ao CSS
# (0 em 55 %, .35 em 75 %, .2 em 100 %). Assim a cópia recortada da pessoa sai já escurecida e não fica mais clara que o fundo.
BAIXO = FILM / f"baixo_{W}.png"
ab = np.interp(yy[:, 0], [0, .55, .75, 1], [0, 0, .35, .2])[:, None] * 0
Image.fromarray(np.dstack([np.zeros((H, W, 3), np.uint8), np.repeat((ab * 255).round().astype(np.uint8), W, 1)]), "RGBA").save(BAIXO)
# iPhone grava em HDR (HLG/bt2020). Antes o plano ia marcado como HLG e o Chrome convertia sozinho, mas o recorte (webm)
# saía sem marcação e ficava esbranquiçado. Agora tudo vira SDR bt709 aqui, com a LUT hlg2sdr.cube ajustada em cima de
# como o Chrome mostrava esses mesmos quadros (mesma cor que o Alemão aprovou). setpts=N/30: todo plano começa em 0,000s
# (alguns começavam em 0,033s e o recorte ficava 1 quadro fora = "duas pessoas").
SDR = "scale=in_color_matrix=bt2020:in_range=tv,format=rgb24,lut3d=file=hlg2sdr.cube:interp=tetrahedral[sdr];[sdr][2:v]overlay=0:0:format=rgb,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
# Take SDR (Android, câmera comum, tela gravada): mesma montagem, SEM a LUT do iPhone (17/11: antes a LUT ia em todo take e estragava a cor do SDR).
SDR_COMUM = "scale=in_range=tv,format=rgb24[sdr];[sdr][2:v]overlay=0:0:format=rgb,scale=out_color_matrix=bt709:out_range=tv,format=yuv420p"
_hdr = {}
def eh_hdr(f):
    if f not in _hdr:
        t = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries", "stream=color_transfer,color_primaries", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout
        _hdr[f] = any(k in t for k in ("arib-std-b67", "smpte2084", "bt2020"))
    return _hdr[f]
TAG = ["-colorspace", "bt709", "-color_primaries", "bt709", "-color_trc", "bt709", "-color_range", "tv"]
# 09/12: codificar na RTX (NVENC) quando der: 4 s de 4K HDR em 21,5 s contra 35,9 s do x264, mesma qualidade (PSNR igual contra uma
# versão sem perda) e o Chrome mostra o quadro certo. Só quadros-chave como o -g 1 do x264: no NVENC isso é -g 0. --x264 volta ao antigo.
def _tem_nvenc():
    try: return subprocess.run(["ffmpeg", "-v", "error", "-f", "lavfi", "-i", "color=s=256x256:d=0.1", "-c:v", "h264_nvenc", "-g", "0", "-f", "null", "-"], capture_output=True).returncode == 0
    except Exception: return False
# 10/12 (Alemão: "atualizar a skill pra não usar mais a placa de vídeo"): a RTX causou TDR + tela azul no render 4K. Padrão agora é o
# processador (x264); a NVIDIA só com --nvenc pedido de propósito.
NV = "--nvenc" in sys.argv and _tem_nvenc()
COD = (["-c:v", "h264_nvenc", "-preset", "p5", "-tune", "hq", "-rc", "vbr", "-cq", "18" if HI else "20", "-b:v", "0", "-g", "0", "-profile:v", "high"] if NV
       else ["-c:v", "libx264", "-preset", "fast", "-crf", "18" if HI else "20", "-g", "1"])
print("codificando na", "placa NVIDIA (NVENC)" if NV else "CPU (x264)", flush=True)
def dur(f): return float(subprocess.run(["ffprobe", "-v", "error", "-show_entries", "format=duration", "-of", "csv=p=0", str(f)], capture_output=True, text=True).stdout)
off, shots, ws = 0.0, [], []
# PREPARO TURBO (Alemão, 12/11): os planos são feitos 3 AO MESMO TEMPO (o filtro de cor do HDR usa um núcleo só; o processador tem 12).
# A voz e o words.js continuam em ordem, depois, porque dependem da duração real de cada plano. --seq volta ao modo um por vez.
from concurrent.futures import ThreadPoolExecutor
# 26/11 (cliente 2611): a LUT hlg2sdr.cube deixava a blusa VERMELHA LARANJA. HDR agora vai por tone-map (hable, sem dessaturar)
# no início e segue o caminho SDR comum. A LUT fica só como referência (prep.py.bak-lut-2611).
TM = "zscale=t=linear:npl=203,format=gbrpf32le,zscale=p=bt709,tonemap=hable:desat=0,zscale=t=bt709:m=bt709:r=tv,format=yuv420p,"
def plano(seg):
    sid, src, a, b = seg
    subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", str(P / f"{src}{EXT}"), "-i", str(GRAD), "-i", str(BAIXO),
                    "-filter_complex", f"[0:v]{TM if eh_hdr(P / f"{src}{EXT}") else ""}fps=30,setpts=N/30/TB,scale={W}:{H}:force_original_aspect_ratio=increase:flags=lanczos,crop={W}:{H},{G}[v];[v][1:v]overlay=0:0,format=yuv420p,{SDR_COMUM},setparams=color_primaries=bt709:color_trc=bt709:colorspace=bt709:range=tv", "-an",
                    *COD, *TAG, str(OUT / f"{sid}.mp4")], check=True, cwd=FILM)
with ThreadPoolExecutor(max_workers=1 if "--seq" in sys.argv else 3) as ex: list(ex.map(plano, SEG))
for sid, src, a, b in SEG:
    path = P / f"{src}{EXT}"
    real = dur(OUT / f"{sid}.mp4")
    if not HI:
        subprocess.run(["ffmpeg", "-nostdin", "-v", "error", "-y", "-ss", str(a), "-t", str(b - a), "-i", str(path), "-vn", "-map", "0:a:0",
                        "-af", f"highpass=f=80,atrim=0:{real:.3f},afade=t=in:st=0:d=0.03,afade=t=out:st={real-0.08:.3f}:d=0.08", "-ar", "48000", "-ac", "2", str(OUT / f"{sid}.wav")], check=True)
    words = [w for w in json.load(open(P / f"edit/transcripts/{src}.json", encoding="utf-8"))["words"] if w.get("type") == "word"]
    shots.append([sid, round(off, 3), round(off + real, 3), a])
    ws += [[w["text"], round(w["start"] - a + off, 3)] for w in words if a <= w["start"] < b]
    off += real; print(sid, f"{real:.3f}", flush=True)
if not HI:
    (FILM / "words.js").write_text("window.SHOTS = " + json.dumps(shots) + ";\nwindow.WORDS = " + json.dumps(ws, ensure_ascii=False) + f";\nwindow.DUR = {off:.3f};\n", encoding="utf-8")
print("total", round(off, 3))
