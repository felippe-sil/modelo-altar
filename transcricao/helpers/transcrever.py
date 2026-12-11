"""PORTEIRO da transcrição (skill editar-video, 18/11/2026). Use ESTE script em vez de chamar o transcribe.py direto.

  1. Tem ELEVENLABS_API_KEY (variável de ambiente ou .env do video-use)?  -> ElevenLabs Scribe palavra a palavra (como sempre).
  2. Não tem?  -> NÃO transcreve. Sai com código 3 e a mensagem SEM_CHAVE. O Claude pergunta à pessoa:
        (a) informar uma chave da ElevenLabs agora (grava em <video-use>/.env), ou
        (b) usar o Whisper local e gratuito (faster-whisper). Só roda (b) depois do SIM dela.
  3. --local  -> Whisper local (faster-whisper), idioma pt, tempo por palavra, no MESMO formato do Scribe
     (words: word/spacing com start, end, speaker_id, logprob), no mesmo lugar (<edit>/transcripts/<video>.json).
     GPU (CUDA) -> medium (float16); sem GPU -> small (int8; avisa que demora mais). --modelo troca (small, medium, large-v3, large-v3-turbo).
     MEDIDO 09/12 (Dr. Vinícius IMG_7101, 59 s, contra a ElevenLabs): medium na RTX 3050 = 14 s, 96,4 % das palavras iguais, início da
     palavra a 30 ms (mediana; 90 % até 90 ms). large-v3 na placa = 26 s, 93,5 %, 150 ms (tempo PIOR). turbo = 9 s, 93,5 %, 90 ms.
     small no processador (o que rodava antes) = 44 s, 93,5 %, 70 ms. Por isso o padrão com placa é o medium, não o large-v3.
     A 1ª vez baixa o modelo (small ~0,5 GB · medium ~1,5 GB · large-v3 ~3 GB).

Uso:
  uv run --project <video-use> python helpers/transcrever.py <video> [--edit-dir <edit>] [--language pt]
  UV_CACHE_DIR=D:/CLAUDE/uv-cache-placa uv run --project <video-use> --with faster-whisper --with nvidia-cublas-cu12 --with "nvidia-cudnn-cu12==9.*" python helpers/transcrever.py <video> --local
  (09/12: os dois pacotes nvidia-* trazem as bibliotecas da placa (cuBLAS e cuDNN), sem instalar o CUDA Toolkit. Sem eles o
   Whisper via a RTX, falhava ao carregar e caía no processador com o modelo small. Ficam no cache D:/CLAUDE/uv-cache-placa (~2 GB),
   porque o C: está quase cheio; sem o UV_CACHE_DIR o uv baixaria tudo de novo no C:. Não pôr --with "av>=..." (quebra o faster-whisper).)
Diferenças do Whisper (avisar a pessoa): não separa quem fala (speaker_0 para tudo; se tiver voz de quem filma, conferir à mão)
e o tempo das palavras é um pouco menos preciso que o da ElevenLabs (conferir a folha de prévia)."""
from __future__ import annotations
import argparse, json, math, os, subprocess, sys, tempfile, time
from pathlib import Path

AQUI = Path(__file__).resolve().parent
RAIZ = AQUI.parent


def tem_chave() -> bool:
    if os.environ.get("ELEVENLABS_API_KEY", "").strip(): return True
    env = RAIZ / ".env"
    if env.exists():
        for ln in env.read_text(encoding="utf-8", errors="ignore").splitlines():
            k, _, v = ln.partition("=")
            if k.strip() == "ELEVENLABS_API_KEY" and v.strip().strip('"\''): return True
    return False


def saida(video: Path, edit_dir: Path | None) -> Path:
    ed = edit_dir or (video.parent / "edit")
    d = ed / "transcripts"; d.mkdir(parents=True, exist_ok=True)
    return d / f"{video.stem}.json"


def dlls_da_placa() -> list[str]:
    """Windows: põe no caminho as DLLs do CUDA que vêm nos pacotes pip nvidia-cublas-cu12 e nvidia-cudnn-cu12 (09/12).
    Precisa rodar ANTES de importar o ctranslate2. Devolve as pastas achadas (vazio = pacotes não instalados)."""
    if os.name != "nt": return []
    import importlib.util
    achou = []
    for pkg in ("nvidia.cublas", "nvidia.cudnn", "nvidia.cuda_nvrtc", "nvidia.cuda_runtime"):
        try: spec = importlib.util.find_spec(pkg)
        except (ImportError, ValueError): spec = None
        for base in (spec.submodule_search_locations or []) if spec else []:
            b = Path(base) / "bin"
            if b.is_dir() and str(b) not in achou:
                os.add_dll_directory(str(b)); os.environ["PATH"] = str(b) + os.pathsep + os.environ.get("PATH", ""); achou.append(str(b))
    return achou


def whisper_local(video: Path, out: Path, idioma: str, modelo: str | None) -> None:
    libs = dlls_da_placa()
    try:
        from faster_whisper import WhisperModel
        import ctranslate2
    except ImportError:
        sys.exit("Falta o faster-whisper. Rode com:  uv run --project <video-use> --with faster-whisper python helpers/transcrever.py ... --local")
    gpu = False
    # 10/12 (Alemão): não usar mais a placa NVIDIA (TDR + tela azul). Whisper no processador; a placa só com PLACA_NVIDIA=1.
    if os.environ.get("PLACA_NVIDIA") == "1":
        try: gpu = ctranslate2.get_cuda_device_count() > 0
        except Exception: pass
    if gpu and not libs and os.name == "nt":
        print("Placa NVIDIA achada, mas sem as bibliotecas cuBLAS/cuDNN: rode com  --with nvidia-cublas-cu12 --with \"nvidia-cudnn-cu12==9.*\"  "
              "para usar a placa (senão cai no processador).", flush=True)
    nome = modelo or "medium"   # 10/12: medium também no processador (int8): 4 min de fala em poucos minutos, acerta mais que o small   # 09/12: medium na placa ganhou do large-v3 em acerto e no tempo das palavras
    if not gpu: print(f"Whisper no processador (a placa NVIDIA fica desligada, 10/12): Whisper '{nome}' no processador. Demora mais (um Reel de 1 min leva ~1-3 min).", flush=True)
    with tempfile.TemporaryDirectory() as td:
        wav = Path(td) / "audio.wav"
        subprocess.run(["ffmpeg", "-y", "-v", "error", "-i", str(video), "-vn", "-ac", "1", "-ar", "16000", "-c:a", "pcm_s16le", str(wav)], check=True)
        t0 = time.time()
        try:
            if gpu:
                try:
                    m = WhisperModel(nome, device="cuda", compute_type="float16")
                    segs, info = m.transcribe(str(wav), language=idioma, word_timestamps=True, vad_filter=True, beam_size=5)
                    segs = list(segs)
                except Exception as e:   # 09/12: placa de 6 GB sem memória para float16 -> int8_float16 (metade da memória, mesma qualidade na prática)
                    if "memory" not in str(e).lower(): raise
                    print("Memória da placa curta para float16; tentando int8_float16.", flush=True)
                    m = WhisperModel(nome, device="cuda", compute_type="int8_float16")
                    segs, info = m.transcribe(str(wav), language=idioma, word_timestamps=True, vad_filter=True, beam_size=5)
                    segs = list(segs)
                print(f"Whisper '{nome}' na placa de vídeo (CUDA).", flush=True)
            else:
                m = WhisperModel(nome, device="cpu", compute_type="int8")
                segs, info = m.transcribe(str(wav), language=idioma, word_timestamps=True, vad_filter=True, beam_size=5)
                segs = list(segs)
        except Exception as e:   # CUDA presente mas sem as bibliotecas certas: cai para o processador
            if not gpu: raise
            print(f"GPU falhou ({e.__class__.__name__}: {str(e)[:160]}); usando o processador com 'small'.", flush=True)
            nome = modelo if modelo and modelo != "large-v3" else "small"
            m = WhisperModel(nome, device="cpu", compute_type="int8")
            segs, info = m.transcribe(str(wav), language=idioma, word_timestamps=True, vad_filter=True, beam_size=5)
            segs = list(segs)
    words, texto, ult = [], [], None
    for s in segs:
        for w in (s.words or []):
            t = w.word.strip()
            if not t: continue
            st, en = round(float(w.start), 3), round(float(w.end), 3)
            if ult is not None:   # espaço entre palavras, como o Scribe grava
                words.append({"text": " ", "start": ult, "end": max(ult, st), "type": "spacing", "speaker_id": "speaker_0", "logprob": 0.0})
            words.append({"text": t, "start": st, "end": en, "type": "word", "speaker_id": "speaker_0",
                          "logprob": round(math.log(max(float(w.probability), 1e-6)), 6)})
            texto.append(t); ult = en
    payload = {"language_code": {"pt": "por"}.get(idioma, idioma), "language_probability": round(float(getattr(info, "language_probability", 1.0)), 4),
               "text": " ".join(texto), "words": words, "transcription_id": f"whisper-local-{nome}",
               "audio_duration_secs": round(float(getattr(info, "duration", 0.0)), 3)}
    out.write_text(json.dumps(payload, indent=2, ensure_ascii=False), encoding="utf-8")
    print(f"  salvo: {out} · Whisper {nome} · {sum(1 for w in words if w['type'] == 'word')} palavras · {time.time() - t0:.0f} s")


def main() -> None:
    ap = argparse.ArgumentParser()
    ap.add_argument("video"); ap.add_argument("--edit-dir"); ap.add_argument("--language", default="pt")
    ap.add_argument("--local", action="store_true", help="Whisper local (só depois do SIM da pessoa)")
    ap.add_argument("--modelo", help="small | medium | large-v3 (padrão: medium com placa NVIDIA, small sem)")
    ap.add_argument("--forcar", action="store_true", help="refaz mesmo se já existir")
    a, resto = ap.parse_known_args()
    video = Path(a.video).resolve(); out = saida(video, Path(a.edit_dir).resolve() if a.edit_dir else None)
    if out.exists() and not a.forcar: print(f"já existe: {out.name}"); return
    if a.local:
        whisper_local(video, out, a.language, a.modelo); return
    if not tem_chave():
        print("SEM_CHAVE: não encontrei a ELEVENLABS_API_KEY (variável de ambiente nem video-use/.env).\n"
              "Pergunte à pessoa: (a) informar uma chave da ElevenLabs agora (elevenlabs.io -> API Keys; gravar em "
              f"{RAIZ / '.env'} como ELEVENLABS_API_KEY=...), ou (b) usar o Whisper local e gratuito "
              "(roda no PC, baixa o modelo na 1ª vez; não separa quem fala). Só use --local depois do SIM.")
        sys.exit(3)
    cmd = [sys.executable, str(AQUI / "transcribe.py"), str(video)] + (["--edit-dir", a.edit_dir] if a.edit_dir else []) + resto
    if a.language and a.language != "pt": cmd += ["--language", a.language]
    sys.exit(subprocess.run(cmd).returncode)


if __name__ == "__main__":
    main()
