"""Narração das cenas com Kokoro, offline: pt (voz pf_dora) e en (voz af_heart).

Fonte: kokoro-onnx (PyPI) e kokoro-v1.0.int8.onnx / voices-v1.0.bin (GitHub thewh1teagle/kokoro-onnx,
release model-files-v1.0). Obtido em: 2026-12-15.
Reproduzir: python tts.py pt|en [cena ...] -> audio/<lang>/<cena>.wav e audio/<lang>/timing.json
Cada frase é sintetizada à parte (o tempo de cada legenda vem daí), com pausas curtas entre frases;
depois um tratamento leve (corte de graves, presença, compressão suave).
"""
import json, os, subprocess, sys
from pathlib import Path
import numpy as np, soundfile as sf
sys.path.insert(0, str(Path(__file__).parent))
from roteiro import SCENES, VOICE, speak
from kokoro_onnx import Kokoro

from paths import KOKORO, WORK
MODELS = KOKORO
K = Kokoro(str(MODELS / "kokoro-v1.0.int8.onnx"), str(MODELS / "voices-v1.0.bin"))
lang = sys.argv[1]
only = sys.argv[2:]
voice, code, speed = VOICE[lang]
out = WORK / "audio" / lang
out.mkdir(parents=True, exist_ok=True)
GAP, LEAD, SR = 0.30, 0.25, 24000
tf = out / "timing.json"
timing = json.loads(tf.read_text()) if tf.exists() else {}
for sc in SCENES:
    if only and sc["id"] not in only:
        continue
    parts, t, rows = [np.zeros(int(SR * LEAD), np.float32)], LEAD, []
    for line in sc["lines"][lang]:
        s, sr = K.create(speak(line, lang), voice=voice, speed=speed, lang=code)
        s = s.astype(np.float32)
        nz = np.where(np.abs(s) > 0.01)[0]
        s = s[max(0, nz[0] - 500): nz[-1] + 1100] if len(nz) else s
        rows.append({"text": line, "start": round(t, 3), "end": round(t + len(s) / sr, 3)})
        parts += [s, np.zeros(int(sr * GAP), np.float32)]
        t += len(s) / sr + GAP
    a = np.concatenate(parts)
    raw = out / f"_{sc['id']}_raw.wav"
    sf.write(raw, a / max(1e-6, np.abs(a).max()) * 0.8, SR)
    subprocess.run(["ffmpeg", "-loglevel", "error", "-y", "-i", str(raw), "-af",
                    "highpass=f=75,equalizer=f=220:t=q:w=1.0:g=-1.5,equalizer=f=3200:t=q:w=1.2:g=2.0,"
                    "acompressor=threshold=-20dB:ratio=2.2:attack=8:release=120:makeup=2",
                    "-ar", "48000", str(out / f"{sc['id']}.wav")], check=True)
    raw.unlink()
    timing[sc["id"]] = {"dur": round(len(a) / SR, 3), "lines": rows}
    print(lang, sc["id"], timing[sc["id"]]["dur"], flush=True)
tf.write_text(json.dumps(timing, indent=1, ensure_ascii=False))
print("total", round(sum(v["dur"] for v in timing.values()), 1))
