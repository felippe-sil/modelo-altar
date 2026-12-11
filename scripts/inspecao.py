"""Inspeção final do vídeo exportado (ideia trazida da SUPEREDITOR, adaptada ao nosso fluxo).

Só lê o vídeo e grava o relatório e as folhas de conferência; não altera nada.

Uso (Claude, Git Bash):
  uv run --project /d/CLAUDE/video-use --with pillow --with numpy python <skill>/scripts/inspecao.py "<final.mp4>" [--film "<pasta>/edit/film"] [--out <pasta>] [--alvo -14]
Uso (Codex, PowerShell):
  . D:\\CODEX\\ambiente.ps1; uv run --project $VIDEOUSE --with pillow --with numpy python <skill>\\scripts\\inspecao.py "<final.mp4>" --film "<pasta>\\edit\\film" --out D:\\CODEX\\rascunhos\\<cliente>-<DDMM>\\qc

Sem --out, grava em <film>/qc. Sai com código 2 se houver FALHA.
"""
import argparse, json, os, re, subprocess, sys
import numpy as np
from PIL import Image, ImageDraw, ImageFont
sys.stdout.reconfigure(encoding="utf-8")   # 04/12: o console do Windows (cp1252) quebrava no ❌ do relatório

FONT = "C:/Windows/Fonts/arialbd.ttf"


def ff(args):
    r = subprocess.run(["ffmpeg", "-hide_banner", "-nostats", *args], capture_output=True, text=True, encoding="utf-8", errors="replace")
    return r.stderr


def probe(path):
    r = subprocess.run(["ffprobe", "-v", "error", "-show_streams", "-show_format", "-of", "json", path], capture_output=True, text=True)
    return json.loads(r.stdout)


def frac(s):
    a, b = (s.split("/") + ["1"])[:2]
    return float(a) / float(b) if float(b) else 0.0


def tc(t):
    return f"{int(t // 60)}:{t % 60:05.2f}"


def ler_words(film):
    """SHOTS, WORDS e DUR do words.js gerado pelo prep.py."""
    p = os.path.join(film, "words.js")
    if not os.path.exists(p):
        return None
    txt = open(p, encoding="utf-8").read()
    out = {}
    for k in ("SHOTS", "WORDS", "DUR"):
        m = re.search(r"window\.%s\s*=\s*(.*?);\s*$" % k, txt, re.M | re.S)
        out[k] = json.loads(m.group(1)) if m else None
    return out


def frases(words, dur, gap=0.3):
    """Agrupa as palavras em frases: separa no . ? ! ou numa pausa > gap.
    O words.js só tem o início de cada palavra; o fim é estimado pelo tamanho dela."""
    if not words:
        return []
    fr, cur = [], None
    for i, (w, t, *_) in enumerate(words):
        nxt = words[i + 1][1] if i + 1 < len(words) else dur
        fim = min(nxt, t + 0.12 + 0.07 * len(w))
        if cur is None:
            cur = {"ini": t, "fim": fim, "txt": w}; fr.append(cur)
        else:
            cur["fim"] = fim; cur["txt"] += " " + w
        if w[-1:] in ".?!" or nxt - fim > gap:
            cur = None
    return fr


def grab(video, t0, n, w, W, H, fps):
    """n quadros seguidos a partir de t0, na largura w."""
    h = int(round(w * H / W / 2)) * 2
    raw = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(0, t0):.3f}", "-i", video, "-frames:v", str(n),
                          "-vf", f"scale={w}:{h}", "-f", "rawvideo", "-pix_fmt", "rgb24", "-"], capture_output=True).stdout
    k = w * h * 3
    return [Image.frombytes("RGB", (w, h), raw[i * k:(i + 1) * k]) for i in range(len(raw) // k)]


def folha(imgs, labels, cols, out, titulo=None):
    if not imgs:
        return
    w, h = imgs[0].size
    pad, lab, top = 6, 22, (34 if titulo else 0)
    rows = (len(imgs) + cols - 1) // cols
    S = Image.new("RGB", (cols * (w + pad) + pad, top + rows * (h + lab + pad) + pad), "white")
    d = ImageDraw.Draw(S)
    f = ImageFont.truetype(FONT, 15); ft = ImageFont.truetype(FONT, 20)
    if titulo:
        d.text((pad, 7), titulo, fill="black", font=ft)
    for i, (im, lb) in enumerate(zip(imgs, labels)):
        x = pad + (i % cols) * (w + pad); y = top + pad + (i // cols) * (h + lab + pad)
        d.text((x, y), lb, fill="black", font=f)
        S.paste(im, (x, y + lab))
    S.save(out, quality=88)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--film"); ap.add_argument("--out"); ap.add_argument("--alvo", type=float, default=-14.0)
    a = ap.parse_args()
    video = os.path.abspath(a.video)
    film = a.film or os.path.join(os.path.dirname(video), "film")
    if not os.path.isdir(film):
        film = None
    out = a.out or (os.path.join(film, "qc") if film else None)
    if not out:
        sys.exit("Passe --out (a pasta do vídeo não tem film/).")
    os.makedirs(out, exist_ok=True)

    R = {"ok": [], "aviso": [], "falha": []}
    ok, aviso, falha = (lambda m: R["ok"].append(m)), (lambda m: R["aviso"].append(m)), (lambda m: R["falha"].append(m))

    # ---------- 1. arquivo ----------
    pr = probe(video)
    v = next(s for s in pr["streams"] if s["codec_type"] == "video")
    au = next((s for s in pr["streams"] if s["codec_type"] == "audio"), None)
    W, H = int(v["width"]), int(v["height"])
    fps = frac(v["r_frame_rate"]); afps = frac(v.get("avg_frame_rate", "0/1"))
    dur = float(pr["format"]["duration"])
    formatos = {(2160, 3840): "9:16 4K", (1080, 1920): "9:16 1080p", (720, 1280): "9:16 720p", (2880, 2160): "4:3 institucional", (1440, 1080): "4:3"}
    (ok if (W, H) in formatos else aviso)(f"Resolução {W}x{H} ({formatos.get((W, H), 'fora do padrão')})")
    (ok if abs(fps - afps) < 0.05 else falha)(f"fps {fps:.3f} (média {afps:.3f}) {'constante' if abs(fps - afps) < 0.05 else 'VARIÁVEL'}")
    (ok if v["codec_name"] == "h264" else aviso)(f"Vídeo {v['codec_name']} {v.get('pix_fmt', '')}")
    if not au:
        falha("Sem trilha de áudio")
    else:
        (ok if au["codec_name"] == "aac" and au.get("sample_rate") == "48000" and au.get("channels") == 2 else aviso)(
            f"Áudio {au['codec_name']} {au.get('sample_rate')} Hz, {au.get('channels')} canais")
        dv, da = float(v.get("duration", dur)), float(au.get("duration", dur))
        (ok if abs(dv - da) < 0.1 else falha)(f"Duração vídeo {dv:.2f} s × áudio {da:.2f} s")

    W_ = ler_words(film) if film else None
    FR = frases(W_["WORDS"], W_["DUR"]) if W_ and W_.get("WORDS") else []
    if film and not W_:
        aviso("words.js não encontrado: pulei as checagens por frase")

    # ---------- 2. áudio ----------
    if au:
        e = ff(["-v", "verbose", "-i", video, "-map", "0:a:0", "-af", "ebur128=peak=true:framelog=verbose", "-f", "null", "-"])
        I = float(re.findall(r"I:\s+(-?[\d.]+) LUFS", e)[-1])
        tp = re.findall(r"Peak:\s+(-?[\d.inf]+) dBFS", e)
        tp = float(tp[-1]) if tp and tp[-1] != "-inf" else -99
        lra = float(re.findall(r"LRA:\s+(-?[\d.]+) LU", e)[-1])
        (ok if abs(I - a.alvo) <= 1 else falha)(f"Loudness {I:.1f} LUFS (meta {a.alvo:.0f} ±1)")
        (ok if tp <= -1.0 else falha)(f"True peak {tp:.1f} dBTP (meta ≤ −1)")
        ok(f"LRA {lra:.1f} LU")
        # volume de cada frase (M = 400 ms), em energia
        Ms = [(float(t), float(m)) for t, m in re.findall(r"t:\s*([\d.]+)\s+TARGET:.*?M:\s*(-?[\d.]+)", e)]
        if FR and Ms:
            ts = np.array([t for t, _ in Ms]); ms = np.array([m for _, m in Ms])
            nivel = []
            for f_ in FR:
                sel = ms[(ts >= f_["ini"] + 0.2) & (ts <= f_["fim"] + 0.2)]
                sel = sel[sel > -70]
                nivel.append(10 * np.log10(np.mean(10 ** (sel / 10))) if len(sel) else None)
            vals = [x for x in nivel if x is not None]
            if vals:
                med = float(np.median(vals)); fora = []
                for f_, x in zip(FR, nivel):
                    f_["lufs"] = x
                    if x is not None and abs(x - med) > 2.5:
                        fora.append(f"{tc(f_['ini'])} \"{f_['txt'][:40]}\" {x - med:+.1f} LU")
                (aviso if fora else ok)("Volume das frases " + ("fora da média (±2,5 LU): " + "; ".join(fora) if fora else "estável (±2,5 LU)"))
        st = ff(["-i", video, "-map", "0:a:0", "-af", "astats=measure_overall=Peak_level:measure_perchannel=Peak_level", "-f", "null", "-"])
        pk = [float(x) for x in re.findall(r"Peak level dB:\s*(-?[\d.]+)", st)]
        if pk:
            (falha if max(pk) >= -0.1 else ok)(f"Pico de amostra {max(pk):.1f} dBFS" + (" (CLIPANDO)" if max(pk) >= -0.1 else ""))
        mono = ff(["-i", video, "-map", "0:a:0", "-af", "pan=mono|c0=0.5*c0+0.5*c1,ebur128", "-f", "null", "-"])
        mI = re.findall(r"I:\s+(-?[\d.]+) LUFS", mono)
        if mI:
            dm = float(mI[-1]) - I
            # voz no centro já cai 3 LU na soma mono; mais que 6 indica fase invertida
            (ok if dm > -6 else aviso)(f"Soma mono (alto-falante do celular) {dm:+.1f} LU (normal ≈ −3)" + ("" if dm > -6 else ": fase invertida ou estéreo largo demais"))
        sd = ff(["-i", video, "-map", "0:a:0", "-af", "silencedetect=n=-60dB:d=0.25", "-f", "null", "-"])
        ini = [float(x) for x in re.findall(r"silence_start:\s*(-?[\d.]+)", sd)]
        fim = [float(x) for x in re.findall(r"silence_end:\s*([\d.]+)", sd)]
        buracos = [(s, e_) for s, e_ in zip(ini, fim + [dur]) if any(f_["ini"] < e_ and s < f_["fim"] - 0.1 for f_ in FR)] if FR else []
        (falha if buracos else ok)("Silêncio digital no meio da fala: " + (", ".join(tc(s) for s, _ in buracos) if buracos else "nenhum"))
    if W_ and W_.get("WORDS"):
        p0, ul = W_["WORDS"][0][1], W_["WORDS"][-1][1]
        (aviso if p0 < 0.05 else ok)(f"Primeira palavra em {p0:.2f} s" + (": pode estar cortando o começo" if p0 < 0.05 else ""))
        (aviso if dur - ul < 0.45 else ok)(f"Última palavra começa {dur - ul:.2f} s antes do fim" + (": pode estar cortando a palavra" if dur - ul < 0.45 else ""))

    # ---------- 3. imagem ----------
    bd = ff(["-i", video, "-vf", "blackdetect=d=0.03:pix_th=0.035:pic_th=0.98", "-an", "-f", "null", "-"])
    pretos = re.findall(r"black_start:([\d.]+) black_end:([\d.]+)", bd)
    pretos = [(float(s), float(e_)) for s, e_ in pretos if float(s) < dur - 1.5]  # fade final é intencional
    # preto curto (até 0,3 s) é quadro perdido; preto longo costuma ser vinheta ou fundo do logo
    curtos = [(s, e_) for s, e_ in pretos if e_ - s <= 0.3]
    longos = [(s, e_) for s, e_ in pretos if e_ - s > 0.3]
    (falha if curtos else ok)("Quadro preto solto: " + (", ".join(f"{tc(s)}–{tc(e_)}" for s, e_ in curtos) if curtos else "nenhum (fora do fim)"))
    if longos:
        aviso("Tela quase preta: " + ", ".join(f"{tc(s)}–{tc(e_)}" for s, e_ in longos) + " (vinheta ou fundo do logo? conferir)")
    fz = ff(["-i", video, "-vf", "freezedetect=n=0.0008:d=0.8", "-an", "-f", "null", "-"])
    cong = [float(x) for x in re.findall(r"freeze_start:\s*([\d.]+)", fz)]
    (aviso if cong else ok)("Imagem parada ≥ 0,8 s: " + (", ".join(tc(x) for x in cong) + " (ver se era de propósito)" if cong else "nenhuma"))
    sc = ff(["-i", video, "-vf", "scdet=threshold=12", "-an", "-f", "null", "-"])
    cortes = sorted(set(round(float(x), 3) for x in re.findall(r"lavfi\.scd\.time:\s*([\d.]+)", sc)))
    frag = [(x, y) for x, y in zip(cortes, cortes[1:]) if (y - x) * fps <= 2.5]
    # o flash branco que pomos em cima do corte aparece como 2 cortes seguidos: não é sobra
    shots = [s[1] for s in W_["SHOTS"][1:]] if W_ and W_.get("SHOTS") else []
    flash = [(x, y) for x, y in frag if any(abs(x - s) * fps <= 2 for s in shots)]
    frag = [p for p in frag if p not in flash]
    if flash:
        ok("Flash no corte (de propósito): " + ", ".join(tc(x) for x, _ in flash))
    (falha if frag else ok)("Sobra de 1–2 quadros entre cortes: " + (", ".join(f"{tc(x)} ({round((y - x) * fps)} q)" for x, y in frag) if frag else "nenhuma"))

    # ---------- 4. folhas ----------
    w = 240 if H > W else 320
    n0 = int(round(fps * 0.5))
    folha(grab(video, 0, n0, w, W, H, fps), [f"q{i}" for i in range(n0)], 8, os.path.join(out, "inicio.jpg"), "Começo, quadro a quadro (0,5 s)")
    fimq = grab(video, dur - 0.5, n0 + 2, w, W, H, fps)
    folha(fimq, [f"-{len(fimq) - i}" for i in range(len(fimq))], 8, os.path.join(out, "final.jpg"), "Fim, quadro a quadro (0,5 s)")
    pontos = [s[1] for s in W_["SHOTS"][1:]] if W_ and W_.get("SHOTS") else cortes
    pontos = sorted(set([round(p, 3) for p in pontos] + [x for x, _ in frag]))
    for i, p in enumerate(pontos[:40]):
        ims = grab(video, p - 5 / fps, 10, w, W, H, fps)
        folha(ims, [f"{k - 5:+d}" for k in range(len(ims))], 10, os.path.join(out, f"corte_{i + 1:02d}.jpg"), f"Corte {i + 1} em {tc(p)}: 5 quadros antes e 5 depois")
    passo = max(1.0, dur / 32)
    ts = list(np.arange(0.5, dur - 0.2, passo))
    ims = [grab(video, t, 1, 200 if H > W else 280, W, H, fps)[0] for t in ts]
    folha(ims, [tc(t) for t in ts], 8, os.path.join(out, "geral.jpg"), f"Vídeo inteiro a cada {passo:.1f} s")
    if H > W:  # zona da interface do Instagram/TikTok (em 1080x1920: 220 px em cima, 480 embaixo, 120 à direita)
        zs = []
        for t in [dur * 0.15, dur * 0.4, dur * 0.65, dur * 0.9]:
            im = grab(video, t, 1, 360, W, H, fps)[0].convert("RGBA")
            ov = Image.new("RGBA", im.size, (0, 0, 0, 0)); d = ImageDraw.Draw(ov); iw, ih = im.size
            for box in [(0, 0, iw, ih * 220 / 1920), (0, ih * (1 - 480 / 1920), iw, ih), (iw * (1 - 120 / 1080), 0, iw, ih)]:
                d.rectangle(box, fill=(255, 0, 0, 70))
            zs.append(Image.alpha_composite(im, ov).convert("RGB"))
        folha(zs, [tc(t) for t in [dur * 0.15, dur * 0.4, dur * 0.65, dur * 0.9]], 4, os.path.join(out, "zona_segura.jpg"),
              "Vermelho = onde o app põe nome, legenda e botões")
    if FR:
        with open(os.path.join(out, "falas.txt"), "w", encoding="utf-8") as f:
            for f_ in FR:
                lv = f"{f_['lufs']:.1f}" if f_.get("lufs") is not None else "  -  "
                f.write(f"{tc(f_['ini'])}–{tc(f_['fim'])}  {lv} LUFS  {f_['txt']}\n")

    # ---------- relatório ----------
    linhas = [f"# Inspeção · {os.path.basename(video)}", "", f"{W}x{H} · {fps:.2f} fps · {dur:.2f} s", ""]
    for k, ic in (("falha", "❌ FALHA"), ("aviso", "⚠️ AVISO"), ("ok", "✅ OK")):
        linhas += [f"- {ic}: {m}" for m in R[k]]
    linhas += ["", "## Ainda olhar à mão (o script não mede)",
               "- Folhas `corte_NN.jpg`: salto, piscada ou texto sumindo um quadro antes do corte.",
               "- `inicio.jpg` e `final.jpg`: começa e termina limpo.",
               "- `zona_segura.jpg`: nada importante embaixo do vermelho (o botão do WhatsApp pode ficar acima dele).",
               "- `geral.jpg`: rosto livre, nada encostando na borda, cada bloco fica tempo para ler (≥ 0,5 s).",
               "- `falas.txt`: conferir grafia de todos os textos da tela com a fala (nomes, valores, endereço)."]
    open(os.path.join(out, "relatorio.md"), "w", encoding="utf-8").write("\n".join(linhas) + "\n")
    print("\n".join(linhas)); print(f"\nPasta: {out}")
    sys.exit(2 if R["falha"] else 0)


if __name__ == "__main__":
    main()
