"""Som pelos eventos do vídeo (fluxo-de-edicao do Lucas Leite, adaptado, 2026-11-04).
O render já grava o que acontece na tela (<saída>.events.json, ou st/events.json no modo --still). Este script lê esses eventos,
escolhe um som da biblioteca para cada um e grava <film>/sfx.json, que o mix.py toca. Cada som ganha um código (sfx01...).

  indexar a biblioteca (uma vez, ou quando entrar som novo):
    uv run --project /d/CLAUDE/video-use --with numpy --with soundfile python -I sfx_auto.py --indexar
  posicionar os sons de um vídeo:
    uv run --project /d/CLAUDE/video-use --with numpy --with soundfile python -I sfx_auto.py "<film>" [events.json]
  ajustes do Alemão por número em <film>/sfx_ajustes.json:
    {"sfx05": "tira", "sfx12": {"db": -3}, "sfx03": {"desloc": -0.033}, "sfx07": "troca"}

Eventos que viram som (o comp.js, o blocos-l8.js e o camera.js marcam com M.mark(quadro, 'sfx', '<categoria>')):
  cut (todo corte, menos o primeiro quadro) -> whoosh com o PICO no corte
  sfx:clique (caixa, barra, palavra em caixa, botão) -> clique começando no evento
  sfx:moeda (preço, "no boleto", contagem) -> moeda começando no evento
  sfx:riser (reveal da marca) -> riser TERMINANDO no evento, e nada nos 0,5 s antes dele
  sfx:whoosh_rapido (punch forte, trava no rosto, palavra chegando de lado) -> whoosh rápido com o pico no evento
  sfx:clique_leg (legenda Editorial: cada legenda corrida e cada palavra forte entrando) -> clique leve, no máx. 1 a cada 0,28 s
  sfx:flow (legenda Editorial: entrada de uma colagem) -> swish curto e suave começando no evento
  sfx:impacto (frase sozinha na tela: cartela de cor) -> pancada com o PICO no evento
  sfx:batida (entrada do cartão verde do Campaign Editorial) -> batida seca curta no evento
  sfx:boom (grave curto: chicote, virada, palavra-tese) -> pico no evento; soma com o que estiver junto
  sfx:shimmer (vazamento de luz, flash) -> brilho agudo começando no evento
  sfx:tick (palavra entrando no estilo 07) -> tick seco, no máx. 1 a cada 0,28 s
  sfx:mouse (clique de mouse: palavra gigante/da grade no estilo 07) -> no máx. 1 a cada 0,28 s
  sfx:backspace (legenda que pisca/apaga) -> tecla de backspace no evento
  sfx:filmburn (vazamento de luz, transição de luz) -> film burn começando no evento
  sfx:glitch (saída em glitch de 4 quadros, Kinetic KT4) -> glitch swoosh começando no evento
Regras: um som principal por momento (dois eventos a menos de 0,12 s: fica o mais forte), o mesmo arquivo não se repete em 20 s
(gira entre as variações), nível por categoria bem abaixo da voz."""
import json, sys, subprocess
from pathlib import Path
import numpy as np, soundfile as sf

sys.stdout.reconfigure(encoding="utf-8")
SK = Path(__file__).resolve().parent.parent
INDICE = SK / "catalogo" / "sfx_indice.json"
CC = str(Path.home() / "AppData/Local/CapCut/User Data/Cache/music") + "/"
AL = "D:/PREDEFINIÇÕES PREMIER/Sound effects/"
SKS = (Path.home() / ".claude/skills").as_posix() + "/"
VZK = "D:/CLAUDE/SFX_PACK_VZK_02/_skill/"   # pack do cliente (19/11), cópias cortadas   # edvid e media-use (Pixabay, uso comercial livre)
BIBLIO = {   # categoria -> arquivos (CapCut: catalogo/musica.md; Alemão: a pasta dele)
    "whoosh": [CC + "b1a4a2a65f2e152a864be94637be9e83.mp3", CC + "bfe7fc99772b8591bd95ef68634f0374.mp3", CC + "5a351b5854d897104bb55b821d554dc5.mp3"],
    "whoosh_rapido": [CC + "1632d5c1cce4ea15a6431701d3bfd22f.mp3"],
    "clique": [AL + "CLICK/CLICK 02.mp3", AL + "CLICK/CLICK 04.mp3", AL + "CLICK/CLICK 03.mp3", AL + "CLICK/CLICK 01.mp3",
               CC + "be6c4c38ed8583236cc85356fbdc858b.mp3", CC + "d40703fd928560e65d66b5a414fef763.mp3"],
    "moeda": [CC + "e7571716ebc0769badbc9c04c7a6ae00.mp3"],
    "clique_leg": [AL + "CLICK/CLICK 02.mp3", AL + "CLICK/CLICK 04.mp3", SKS + "edvid/assets/shortform/public/sfx/caption-click.mp3", SKS + "media-use/audio/assets/sfx/click-soft.mp3"],
    "flow": [AL + "SWISH/Swish Short Whoosh.wav", AL + "SWISH/Swish whip03.mp3", AL + "SWISH/Swish swipe.mp3", SKS + "media-use/audio/assets/sfx/whoosh-short.mp3", CC + "1632d5c1cce4ea15a6431701d3bfd22f.mp3"],   # whoosh.mp3 do edvid: o Alemão vetou (06/11), não usar
    "impacto": [SK.as_posix() + "/sfx/impacto-golpe-mixkit2908.wav"],
    "batida": [SK.as_posix() + "/sfx/impacto-curto-mixkit2920.wav"],   # batida seca curta (cartão verde do Campaign Editorial, medido na ref. DYDU7g1g39a)   # o golpe com subida antes (aprovado pelo Alemão no "isso vai trazer resultado?", 06/11); o curto 2920 fica na pasta sfx/ de reserva   # Mixkit (livre); os impact-bass do media-use são grave contínuo, não servem
    # estilo 07 (Red Neon Sermon, 08/11): escolhidos comparando o espectro com o som da referência DYH9-uTyH4W (voz separada).
    # Fontes e licenças: D:/PREDEFINIÇÕES PREMIER/Sound effects/fontes-efeitos-estilo07.txt (CC0 e o pacote "Sound Effects mini" do Alemão)
    "boom": [AL + "BOOM/Boom Drop Down.mp3", AL + "BOOM/Boom Deep Thud.wav", AL + "BOOM/Boom impact (3s).wav", AL + "BOOM/Boom grave (impact-bass-1).mp3"],   # grave curto (sub boom) no chicote / virada
    "shimmer": [AL + "SHIMMER/Film Burn 2.mp3"],   # brilho no vazamento de luz e no PIXEL resolvendo. 17/11: Flash.mp3 (-41 dB, 16 dB mais baixo) e Shimmer gleam glow.wav (MUDO, -90 dB) saíram: o "genéricos" ficou sem som (Alemão). Repetir o Film Burn é melhor que som que não se ouve
    "tick": [AL + "TICK/Tick seco (soft ui button click).mp3", AL + "TICK/Tick scroll.mp3", AL + "CLICK/CLICK 01.mp3"],   # tick seco por palavra (mais seco que o clique_leg)
    # estilo 07, decisão do Alemão (08/11): "mais de clique mesmo" -> clique de mouse, riser, backspace e film burn na luz. Boom/tick/swish ficaram poluídos.
    "mouse": [AL + "MOUSE/Mouse click 1.wav", AL + "MOUSE/Mouse click 2.wav", AL + "CLICK/CLICK 02.mp3", AL + "CLICK/CLICK 04.mp3"],
    "backspace": [AL + "BACKSPACE/Backspace laptop.wav", AL + "BACKSPACE/Enter e Back.wav"],
    "filmburn": [AL + "FILM BURN/Film Burn 2.mp3", AL + "FILM BURN/Film Burn 3.mp3", AL + "FILM BURN/Film Burn 1.mp3"],
    "riser": [AL + "RISE/Riser Layered.wav", AL + "RISE/Cinematic Riser.wav", AL + "RISE/Suction Riser.wav", AL + "RISE/Riser Sci-fi.wav", AL + "RISE/Metallic Riser.wav"],
    # estilo 07, Alemão 11/11 (pregação da cliente): "use mais esses efeitos de click quando por uma legenda subindo ou descendo" -> o sermon.js marca clique_sub
    # estilo 07, Alemão 11/11: numa frase, o MESMO som em todas as partes ("Deus quer / que você / ENFRENTE" tocaram 3 sons diferentes e ficou poluído).
    # clique_um = um arquivo só (o CLICK 02, o do "vencer"), para todo texto do vídeo no modo uniforme do sermon.js
    "clique_um": [AL + "PACOTE Sound Effects mini/CLICKS/CLICK 02.mp3"],
    # Kinetic de imobiliária (KT4, 03/12): a saída em glitch de 4 quadros do tutorial ("glitch 14") -> sfx:glitch
    "glitch": [AL + "PACOTE Sound Effects mini/glitch swoosh @adobebasics.wav"],
    # --- PACK VZK 02 (cliente, Alemão 19/11; referencias/sfx-vzk-victorzk/README.md): pop = elemento/palavra aparecendo; brilho (chime) = texto
    #     que acende/brilha; digitar = texto se escrevendo; vzk_whoosh = transição e movimento rápido; vzk_riser = antecede o destaque e corta no
    #     evento; vzk_impacto = momento de impacto. Usar num vídeo: sfx_perfil.json {"troca": {"whoosh": "vzk_whoosh", ...}, "so": [...]}
    "pop": sorted(str(x).replace("\\", "/") for x in Path(VZK + "pop").glob("*.wav")),
    "brilho": sorted(str(x).replace("\\", "/") for x in Path(VZK + "brilho").glob("*.wav")),
    "digitar": sorted(str(x).replace("\\", "/") for x in Path(VZK + "digitar").glob("*.wav")),
    "vzk_whoosh": sorted(str(x).replace("\\", "/") for x in Path(VZK + "whoosh").glob("*.wav")),
    "vzk_riser": sorted(str(x).replace("\\", "/") for x in Path(VZK + "riser").glob("*.wav")),
    "vzk_impacto": sorted(str(x).replace("\\", "/") for x in Path(VZK + "impacto").glob("*.wav")),
    "clique_sub": [AL + "PACOTE Sound Effects mini/CLICKS/CLICK 02.mp3", AL + "PACOTE Sound Effects mini/CLICKS/CLICK 04.mp3", AL + "PACOTE Sound Effects mini/CLICKS/CLICK 01.mp3", AL + "PACOTE Sound Effects mini/CLICKS/CLICK 03.mp3"],
}
# --- BIBLIOTECA EM CAMADAS (18/11/2026): 1) os arquivos acima que EXISTEM neste PC (pasta de sons e cache do CapCut do Alemão);
#     2) se a categoria ficar vazia (PC de outra pessoa, versão compartilhada), o KIT da skill: sfx/<categoria>/*.wav (gerado por
#     scripts/gerar_kit_sfx.py, sons 100% da skill); 3) se ainda faltar, a categoria mais parecida (PROXIMO), com aviso. Nunca quebra.
#     Forçar só o kit (para testar como fica no PC de um amigo): sons.json na raiz da skill {"biblioteca": "skill"} ou SFX_BIBLIOTECA=skill.
import os as _os
PROXIMO = {"glitch": ["whoosh_rapido", "clique"], "clique_um": ["clique_sub", "clique"], "clique_sub": ["clique", "clique_leg"], "clique_leg": ["clique", "clique_sub"], "mouse": ["clique", "clique_sub"],
           "tick": ["clique_leg", "clique"], "backspace": ["clique", "tick"], "whoosh_rapido": ["whoosh", "flow"], "flow": ["whoosh", "whoosh_rapido"],
           "whoosh": ["flow", "whoosh_rapido"], "shimmer": ["filmburn", "flow"], "filmburn": ["shimmer", "whoosh"], "boom": ["impacto", "batida"],
           "batida": ["impacto", "boom"], "impacto": ["boom", "batida"], "riser": ["whoosh", "flow"], "pop": ["clique_sub", "clique"], "brilho": ["shimmer", "pop"], "digitar": ["tick", "clique_leg"], "vzk_whoosh": ["whoosh", "flow"], "vzk_riser": ["riser", "whoosh"], "vzk_impacto": ["impacto", "boom"], "moeda": ["clique", "shimmer"], "clique": ["clique_sub", "clique_leg"]}
_cfg = SK / "sons.json"
SO_SKILL = (_os.environ.get("SFX_BIBLIOTECA") == "skill") or (_cfg.exists() and json.loads(_cfg.read_text(encoding="utf-8")).get("biblioteca") == "skill")
def _kit(cat): return sorted(p.as_posix() for p in (SK / "sfx" / cat).glob("*.wav")) if (SK / "sfx" / cat).is_dir() else []
_cats = set(BIBLIO) | {p.name for p in (SK / "sfx").iterdir() if p.is_dir()} if (SK / "sfx").is_dir() else set(BIBLIO)
BIBLIO = {c: ([] if SO_SKILL else [f for f in BIBLIO.get(c, []) if Path(f).exists()]) or _kit(c) for c in _cats}
for _c in list(BIBLIO):
    if not BIBLIO[_c]:
        _alt = next((a for a in PROXIMO.get(_c, []) if BIBLIO.get(a)), None)
        if _alt: BIBLIO[_c] = BIBLIO[_alt]; print(f"aviso: sem som de '{_c}' aqui; usando '{_alt}'")
VOL = {"glitch": .26, "clique_um": .28, "clique_sub": .28, "mouse": .3, "backspace": .3, "filmburn": .3, "boom": .34, "shimmer": .22, "tick": .26, "batida": .38, "clique_leg": .26, "flow": .2, "impacto": .42, "whoosh": .28, "whoosh_rapido": .22, "clique": .45, "moeda": .35, "riser": .2, "pop": .34, "brilho": .055, "digitar": .22, "vzk_whoosh": .3, "vzk_riser": .24, "vzk_impacto": .4, "grade_clique": .3, "flash_carga": .24, "obturador": .36}   # sobre a voz já nivelada; ajustar pelo feedback · brilho (sinos VZK) .26 -> .055 (Alemão 04/12, cliente 0412: "muito, muito, muito alto")
FORCA = {"glitch": 2, "clique_um": 1.6, "clique_sub": 1.5, "mouse": 1.6, "backspace": 2, "filmburn": 3, "boom": 5.8, "shimmer": 2.5, "tick": 1.5, "batida": 5.5, "impacto": 6, "flow": .8, "clique_leg": 1.5, "riser": 5, "moeda": 4, "clique": 3, "whoosh_rapido": 2, "whoosh": 1, "pop": 2.2, "brilho": 2.4, "digitar": 1.4, "vzk_whoosh": 1.2, "vzk_riser": 5, "vzk_impacto": 6, "grade_clique": 1.4, "flash_carga": 3, "obturador": 2.5}
ALINHA = {"glitch": "inicio", "clique_um": "inicio", "clique_sub": "inicio", "mouse": "inicio", "backspace": "inicio", "filmburn": "inicio", "boom": "pico", "shimmer": "inicio", "tick": "inicio", "batida": "pico", "clique_leg": "inicio", "flow": "inicio", "impacto": "pico", "whoosh": "pico", "whoosh_rapido": "pico", "clique": "inicio", "moeda": "inicio", "riser": "pico", "pop": "inicio", "brilho": "inicio", "digitar": "inicio", "vzk_whoosh": "pico", "vzk_riser": "pico", "vzk_impacto": "pico", "grade_clique": "inicio", "flash_carga": "inicio", "obturador": "inicio"}   # grade (27/11): cliques em rajada, flash carregando, obturador · riser: o pico cai no reveal e o som corta seco ali


def ler(f):
    if f.lower().endswith(".wav"):
        y, sr = sf.read(f, always_2d=True)
    else:
        raw = subprocess.run(["ffmpeg", "-v", "error", "-i", f, "-f", "f32le", "-ac", "2", "-ar", "48000", "-"], capture_output=True).stdout
        y, sr = np.frombuffer(raw, np.float32).reshape(-1, 2), 48000
    return np.abs(y).max(1), sr


def medir(f, cat):
    env, sr = ler(f); thr = env.max() * .05
    ini = int(np.argmax(env > thr)); win = max(1, sr // 100)
    sm = np.convolve(env, np.ones(win) / win, mode="same"); pico = int(np.argmax(sm))
    fimu = len(env) - int(np.argmax(env[::-1] > thr))
    return {"cat": cat, "ini": round(ini / sr, 3), "pico": round((pico - ini) / sr, 3), "dur": round((fimu - ini) / sr, 3)}


def indexar():
    out = {}
    for cat, fs in BIBLIO.items():
        for f in fs:
            if not Path(f).exists(): print("falta", f); continue
            env, sr = ler(f); thr = env.max() * .05
            ini = int(np.argmax(env > thr)); win = max(1, sr // 100)
            sm = np.convolve(env, np.ones(win) / win, mode="same"); pico = int(np.argmax(sm))
            fimu = len(env) - int(np.argmax(env[::-1] > thr))
            out[f] = {"cat": cat, "ini": round(ini / sr, 3), "pico": round((pico - ini) / sr, 3), "dur": round((fimu - ini) / sr, 3)}
            print(f"{cat:14s} pico {out[f]['pico']:5.2f}s  dur {out[f]['dur']:5.2f}s  {Path(f).name}")
    INDICE.write_text(json.dumps(out, indent=1, ensure_ascii=False), encoding="utf-8"); print("->", INDICE)


def posicionar(film: Path, evf: Path):
    idx = json.loads(INDICE.read_text(encoding="utf-8")) if INDICE.exists() else {}
    for _c, _fs in BIBLIO.items():   # som que não está no índice (kit da skill, PC novo): mede na hora
        for _f in _fs:
            if _f not in idx and Path(_f).exists(): idx[_f] = medir(_f, _c)
    ev = json.loads(evf.read_text(encoding="utf-8"))
    evs = [(e["t"], "whoosh", "corte " + e["label"]) for e in ev if e["type"] == "cut" and e["t"] > .1]
    evs += [(e["t"], e["label"].split(":")[0], e["label"]) for e in ev if e["type"] == "sfx"]
    evs.sort()
    # perfil "troca" (19/11, pack VZK): {"troca": {"whoosh": "vzk_whoosh", "clique_leg": "pop"}} troca a categoria dos eventos deste vídeo
    _pf0 = film / "sfx_perfil.json"; _tr = (json.loads(_pf0.read_text(encoding="utf-8")) if _pf0.exists() else {}).get("troca", {})
    if _tr: evs = [(t, _tr.get(c, c), l) for t, c, l in evs]
    # perfil "so" ANTES da disputa: senão um som fora do perfil (ex. whoosh_rapido do punch) vence o clique e depois some, e a palavra fica muda (JS 01, 09/11: 18X e HOJE)
    _pf = film / "sfx_perfil.json"; _so = (json.loads(_pf.read_text(encoding="utf-8")) if _pf.exists() else {}).get("so")
    if _so: evs = [x for x in evs if x[1] in _so]
    # um principal por momento: eventos colados (< 0,12 s) ficam só com o mais forte
    lim = []
    for t, cat, lab in evs:
        if lim and t - lim[-1][0] < .12 and {cat, lim[-1][1]} != {"whoosh", "clique_leg"} and "boom" not in (cat, lim[-1][1]):   # corte + clique tocam juntos; o grave (boom) é camada de baixo e soma com qualquer um
            if FORCA.get(cat, 0) > FORCA.get(lim[-1][1], 0): lim[-1] = (t, cat, lab)
            continue
        if cat in ("clique_leg", "tick", "mouse", "clique_sub") and any(c == cat and t - x < .28 for x, c, _ in lim[-3:]): continue   # sem metralhadora de clique
        if cat == "clique_um" and any(c == cat and t - x < .15 for x, c, _ in lim[-2:]): continue   # mesma palavra/frase: só evita clique dobrado (o "os níveis" fica com os dois)
        lim.append((t, cat, lab))
    # densidade pelo perfil do nicho (catalogo/nichos.md): film/sfx_perfil.json {"densidade": "baixa"|"media"|"alta", "vol": 1.0, "so": [categorias]}
    pf = film / "sfx_perfil.json"; perfil = json.loads(pf.read_text(encoding="utf-8")) if pf.exists() else {}
    dens = perfil.get("densidade", "alta"); vmul = perfil.get("vol", 1.0)
    if perfil.get("so"):   # só estas categorias (ex.: legenda Editorial = {"so": ["clique_leg"]}: sem whoosh de corte, flow nem impacto)
        lim = [x for x in lim if x[1] in perfil["so"]]
    if dens == "baixa":   # premium: só whoosh suave nos cortes e o clique do botão
        lim = [x for x in lim if x[1] == "whoosh" or "botao" in x[2] or "produto" in x[2]]   # produto entrando (b-roll animado) ganha um clique leve
    elif dens == "media":
        lim = [x for x in lim if x[1] in ("whoosh", "moeda") or "botao" in x[2] or "caixa" in x[2]]
    # respiro antes do riser: nada nos 0,5 s antes do reveal (fora o próprio riser)
    risers = [t for t, c, _ in lim if c in ("riser", "vzk_riser")]
    lim = [x for x in lim if x[1] in ("riser", "vzk_riser") or not any(0 < r - x[0] < .5 for r in risers)]
    usado, sons = {}, []
    for t, cat, lab in lim:
        fs = [f for f in BIBLIO.get(cat, []) if f in idx]
        if not fs: print(f"⚠️ sem som para {cat} ({lab})"); continue
        f = min(fs, key=lambda f: (usado.get(f, -99) > t - 20, usado.get(f, -99)))   # o que não tocou nos últimos 20 s, e o mais antigo
        if usado.get(f, -99) > t - 20:   # 09/12 (demo Kinetic Sticker: o mesmo whoosh 7 vezes em 18 s): acabou a variedade -> categoria vizinha (PROXIMO) dentro do perfil
            for alt in PROXIMO.get(cat, []):
                if perfil.get("so") and alt not in perfil["so"]: continue
                fa = [g for g in BIBLIO.get(alt, []) if g in idx and usado.get(g, -99) <= t - 20]
                if fa: cat, f = alt, fa[0]; break
        usado[f] = t; m = idx[f]
        st = t - m["pico"] if ALINHA[cat] == "pico" else (t - m["dur"] if ALINHA[cat] == "fim" else t)
        sons.append({"id": f"sfx{len(sons) + 1:02d}", "arquivo": f, "ini_arquivo": m["ini"], "dur": m["dur"], "t": round(max(0, st), 3), "fim_arquivo": round(m["ini"] + m["pico"] + .03, 3) if cat in ("riser", "vzk_riser") else None, "vol": round(VOL[cat] * vmul * (.6 if dens == "baixa" and cat == "whoosh" else 1), 3), "cat": cat, "evento": round(t, 3), "o_que": lab})
    aj = film / "sfx_ajustes.json"
    if aj.exists():
        A = json.loads(aj.read_text(encoding="utf-8"))
        for s in sons:
            a = A.get(s["id"])
            if a == "tira": s["vol"] = 0
            elif a == "troca":
                alt = [f for f in BIBLIO[s["cat"]] if f in idx and f != s["arquivo"]]
                if alt: s["arquivo"] = alt[0]; s["ini_arquivo"] = idx[alt[0]]["ini"]
            elif isinstance(a, dict):
                s["vol"] = round(s["vol"] * 10 ** (a.get("db", 0) / 20), 3); s["t"] = round(s["t"] + a.get("desloc", 0), 3)
    sons = [s for s in sons if s["vol"] > 0]
    (film / "sfx.json").write_text(json.dumps(sons, indent=1, ensure_ascii=False), encoding="utf-8")
    for s in sons: print(f"{s['id']}  {s['evento']:6.2f}s  {s['cat']:13s} {Path(s['arquivo']).name[:26]:26s}  {s['o_que']}")
    print(f"{len(sons)} sons -> {film / 'sfx.json'}")


if __name__ == "__main__":
    if sys.argv[1] == "--indexar": indexar()
    else:
        film = Path(sys.argv[1]); evf = Path(sys.argv[2]) if len(sys.argv) > 2 else film / "st" / "events.json"
        if len(sys.argv) <= 2:   # eventos frescos: um quadro só já grava a linha do tempo inteira
            import os
            env = dict(os.environ, COMSPEC=r"C:\Windows\System32\cmd.exe", CHROME_PATH="C:/Program Files/Google/Chrome/Application/chrome.exe")
            subprocess.run(["node", str((lambda l: l if l.exists() else Path.home() / ".claude/skills/motionmaxxing/scripts/render.mjs")(Path(__file__).resolve().parent.parent / "motor-render" / "render.mjs")), "index.html", "st", "--still", "0.5"], cwd=film, env=env, capture_output=True)
        posicionar(film, evf)
