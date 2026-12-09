"""Append the standard @lghomecare closing voice-over to a new film's voice, unless the voice already says it.

The closing (public/brand/outro-vo.wav, the user's own recording, 7.7 s):
  "saya boleh bantu uruskan dari A sampai Z. Jom follow saya sekarang untuk lebih banyak tips dan info menarik."
It drives the brand ending (src/brand/Ending.tsx): the agent's card pops on "saya boleh bantu", the follow pop-up on
"Jom", the hand taps FOLLOW on "sekarang". Every video of this kit ends with it (SKILL.md).

Usage:
  python scripts/add_outro.py <voice.wav> <out.wav> [--words words.json] [--gap 0.4] [--force]
  --words: a transcript of <voice.wav> (words_from_voice.py output; its <name>_raw.json, the raw recognition, is used
           when it sits next to it); if it already has "Jom ... follow" near the end,
           nothing is appended (the film uses the user's own closing) unless --force
Then add the two lines it prints as the last beats of SCRIPT.md and re-run words_from_voice.py on <out.wav>.
"""
import argparse
import json
import wave
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("voice")
ap.add_argument("out")
ap.add_argument("--words", help="words.json of <voice> (skip appending when it already closes with 'Jom follow')")
ap.add_argument("--gap", type=float, default=0.4, help="silence between the voice and the closing, s (default 0.4)")
ap.add_argument("--force", action="store_true", help="append even if the voice already has a closing")
a = ap.parse_args()

import numpy as np  # noqa: E402

R3D = Path(__file__).resolve().parents[1]
OUTRO = R3D / "public" / "brand" / "outro-vo.wav"
LINES = ["saya boleh bantu uruskan dari A sampai Z.", "Jom follow saya sekarang untuk lebih banyak tips dan info menarik."]


def read(p):
    with wave.open(str(p), "rb") as w:
        sr, ch, sw, n = w.getframerate(), w.getnchannels(), w.getsampwidth(), w.getnframes()
        raw = w.readframes(n)
    if sw != 2:
        raise SystemExit(f"{p}: 16-bit wav expected (convert with ffmpeg -c:a pcm_s16le)")
    return np.frombuffer(raw, "<i2").astype(np.float64).reshape(-1, ch).mean(1) / 32768.0, sr


if a.words and not a.force:
    # judge by what was HEARD: words.json is aligned to SCRIPT.md, and a SCRIPT.md that already lists the closing beats
    # gives it (interpolated) "Jom follow" words the voice never said. Use the raw recognition when it is there.
    wp = Path(a.words)
    raw = wp.with_name(wp.stem + "_raw.json")
    if raw.exists():
        wp = raw
    elif any(w.get("guess") for w in json.loads(wp.read_text(encoding="utf-8-sig"))[-25:]):
        raise SystemExit(f"{a.words}: its last words are interpolated (guess): pass the raw recognition (<words>_raw.json)")
    ws = [w["w"].lower().strip(",.?!") for w in json.loads(wp.read_text(encoding="utf-8-sig"))]
    tail = ws[-25:]
    if "jom" in tail and "follow" in tail:
        raise SystemExit("the voice already closes with 'Jom ... follow': not appended (use --force to append anyway)")

v, sr = read(a.voice)
o, so = read(OUTRO)
if so != sr:
    from scipy import signal
    g = np.gcd(sr, so)
    o = signal.resample_poly(o, sr // g, so // g)
# match the loudness of the closing to the voice (RMS over the speech, -45 dBFS gate)
def rms(x):
    b = x[: len(x) // 480 * 480].reshape(-1, 480)
    e = np.sqrt((b ** 2).mean(1))
    e = e[e > 10 ** (-45 / 20)]
    return float(np.sqrt((e ** 2).mean())) if len(e) else 1e-9
o *= rms(v) / rms(o)
# trim the voice's trailing silence, then gap + closing
e = np.flatnonzero(np.abs(v) > 10 ** (-45 / 20))
v = v[: (e[-1] + int(0.05 * sr)) if len(e) else len(v)]
y = np.concatenate([v, np.zeros(int(a.gap * sr)), o])
peak = np.abs(y).max()
if peak > 0.98:
    y *= 0.98 / peak
with wave.open(a.out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
print(f"{a.out}: {len(v) / sr:.2f} s voice + {a.gap:.2f} s + {len(o) / sr:.2f} s closing = {len(y) / sr:.2f} s")
print("Add as the last beats of SCRIPT.md:")
for line in LINES:
    print("  " + line)
