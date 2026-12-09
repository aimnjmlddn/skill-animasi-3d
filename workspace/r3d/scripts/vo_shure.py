"""Polish a voice-over to a broadcast "Shure dynamic mic" sound (SM7B-style), the user's chosen VO sound (Dec 2026).

  1. noise reduction profiled from the VO's own pauses (scripts/denoise_vo.py: spectral gate, speech harmonics kept)
  2. ffmpeg chain: high-pass 80 Hz, light FFT denoise, +2.5 dB warmth at 115 Hz, -2.5 dB mud at 350 Hz,
     +3 dB presence at 4.6 kHz, -1.5 dB above 11 kHz, de-esser, 3:1 compressor, a soft gate on the pauses, limiter
Length and timing are unchanged (words.json still fits). Run it AFTER add_outro.py and words_from_voice.py, on the
final voice.wav; keep the untouched file as voice_dry.wav. Writes an A/B clip (6 s before, 6 s after) with --ab.

Usage: python scripts/vo_shure.py <voice_dry.wav> <voice.wav> --words words.json [--ab ab.wav] [--floor -20] [--k 1.3]
"""
import argparse
import subprocess
import sys
import tempfile
from pathlib import Path

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("inp")
ap.add_argument("out")
ap.add_argument("--words", required=True)
ap.add_argument("--floor", default="-20", help="denoise floor dB (default -20; -22 stronger, -16 gentler)")
ap.add_argument("--k", default="1.3", help="denoise threshold, std above the noise (default 1.3)")
ap.add_argument("--ab", help="also write a loudness-matched before/after clip here")
ap.add_argument("--ab-at", type=float, default=6.5, help="A/B clip start, s (default 6.5)")
a = ap.parse_args()

CHAIN = ("highpass=f=80:poles=2,afftdn=nr=6:nf=-55,"
         "equalizer=f=115:t=q:w=0.8:g=2.5,equalizer=f=350:t=q:w=1.0:g=-2.5,equalizer=f=4600:t=q:w=0.9:g=3.0,"
         "highshelf=f=11000:g=-1.5,deesser=i=0.35:m=0.5:f=0.5,"
         "acompressor=threshold=0.125:ratio=3:attack=5:release=90:makeup=1.6:knee=3,"
         "agate=threshold=0.012:ratio=2.5:range=0.25:attack=8:release=180:knee=4,alimiter=limit=0.95:level=false")
here = Path(__file__).resolve().parent
with tempfile.TemporaryDirectory() as td:
    clean = str(Path(td) / "clean.wav")
    subprocess.run([sys.executable, str(here / "denoise_vo.py"), a.inp, clean, "--words", a.words, "--floor", a.floor, "--k", a.k], check=True)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", clean, "-af", CHAIN, "-ar", "48000", "-ac", "1",
                    "-c:a", "pcm_s16le", a.out], check=True)
print(f"{a.out}: denoised + Shure-style chain")
if a.ab:
    t = str(a.ab_at)
    subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-ss", t, "-t", "6", "-i", a.inp, "-ss", t, "-t", "6", "-i", a.out,
                    "-filter_complex", "[0]loudnorm=I=-16[a];[1]loudnorm=I=-16[b];[a][b]concat=n=2:v=0:a=1", a.ab], check=True)
    print(f"{a.ab}: 6 s before, 6 s after")
