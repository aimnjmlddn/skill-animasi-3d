"""Cut the standard closing voice-over from a finished film's voice.wav: "saya boleh bantu uruskan dari A sampai Z.
Jom follow saya sekarang untuk lebih banyak tips dan info menarik." -> public/brand/outro-vo.wav (48 kHz mono 16-bit)
and src/brand/outro.json (its words, times relative to the clip start; the beat numbers say which pop-up each line
drives: 1 = the agent card, 2 = the follow pop-up).

Usage: python scripts/cut_outro.py <voice.wav> <words.json> <first word index> <last word index> [--pad 0.25]
(made from stories/jalan-3-13: words 99..117)
"""
import argparse
import json
import wave
from pathlib import Path

import numpy as np

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("voice")
ap.add_argument("words")
ap.add_argument("first", type=int)
ap.add_argument("last", type=int)
ap.add_argument("--pad", type=float, default=0.25, help="silence kept before the first and after the last word (s)")
ap.add_argument("--follow-word", default="Jom", help="the word that starts the follow line (beat 2)")
a = ap.parse_args()

R3D = Path(__file__).resolve().parents[1]
with wave.open(a.voice, "rb") as w:
    sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
    raw = w.readframes(n)
assert sw == 2, "16-bit wav expected"
x = np.frombuffer(raw, "<i2").astype(np.float64).reshape(-1, ch).mean(1) / 32768.0
words = json.loads(Path(a.words).read_text(encoding="utf-8-sig"))[a.first: a.last + 1]
t0 = max(0.0, words[0]["s"] - a.pad)
t1 = min(len(x) / sr, words[-1]["e"] + a.pad + 0.15)
clip = x[int(t0 * sr): int(t1 * sr)].copy()
f = int(0.02 * sr)
clip[:f] *= np.linspace(0, 1, f)
clip[-int(0.12 * sr):] *= np.linspace(1, 0, int(0.12 * sr))
if sr != 48000:
    from scipy import signal
    g = np.gcd(48000, sr)
    clip = signal.resample_poly(clip, 48000 // g, sr // g)
out = R3D / "public" / "brand" / "outro-vo.wav"
out.parent.mkdir(parents=True, exist_ok=True)
with wave.open(str(out), "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(48000)
    w.writeframes(np.clip(np.round(clip * 32767), -32768, 32767).astype("<i2").tobytes())
beat = 1
rel = []
for wd in words:
    if wd["w"].strip(",.?!") == a.follow_word:
        beat = 2
    rel.append({"w": wd["w"], "s": round(wd["s"] - t0, 3), "e": round(wd["e"] - t0, 3), "beat": beat})
meta = {"dur": round(len(clip) / 48000, 3), "words": rel,
        "text": " ".join(wd["w"] for wd in words)}
(R3D / "src" / "brand").mkdir(parents=True, exist_ok=True)
(R3D / "src" / "brand" / "outro.json").write_text(json.dumps(meta, ensure_ascii=False, indent=1), encoding="utf-8")
print(f"outro-vo.wav {meta['dur']} s: {meta['text']}")
