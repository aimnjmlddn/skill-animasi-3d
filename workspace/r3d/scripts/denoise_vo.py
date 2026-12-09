"""Spectral-gate noise reduction for a voice-over, profiled from its own pauses (no model download, numpy + scipy).

The noise print is taken from the gaps between words (words.json); every STFT bin is gated against it with a soft
mask smoothed over time and frequency (no "musical noise" chirps), down to a floor of --floor dB, never to silence.
Timing is unchanged (same length, zero-phase), so words.json still fits.

Usage: python scripts/denoise_vo.py <in.wav> <out.wav> --words words.json [--floor -22] [--k 1.6]
"""
import argparse
import json
import wave

import numpy as np
from scipy import ndimage, signal

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("inp")
ap.add_argument("out")
ap.add_argument("--words", required=True)
ap.add_argument("--floor", type=float, default=-22.0, help="max reduction in noise-only bins, dB (default -22)")
ap.add_argument("--k", type=float, default=1.6, help="gate threshold = noise mean + k * std (default 1.6)")
a = ap.parse_args()

with wave.open(a.inp, "rb") as w:
    sr, ch, n = w.getframerate(), w.getnchannels(), w.getnframes()
    x = np.frombuffer(w.readframes(n), "<i2").astype(np.float64).reshape(-1, ch).mean(1) / 32768.0
words = json.load(open(a.words, encoding="utf-8-sig"))

NF, HOP = 2048, 512
f, t, Z = signal.stft(x, sr, nperseg=NF, noverlap=NF - HOP, boundary="even")
mag = np.abs(Z)
# noise frames: pauses of 0.3 s or more between words (trimmed 0.1 s each side), plus the lead-in before the first word
gaps = [(0.0, words[0]["s"] - 0.1)] + [(p["e"] + 0.1, q["s"] - 0.1) for p, q in zip(words, words[1:]) if q["s"] - p["e"] > 0.3]
sel = np.zeros(len(t), bool)
for s, e in gaps:
    if e > s:
        sel |= (t >= s) & (t <= e)
if sel.sum() < 10:
    raise SystemExit("not enough pauses to profile the noise")
ldb = 20 * np.log10(mag + 1e-10)
mu, sd = ldb[:, sel].mean(1, keepdims=True), ldb[:, sel].std(1, keepdims=True)
thr = mu + a.k * sd
# soft mask: 0 dB well above the threshold, the floor below it (6 dB transition), smoothed in time and frequency
over = np.clip((ldb - thr) / 6.0 + 0.5, 0, 1)
over = ndimage.uniform_filter(ndimage.maximum_filter(over, size=(5, 3)), size=(3, 3))  # protect narrow speech harmonics, then soften
gain_db = a.floor * (1 - over)
G = 10 ** (gain_db / 20)
_, y = signal.istft(Z * G, sr, nperseg=NF, noverlap=NF - HOP, boundary=True)
y = y[: len(x)]
if len(y) < len(x):
    y = np.pad(y, (0, len(x) - len(y)))
peak = np.abs(y).max()
if peak > 0.98:
    y *= 0.98 / peak
with wave.open(a.out, "wb") as w:
    w.setnchannels(1); w.setsampwidth(2); w.setframerate(sr)
    w.writeframes(np.round(y * 32767).astype("<i2").tobytes())
print(f"{a.out}: {sel.sum()} noise frames ({sel.sum() * HOP / sr:.1f} s) profiled, floor {a.floor} dB, {len(y) / sr:.2f} s")
