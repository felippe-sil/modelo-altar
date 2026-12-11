"""FOLHA DE QUADROS do modelo da legenda tipográfica vermelha (11/12/2026): um quadro por bloco do comp.js, tirado logo depois da
última palavra do bloco (tudo já na tela), com o tempo, o jeito (m) e o texto. Embaixo, os efeitos sonoros do sfx.json.
É a folha que a pessoa aprova ANTES de qualquer vídeo. No pacote público ela substitui o scripts/folha_previa.py (a genérica não
entende estes blocos e saía só com a lista de sons).
  uv run --project <transcricao ou video-use> --with pillow python -I folha_blocos.py "<film>" "<saida.jpg>"
Precisa do Chrome (CHROME_PATH) e do motor de render em <skill>/motor-render (ou ao lado deste arquivo, em ../../motor-render)."""
import json, os, re, subprocess, sys, tempfile
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont

sys.stdout.reconfigure(encoding="utf-8")
film = Path(sys.argv[1]).resolve(); saida = Path(sys.argv[2]).resolve()
aqui = Path(__file__).resolve().parent
RENDER = next(p for p in (aqui.parent / "motor-render" / "render.mjs", aqui.parents[1] / "motor-render" / "render.mjs",
                          aqui.parents[2] / "motor-render" / "render.mjs") if p.exists())
comp = (film / "comp.js").read_text(encoding="utf-8")
DUR = float(re.search(r"window.DUR = ([\d.]+);", (film / "words.js").read_text(encoding="utf-8")).group(1))

# blocos: cada "{ m: '...'" dentro do const BLOCOS = [ ... ];  (comentário // fora)
i = comp.find("const BLOCOS"); corpo = comp[i:comp.find("\n];", i)] if i >= 0 else ""
corpo = re.sub(r"//[^\n]*", "", corpo)
partes = [p for p in re.split(r"(?=\{\s*m:\s*')", corpo) if p.lstrip().startswith("{")]
blocos = []
for p in partes:
    m = re.match(r"\{\s*m:\s*'(\w+)'", p.lstrip()).group(1)
    toks = re.findall(r"'([^']*@[^']*)'", p)
    ts = [float(x) for x in re.findall(r"@(\d+(?:\.\d+)?)", " ".join(toks))]
    if not ts: continue
    txt = " / ".join(re.sub(r"@[\d.]+", "", t).replace("_", " ").strip() for t in toks)
    extra = [k for k in ("faixa", "escada", "lay", "fx") if re.search(rf"\b{k}:", p)]
    blocos.append({"m": m, "a": min(ts), "b": max(ts), "txt": txt, "extra": extra})
blocos.sort(key=lambda x: x["a"])
mc = re.search(r"cortes:\s*\[([^\]]*)\]", comp)
CORTES = [float(x) for x in re.findall(r"[\d.]+", mc.group(1))] if mc else []
for k, bl in enumerate(blocos):
    prox = blocos[k + 1]["a"] if k + 1 < len(blocos) else DUR
    folga = 0.7 if bl["m"] in ("emb", "caixa") or "fx" in bl["extra"] or "escada" in bl["extra"] else 0.4   # embaralhado leva mais tempo para virar letra
    a, b = bl["a"], bl["b"]   # mesma regra do motor (estilo.js): quando o bloco some
    c = next((c for c in CORTES if a + .3 < c < b and b - c <= .5), None)   # palavra dita logo depois do corte entra antes dele
    if c is not None: b, fe = c - .1, c
    else:
        fe = min(prox, b + 1.3)
        cf = next((c for c in sorted(CORTES) if c > b and c - b >= .5), None)   # sai no 1º corte depois da última palavra
        if cf is not None: fe = min(fe, cf)
    bl["t"] = round(max(a + .05, min(b + folga, fe - .07, DUR - .05)), 2)

if not blocos:
    print("folha: comp.js sem blocos ainda (só os planos)")
    ts = [round(x, 2) for x in (DUR * f for f in (.1, .3, .5, .7, .9))]
else:
    ts = [bl["t"] for bl in blocos]
tmp = Path(tempfile.mkdtemp(prefix="folha_"))
env = dict(os.environ); env.setdefault("CHROME_ARGS", "--disable-gpu")
pedido = [0.05] + ts   # o 1º quadro de uma rodada às vezes sai com o vídeo ainda parado: ele é descartado
r = subprocess.run(["node", str(RENDER), "index.html", "--still", ",".join(f"{t:.2f}" for t in pedido), str(tmp)], cwd=film, env=env,
                   capture_output=True, text=True, encoding="utf-8", errors="ignore")
if r.returncode: sys.exit(f"folha: o render das fotos falhou\n{r.stderr[-1500:]}")

def fonte(tam, negrito=True):
    for f in (("C:/Windows/Fonts/arialbd.ttf" if negrito else "C:/Windows/Fonts/arial.ttf"), "/System/Library/Fonts/Helvetica.ttc", "DejaVuSans.ttf"):
        try: return ImageFont.truetype(f, tam)
        except OSError: pass
    return ImageFont.load_default()
F1, F2 = fonte(24), fonte(19, False)
COLS, W = 6, 300; H = W * 16 // 9; ROT = 62
n = len(ts); linhas = (n + COLS - 1) // COLS
sons = json.loads((film / "sfx.json").read_text(encoding="utf-8")) if (film / "sfx.json").exists() else []
alt_sons = 40 + 26 * ((len(sons) + 2) // 3) if sons else 0
img = Image.new("RGB", (COLS * (W + 8) + 8, linhas * (H + ROT + 8) + 8 + alt_sons), "white"); d = ImageDraw.Draw(img)
def corta(s, f, larg):
    while d.textlength(s, font=f) > larg and len(s) > 3: s = s[:-2]
    return s
for k, t in enumerate(ts):
    f = tmp / f"still_{t:.2f}s.png"
    x, y = 8 + (k % COLS) * (W + 8), 8 + (k // COLS) * (H + ROT + 8)
    if f.exists(): img.paste(Image.open(f).convert("RGB").resize((W, H), Image.LANCZOS), (x, y + ROT))
    if blocos:
        bl = blocos[k]
        d.text((x, y), corta(f"{t:.1f} s · {bl['m']}" + (" · " + ", ".join(bl["extra"]) if bl["extra"] else ""), F1, W), fill="black", font=F1)
        d.text((x, y + 30), corta(bl["txt"], F2, W), fill="#444", font=F2)
    else:
        d.text((x, y), f"{t:.1f} s", fill="black", font=F1)
if sons:
    y0 = 8 + linhas * (H + ROT + 8); d.text((8, y0), "efeitos sonoros", fill="black", font=F1)
    for k, s in enumerate(sons):
        d.text((8 + (k % 3) * (img.width // 3), y0 + 32 + (k // 3) * 26), corta(f"{s['t']:.1f} s  {s.get('cat', '')}  {s.get('o_que', '').split(':', 1)[-1]}", F2, img.width // 3 - 12), fill="#333", font=F2)
saida.parent.mkdir(parents=True, exist_ok=True); img.save(saida, quality=88)
print(f"{len(blocos)} blocos · {len(sons)} sons -> {saida}")
