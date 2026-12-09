"""Re-time a recorded voice-over (dialogue or monologue) and give a second character their own voice.

The user allows cutting the VO: drop retakes, shorten long pauses, set the pause where the speaker changes (Hari 2,
Dec 2026). All cuts are inside silences (an energy envelope: silence = < noise floor + 10 dB), spliced with 10 ms
crossfades; pauses that must grow are padded with the recording's own room tone, so the joins are inaudible.

  --drop a-b         remove [a, b) seconds (a retake); repeatable. Put a and b in silences (see --map).
  --who SPK:i-j,...  speakers by word index of --words (the raw transcript of <in>); words not listed keep the last one
  --change 0.4       pause where the speaker changes, exactly (padded or cut); brief: 0.3-0.5 s
  --max 0.38         longest pause inside one speaker's lines (longer ones are cut down to it)
  --after i:sec      the pause after word i, exactly (a scene break); repeatable
  --head 0.25 --tail 0.4   silence kept before the first / after the last word
  --voice SPK:pitch:formant   shift a speaker's lines: pitch in semitones, formant ratio (1.0 = same throat;
                     1.06-1.10 = a smaller, younger-sounding person). ffmpeg rubberband + asetrate, length unchanged.
  --map              only print the silences, speakers and planned edits; write nothing

Writes <out> and <out>_words.json (the transcript moved onto the new timeline, with "who"). Then: add_outro.py,
words_from_voice.py on the result (the real words.json), vo_shure.py last.

Usage: python scripts/vo_retime.py raw.wav dry.wav --words words_raw.json --drop 9.5-17.65 \
         --who ALI:0-17,AIMAN:18-91,ALI:92-98,AIMAN:99-111 --change 0.4 --max 0.38 --after 63:0.6 --voice ALI:2.5:1.07
"""
import argparse
import json
import subprocess
import tempfile
from pathlib import Path

import numpy as np
import soundfile as sf

ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
ap.add_argument("inp"); ap.add_argument("out")
ap.add_argument("--words", required=True)
ap.add_argument("--drop", action="append", default=[])
ap.add_argument("--who", default="")
ap.add_argument("--change", type=float, default=0.4)
ap.add_argument("--max", type=float, default=0.38)
ap.add_argument("--after", action="append", default=[])
ap.add_argument("--head", type=float, default=0.25)
ap.add_argument("--tail", type=float, default=0.4)
ap.add_argument("--voice", action="append", default=[])
ap.add_argument("--map", action="store_true")
a = ap.parse_args()

y, sr = sf.read(a.inp, always_2d=True)
y = y.mean(axis=1)
words = json.load(open(a.words, encoding="utf-8"))
who, cur = [], None
spans = []
for part in filter(None, a.who.split(",")):
    spk, rng = part.split(":"); i, j = map(int, rng.split("-")); spans.append((spk, i, j))
for k in range(len(words)):
    for spk, i, j in spans:
        if i <= k <= j: cur = spk
    who.append(cur)
for k, w in enumerate(words): w["who"] = who[k]; w["i"] = k
after = {int(s.split(":")[0]): float(s.split(":")[1]) for s in a.after}

def envelope(x):
    h, hop = int(0.05 * sr), int(0.01 * sr)
    p = np.convolve(x ** 2, np.ones(h) / h, "same")[::hop]
    return 10 * np.log10(p + 1e-12), hop

def silences(x):
    db, hop = envelope(x)
    thr = np.percentile(db, 5) + 10
    q = db < thr
    runs, k = [], 0
    while k < len(q):
        if q[k]:
            j = k
            while j < len(q) and q[j]: j += 1
            if (j - k) * hop / sr >= 0.12 or k == 0 or j == len(q): runs.append((k * hop / sr, min(len(x), j * hop) / sr))
            k = j
        else: k += 1
    return runs, thr

# segments of the source kept, in order: (src_a, src_b); everything else is cut. Inserted room tone: ("tone", dur)
def tl_map(segs, t):
    """source time -> output time (a time inside a cut goes to the next kept sample)"""
    o = 0.0
    for s in segs:
        if s[0] == "tone": o += s[1]; continue
        if t < s[0]: return o
        if t < s[1]: return o + t - s[0]
        o += s[1] - s[0]
    return o

drops = sorted(tuple(map(float, d.split("-"))) for d in a.drop)
for w in words: w["gone"] = any(d0 <= (w["s"] + w["e"]) / 2 < d1 for d0, d1 in drops)
live = [w for w in words if not w["gone"]]
runs, thr = silences(y)
# a drop is a silence in effect: merge it with the silences touching it
for d0, d1 in drops:
    near = [r for r in runs if r[1] >= d0 - 0.05 and r[0] <= d1 + 0.05]
    lo = min([d0] + [r[0] for r in near]); hi = max([d1] + [r[1] for r in near])
    runs = [r for r in runs if r not in near] + [(lo, hi)]
runs.sort()

T = len(y) / sr
plan = []  # (silence a, b, target length, why)
for (s0, s1) in runs:
    prev = [w for w in live if w["s"] < s0 + 0.02]
    nxt = [w for w in live if w["s"] >= s0 + 0.02]
    L = s1 - s0
    if s0 < 0.01 or not prev: tgt, why = min(L, a.head), "head"
    elif s1 > T - 0.01 or not nxt: tgt, why = min(L, a.tail), "tail"
    else:
        p, n = prev[-1], nxt[0]
        if p["i"] in after: tgt, why = after[p["i"]], f"after #{p['i']} {p['w']}"
        elif p["who"] != n["who"]: tgt, why = a.change, f"{p['who']} -> {n['who']}"
        elif L > a.max: tgt, why = a.max, f"long pause ({p['who']})"
        else: continue
    if abs(L - tgt) > 0.02 or why.startswith(("head", "tail")): plan.append((s0, s1, tgt, why))

print(f"noise floor + 10 dB = {thr:.1f} dB; {len(runs)} silences, {len(plan)} edits")
for s0, s1, tgt, why in plan: print(f"  {s0:7.2f}-{s1:7.2f} ({s1 - s0:4.2f} s) -> {tgt:4.2f} s   {why}")
if a.map:
    for w in words: print(f"  #{w['i']:3d} {w['s']:6.2f} {w['who'] or '-':6s} {'(dropped) ' if w['gone'] else ''}{w['w']}")
    raise SystemExit

# room tone: the quietest 0.4 s of the recording
db, hop = envelope(y)
win = int(0.4 * sr / hop)
k0 = int(np.argmin(np.convolve(db, np.ones(win) / win, "valid"))) * hop
tone = y[k0:k0 + int(0.4 * sr)]
segs, pos = [], 0.0
for s0, s1, tgt, why in plan:
    L = s1 - s0
    if why == "head": segs.append(("tone", 0.0)); pos = s1 - tgt; continue
    if why == "tail": segs.append((pos, s0 + tgt)); pos = T; continue
    m = (s0 + s1) / 2
    if tgt < L: segs.append((pos, s0 + tgt / 2)); pos = s1 - tgt / 2  # keep tgt/2 at each edge, cut the middle
    else: segs.append((pos, m)); segs.append(("tone", tgt - L)); pos = m
if pos < T: segs.append((pos, T))

XF = int(0.01 * sr)
def fade(x):
    if len(x) > 2 * XF:
        r = np.linspace(0, 1, XF); x = x.copy(); x[:XF] *= r; x[-XF:] *= r[::-1]
    return x
parts = []
for s in segs:
    if s[0] == "tone":
        n = int(round(s[1] * sr))
        if n: parts.append(fade(np.resize(tone, n)))
    else:
        parts.append(fade(y[int(s[0] * sr):int(s[1] * sr)]))
# crossfade-join (overlap XF) so the room tone never steps
out = parts[0]
for p in parts[1:]:
    if len(out) > XF and len(p) > XF:
        out = np.concatenate([out[:-XF], out[-XF:] + p[:XF], p[XF:]])
    else: out = np.concatenate([out, p])

nw = []
for w in live:
    nw.append({"w": w["w"], "s": round(tl_map(segs, w["s"]), 3), "e": round(tl_map(segs, w["e"]), 3), "who": w["who"]})

# a second character's voice: pitch (semitones) + formant ratio on that speaker's runs of words
for v in a.voice:
    spk, st, fr = v.split(":"); st, fr = float(st), float(fr)
    P = 2 ** (st / 12)
    runs_spk, k = [], 0
    while k < len(nw):
        if nw[k]["who"] == spk:
            j = k
            while j + 1 < len(nw) and nw[j + 1]["who"] == spk: j += 1
            runs_spk.append((max(0, nw[k]["s"] - 0.12), nw[j]["e"] + 0.2)); k = j + 1
        else: k += 1
    with tempfile.TemporaryDirectory() as td:
        for r0, r1 in runs_spk:
            i0, i1 = int(r0 * sr), min(len(out), int(r1 * sr))
            src, dst = Path(td) / "a.wav", Path(td) / "b.wav"
            sf.write(src, out[i0:i1], sr, subtype="FLOAT")
            chain = f"asetrate={sr * fr:.0f},aresample={sr},atempo={1 / fr:.6f},rubberband=pitch={P / fr:.6f}:formant=preserved:transients=smooth"
            subprocess.run(["ffmpeg", "-hide_banner", "-loglevel", "error", "-y", "-i", str(src), "-af", chain, str(dst)], check=True)
            z, _ = sf.read(dst)
            z = np.resize(z, i1 - i0) if len(z) >= i1 - i0 else np.concatenate([z, np.zeros(i1 - i0 - len(z))])
            r = np.ones(i1 - i0); f = int(0.03 * sr); r[:f] = np.linspace(0, 1, f); r[-f:] = np.linspace(1, 0, f)
            out[i0:i1] = out[i0:i1] * (1 - r) + z * r
        print(f"voice {spk}: {st:+.1f} st, formant x{fr:.2f} on {len(runs_spk)} runs")

sf.write(a.out, out.astype(np.float32), sr, subtype="PCM_16")
json.dump(nw, open(Path(a.out).with_name(Path(a.out).stem + "_words.json"), "w", encoding="utf-8"), ensure_ascii=False, indent=0)
print(f"{a.out}: {T:.2f} s -> {len(out) / sr:.2f} s")
