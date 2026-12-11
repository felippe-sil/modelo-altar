"""Rastreio do rosto quadro a quadro com o YuNet (OpenCV, grátis e local) nos planos de um film/ -> film/rosto.js.
Serve para a câmera seguir o rosto (trava no rosto, camera.js) e para saber a altura do queixo em cada take.
  uv run --project /d/CLAUDE/video-use --with opencv-python-headless --with numpy python -I rosto_yunet.py "<pasta>/edit/film"
Lê os planos de media/<id>.mp4 (720p) listados em words.js; tempos e coordenadas saem no quadro de 1080x1920.
Pega o maior rosto de cada quadro, preenche os buracos (rosto virado, mão na frente) e suaviza (média móvel de 9 quadros),
para a câmera não tremer junto com o detector. Modelo: modelos-ia/face_detection_yunet_2023mar.onnx (opencv_zoo)."""
import json, re, sys
from pathlib import Path
import cv2, numpy as np

sys.stdout.reconfigure(encoding="utf-8")
MODEL = Path(__file__).resolve().parent.parent / "modelos-ia" / "face_detection_yunet_2023mar.onnx"
film = Path(sys.argv[1])
shots = json.loads(re.search(r"window.SHOTS = (.*?);\n", (film / "words.js").read_text(encoding="utf-8")).group(1))
det = None
out = {}
for sid, a, b, *_ in shots:
    cap = cv2.VideoCapture(str(film / "media" / f"{sid}.mp4"))
    W, H = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH)), int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    if det is None or det.getInputSize() != (W, H):
        det = cv2.FaceDetectorYN.create(str(MODEL), "", (W, H), 0.7, 0.3, 50)
    k = 1080 / W; rows = []
    while True:
        ok, fr = cap.read()
        if not ok: break
        _, faces = det.detect(fr)
        if faces is None or not len(faces): rows.append(None); continue
        x, y, w, h = max(faces, key=lambda f: f[2] * f[3])[:4]
        rows.append([(x + w / 2) * k, (y + h / 2) * k, w * k, h * k])
    cap.release()
    got = [i for i, r in enumerate(rows) if r]
    if not got: print(f"{sid}: sem rosto"); continue
    arr = np.array([rows[i] if rows[i] else [np.nan] * 4 for i in range(len(rows))], float)
    for c in range(4):   # buracos: interpola entre os vizinhos; nas pontas, repete o mais próximo
        col = arr[:, c]; idx = np.arange(len(col)); m = ~np.isnan(col)
        arr[:, c] = np.interp(idx, idx[m], col[m])
    ker = np.ones(9) / 9
    sm = np.stack([np.convolve(np.pad(arr[:, c], 4, mode="edge"), ker, mode="valid") for c in range(4)], 1)
    out[sid] = [[round(v, 1) for v in r] for r in sm]
    cx, cy, fw, fh = sm.mean(0)
    print(f"{sid}: {len(got)}/{len(rows)} quadros com rosto · centro médio ({cx:.0f}, {cy:.0f}) · rosto {fw:.0f}x{fh:.0f} · queixo ~{cy + fh / 2:.0f} px")
(film / "rosto.js").write_text("window.ROSTO = " + json.dumps(out) + ";\n", encoding="utf-8")
print("ok ->", film / "rosto.js")
