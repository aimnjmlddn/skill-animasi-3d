#!/usr/bin/env python3
"""clip.py - pipeline clipping untuk campaign (Clippers Farm dll.): video panjang -> klip 9:16 bersari kata.

Langkah:
  python clip.py fetch URL -o work/            # muat turun (yt-dlp), simpan source.mp4
  python clip.py transcribe work/source.mp4     # Whisper (faster-whisper) -> .json (masa setiap perkataan) + .srt + .txt
  python clip.py cut work/source.mp4 --start 125.4 --end 170.2 -o clips/klip1.mp4
        [--no-reframe] [--no-captions] [--hook "TEKS ATAS"] [--words-per-line 3] [--style yellow|white]
  python clip.py batch work/source.mp4 clips.csv -o clips/   # banyak klip sekali gus (start,end,hook)

`cut` buat: potong segmen -> reframe 16:9 ke 9:16 ikut muka (MediaPipe, licin) -> sari kata gaya karaoke
(perkataan semasa diwarnakan) dibakar ke video -> 1080x1920, H.264 + AAC, -14 LUFS. Sedia upload TikTok/Reels/Shorts.
"""
import argparse, csv, json, os, shutil, subprocess, sys, tempfile
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
import numpy as np
FACE_MODEL = HERE / "models" / "blaze_face_short_range.tflite"
FONTS = HERE / "fonts"  # Anton (OFL): font tebal gaya klip viral
OUT_W, OUT_H = 1080, 1920
# Zon selamat UI TikTok (1080x1920): tab atas (LIVE/Following/For You) sampai ~y260,
# nama akaun + caption bermula ~y1610 ke bawah, butang kanan x>900. Semua teks kena duduk dalam zon ni.
HOOK_Y = 300      # atas kotak hook (dulu 150: berlanggar dengan tab TikTok)
VIDEO_SHIFT = 110 # video tengah (fit 4:5 / 1:1) diturunkan sikit supaya kepala tak bawah hook
CAP_Y = 1420      # tengah baris sari kata
CREDIT_Y = 1590   # bawah teks kredit/CTA (dulu 1720: tertutup dengan caption TikTok)


def run(cmd, cwd=None):
    print("+", " ".join(str(c) for c in cmd), file=sys.stderr)
    subprocess.run([str(c) for c in cmd], check=True, cwd=cwd)


def probe(path):
    out = subprocess.run(["ffprobe", "-v", "error", "-select_streams", "v:0", "-show_entries",
                          "stream=width,height,r_frame_rate:format=duration", "-of", "json", str(path)],
                         check=True, capture_output=True, text=True).stdout
    d = json.loads(out)
    s = d["streams"][0]
    num, den = s["r_frame_rate"].split("/")
    return int(s["width"]), int(s["height"]), float(num) / float(den), float(d["format"]["duration"])


# ---------------------------------------------------------------- fetch
def cmd_fetch(a):
    out = Path(a.out); out.mkdir(parents=True, exist_ok=True)
    run([sys.executable, "-m", "yt_dlp", "-f", "bv*[height<=1080][ext=mp4]+ba[ext=m4a]/b[height<=1080]/b",
         "--merge-output-format", "mp4", "-o", str(out / "source.%(ext)s"), "--write-info-json", a.url])
    print(out / "source.mp4")


# ---------------------------------------------------------------- transcribe
def fmt_srt(t):
    ms = int(round(t * 1000)); h, ms = divmod(ms, 3600000); m, ms = divmod(ms, 60000); s, ms = divmod(ms, 1000)
    return f"{h:02}:{m:02}:{s:02},{ms:03}"


def cmd_transcribe(a):
    from faster_whisper import WhisperModel
    src = Path(a.input)
    model = WhisperModel(a.model, device="auto", compute_type="int8")
    # audio dibaca dengan ffmpeg (16 kHz mono float32): elak konflik versi PyAV antara faster-whisper dan auto-editor
    import numpy as np
    pcm = subprocess.run(["ffmpeg", "-v", "error", "-i", str(src), "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"],
                         check=True, capture_output=True).stdout
    audio = np.frombuffer(pcm, dtype=np.float32)
    segs, info = model.transcribe(audio, language=a.lang, word_timestamps=True, vad_filter=True)
    print(f"bahasa: {info.language} ({info.language_probability:.2f}), {info.duration:.0f}s", file=sys.stderr)
    data = []
    for s in segs:
        data.append({"start": s.start, "end": s.end, "text": s.text.strip(),
                     "words": [{"start": w.start, "end": w.end, "word": w.word.strip()} for w in (s.words or [])]})
        print(f"[{s.start:7.1f} - {s.end:7.1f}] {s.text.strip()}", file=sys.stderr)
    base = src.with_suffix("")
    Path(f"{base}.json").write_text(json.dumps({"language": info.language, "segments": data}, ensure_ascii=False, indent=1))
    with open(f"{base}.srt", "w") as f:
        for i, s in enumerate(data, 1):
            f.write(f"{i}\n{fmt_srt(s['start'])} --> {fmt_srt(s['end'])}\n{s['text']}\n\n")
    # .txt bertanda masa: senang untuk Claude/anda cari momen viral
    Path(f"{base}.txt").write_text("\n".join(f"[{s['start']:.1f}-{s['end']:.1f}] {s['text']}" for s in data))
    print(f"{base}.json  {base}.srt  {base}.txt")


def cmd_retranscribe(a):
    """Transkrip semula julat klip dalam clips.csv dengan mod multibahasa (setiap ayat ikut bahasa asal:
    BM/English/Indonesia tak diterjemah) dan model lebih besar, kemudian ganti perkataan dalam <video>.json."""
    from faster_whisper import WhisperModel
    src = Path(a.input); js = src.with_suffix(".json")
    data = json.loads(js.read_text())
    model = WhisperModel(a.model, device="auto", compute_type="int8")
    with open(a.csv) as f:
        rows = list(csv.DictReader(f))
    for row in rows:
        s0, s1 = float(row["start"]) - 1.0, float(row["end"]) + 1.0
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{max(s0, 0):.3f}", "-i", str(src), "-t", f"{s1 - max(s0, 0):.3f}",
                              "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
        segs, _ = model.transcribe(np.frombuffer(pcm, dtype=np.float32), multilingual=True, word_timestamps=True,
                                   vad_filter=True, initial_prompt=a.prompt)
        off = max(s0, 0)
        new = [{"start": x.start + off, "end": x.end + off, "text": x.text.strip(),
                "words": [{"start": w.start + off, "end": w.end + off, "word": w.word.strip()} for w in (x.words or [])]}
               for x in segs]
        data["segments"] = [x for x in data["segments"] if x["end"] <= off or x["start"] >= off + (s1 - off)] + new
        data["segments"].sort(key=lambda x: x["start"])
        print(f"--- {row.get('name', '')} [{row['start']}-{row['end']}]", file=sys.stderr)
        for x in new:
            print(f"[{x['start']:.1f}-{x['end']:.1f}] {x['text']}", file=sys.stderr)
    js.write_text(json.dumps(data, ensure_ascii=False, indent=1))
    print(js)


def load_words(src, start, end):
    js = Path(src).with_suffix(".json")
    if not js.exists():
        sys.exit(f"Tiada {js}. Jalankan dulu: python clip.py transcribe {src}")
    words = []
    for s in json.loads(js.read_text())["segments"]:
        for w in s["words"]:
            if w["end"] > start and w["start"] < end and w["word"]:
                words.append({"start": max(w["start"], start) - start, "end": min(w["end"], end) - start, "word": w["word"]})
    # Whisper pecahkan perkataan berulang ("brand-brand" -> "brand", "-brand"): cantum semula
    merged = []
    for w in words:
        if merged and w["word"].startswith("-"):
            merged[-1] = {**merged[-1], "end": w["end"], "word": merged[-1]["word"] + w["word"]}
        else:
            merged.append(w)
    return merged


# ---------------------------------------------------------------- reframe (face tracking)
def face_track(src, start, end, step=0.2):
    """Pusat-x muka (0..1) setiap `step` saat; dilicinkan. Tiada muka -> 0.5."""
    import cv2, numpy as np
    det = None
    haar = cv2.CascadeClassifier(cv2.data.haarcascades + "haarcascade_frontalface_default.xml")
    try:
        import mediapipe as mp
        from mediapipe.tasks.python import vision, BaseOptions
        det = vision.FaceDetector.create_from_options(vision.FaceDetectorOptions(
            base_options=BaseOptions(model_asset_path=str(FACE_MODEL)), min_detection_confidence=0.5))
    except Exception as e:
        print("MediaPipe tak dapat dimuat, guna Haar cascade sahaja:", e, file=sys.stderr)
    cap = cv2.VideoCapture(str(src))
    times = np.arange(start, end, step)
    xs = []
    for t in times:
        cap.set(cv2.CAP_PROP_POS_MSEC, t * 1000)
        ok, frame = cap.read()
        if not ok:
            xs.append(None); continue
        h, w = frame.shape[:2]
        best = None
        if det:  # MediaPipe dulu (bagus untuk muka dekat/besar)
            img = mp.Image(image_format=mp.ImageFormat.SRGB, data=cv2.cvtColor(frame, cv2.COLOR_BGR2RGB))
            faces = det.detect(img).detections
            if faces:  # muka terbesar = penutur utama
                b = max(faces, key=lambda d: d.bounding_box.width * d.bounding_box.height).bounding_box
                best = (b.origin_x + b.width / 2) / w
        if best is None:  # Haar untuk muka lebih kecil / jauh
            f = haar.detectMultiScale(cv2.cvtColor(frame, cv2.COLOR_BGR2GRAY), 1.1, 5, minSize=(h // 10, h // 10))
            if len(f):
                x, y, fw, fh = max(f, key=lambda r: r[2] * r[3]); best = (x + fw / 2) / w
        xs.append(best)
    cap.release()
    if det:
        det.close()
    found = [x for x in xs if x is not None]
    print(f"muka dikesan dalam {len(found)}/{len(xs)} sampel", file=sys.stderr)
    last = found[0] if found else 0.5  # isi jurang: sebelum muka pertama guna muka pertama, selepas itu kekal posisi lepas
    for i, x in enumerate(xs):
        xs[i] = last = (x if x is not None else last)
    xs = np.array(xs) if xs else np.array([0.5])
    # licin: median (buang lompatan) kemudian purata bergerak ~1.4 s
    k = 11  # ~2.2 s
    pad = np.pad(xs, k // 2, mode="edge")
    xs = np.array([np.median(pad[i:i + k]) for i in range(len(xs))])
    pad = np.pad(xs, k // 2, mode="edge")
    xs = np.convolve(pad, np.ones(k) / k, mode="valid")
    return list(zip((times - start).tolist(), xs.tolist()))


def crop_expr(track, src_w, src_h, max_speed=0.35, aspect=9 / 16):
    """Ungkapan ffmpeg untuk x crop yang ikut muka. Ditulis sebagai jumlah sebutan linear
    x0 + sum(slope_i * clip(t - t_i, 0, dt_i)) supaya tiada sarang if() (ffmpeg ada had kedalaman).
    max_speed: had pan (pecahan lebar sumber sesaat) supaya kamera tak melompat antara orang dalam kerumunan."""
    cw = min(int(src_h * aspect) // 2 * 2, src_w // 2 * 2)
    pts = [(t, min(max(x * src_w - cw / 2, 0), src_w - cw)) for t, x in track]
    # had kelajuan pan
    lim = []
    for t, x in pts:
        if lim:
            t0, x0 = lim[-1]
            d = max_speed * src_w * (t - t0)
            x = min(max(x, x0 - d), x0 + d)
        lim.append((t, x))
    keep = [lim[0]]
    for p in lim[1:]:
        if abs(p[1] - keep[-1][1]) > src_w * 0.02:
            keep.append(p)
    if keep[-1] != lim[-1]:
        keep.append(lim[-1])
    terms = [f"{keep[0][1]:.1f}"]
    for (t0, x0), (t1, x1) in zip(keep, keep[1:]):
        dt = max(t1 - t0, 0.01)
        if abs(x1 - x0) >= 0.5:
            terms.append(f"{(x1 - x0) / dt:+.3f}*clip(t-{t0:.2f},0,{dt:.2f})")
    return cw, "".join(terms)


# ---------------------------------------------------------------- captions (ASS karaoke)
def write_ass(words, path, words_per_line=3, style="yellow", hook=None, dur=None, credit=None, total=None,
              outro=None, outro_secs=2.0, cap_y=None):
    import pysubs2
    subs = pysubs2.SSAFile()
    subs.info["PlayResX"], subs.info["PlayResY"] = str(OUT_W), str(OUT_H)
    hi = pysubs2.Color(255, 230, 0) if style == "yellow" else pysubs2.Color(80, 255, 120)
    subs.styles["Cap"] = pysubs2.SSAStyle(fontname="Anton", fontsize=120, bold=False,
                                          primarycolor=pysubs2.Color(255, 255, 255), outlinecolor=pysubs2.Color(0, 0, 0),
                                          outline=8, shadow=4, alignment=pysubs2.Alignment.MIDDLE_CENTER, marginv=0)
    subs.styles["Hook"] = pysubs2.SSAStyle(fontname="Anton", fontsize=104, bold=False,
                                           primarycolor=pysubs2.Color(0, 0, 0), outlinecolor=pysubs2.Color(255, 255, 255),
                                           borderstyle=3, outline=18, shadow=0, alignment=pysubs2.Alignment.TOP_CENTER,
                                           marginv=HOOK_Y, marginl=70, marginr=70)
    subs.styles["Credit"] = pysubs2.SSAStyle(fontname="Anton", fontsize=50, bold=False,
                                             primarycolor=pysubs2.Color(255, 255, 255), outlinecolor=pysubs2.Color(0, 0, 0),
                                             outline=4, shadow=0, alignment=pysubs2.Alignment.BOTTOM_CENTER, marginv=OUT_H - CREDIT_Y)
    hex_hi = f"&H{hi.b:02X}{hi.g:02X}{hi.r:02X}&"
    # Kumpulan perkataan: maksimum words_per_line, dan pecah pada jeda >= 0.35 s atau hujung ayat,
    # supaya perkataan tak muncul di skrin sebelum ia disebut.
    groups, cur = [], []
    for k, w in enumerate(words):
        if cur and (len(cur) >= words_per_line or w["start"] - cur[-1]["end"] >= 0.35
                    or cur[-1]["word"][-1:] in ".?!,"):
            groups.append(cur); cur = []
        cur.append(w)
    if cur:
        groups.append(cur)
    for gi, grp in enumerate(groups):
        nxt = groups[gi + 1][0]["start"] if gi + 1 < len(groups) else grp[-1]["end"] + 0.4
        for j, w in enumerate(grp):  # satu event setiap perkataan: perkataan aktif berwarna + sedikit besar
            # perkataan aktif kekal sehingga perkataan seterusnya; perkataan terakhir kekal <= 0.4 s selepas habis
            end = grp[j + 1]["start"] if j + 1 < len(grp) else min(nxt, w["end"] + 0.4)
            txt = " ".join((f"{{\\c{hex_hi}\\fscx110\\fscy110}}{g['word'].upper()}{{\\r}}" if k == j else g["word"].upper())
                           for k, g in enumerate(grp))
            subs.append(pysubs2.SSAEvent(start=int(round(w["start"] * 1000)), end=int(round(max(end, w["start"] + 0.05) * 1000)),
                                         text=f"{{\\pos(540,{cap_y(grp[0]['start']) if cap_y else CAP_Y})}}" + txt, style="Cap"))
    if hook:
        subs.append(pysubs2.SSAEvent(start=0, end=int((dur or 3) * 1000), text=hook.replace("\\n", r"\N"), style="Hook"))
    if outro:  # teks penutup (CTA) di tengah skrin pada saat-saat akhir
        subs.styles["Outro"] = pysubs2.SSAStyle(fontname="Anton", fontsize=96, bold=False,
                                                primarycolor=pysubs2.Color(255, 255, 255), outlinecolor=pysubs2.Color(0, 0, 0),
                                                backcolor=pysubs2.Color(0, 0, 0, 90), borderstyle=3, outline=22, shadow=0,
                                                alignment=pysubs2.Alignment.MIDDLE_CENTER, marginl=80, marginr=80)
        t1 = int((total or dur or 3) * 1000)
        subs.append(pysubs2.SSAEvent(start=max(0, t1 - int(outro_secs * 1000)), end=t1,
                                     text=r"{\pos(540,900)}" + outro.replace("\\n", r"\N"), style="Outro"))
    if credit:  # kredit akaun asal, kekal sepanjang klip (kebanyakan brief wajibkan)
        subs.append(pysubs2.SSAEvent(start=0, end=int((total or dur or 3) * 1000), text=credit, style="Credit"))
    subs.save(str(path))


# ---------------------------------------------------------------- hook emas (PNG tipografi, tanpa kotak)
HOOK_LEAD_FONT = ("PlayfairDisplay-Italic[wght].ttf", b"Bold Italic")
HOOK_PUNCH_FONT = ("AbrilFatface-Regular.ttf", None)


def _gold_fill(h, top, bot, width):
    """Gradient emas menegak antara top..bot dengan jalur kilat putih (berkilat)."""
    from PIL import Image, ImageDraw
    stops = [(0.0, (255, 250, 205)), (0.28, (255, 225, 95)), (0.40, (255, 255, 240)), (0.48, (255, 208, 50)),
             (0.78, (232, 150, 10)), (1.0, (165, 92, 0))]
    g = Image.new("RGB", (width, h)); d = ImageDraw.Draw(g)
    for yy in range(h):
        r = min(max((yy - top) / max(bot - top, 1), 0), 1)
        for (a, ca), (b, cb) in zip(stops, stops[1:]):
            if a <= r <= b:
                k = (r - a) / (b - a); col = tuple(int(ca[j] + (cb[j] - ca[j]) * k) for j in range(3)); break
        d.line([(0, yy), (width, yy)], fill=col)
    return g


def hook_png(text, out, width=OUT_W, max_w=700, lead_size=50, punch_max=110):
    """Hook tipografi emas. `text` = 'ayat pembuka | PERKATAAN UTAMA | ayat penutup' (bahagian 2 dan 3 pilihan).
    Pembuka/penutup: Playfair Display Bold Italic (huruf biasa). Utama: Abril Fatface huruf besar, saiz dimuat
    penuh lebar. Isi gradient emas berkilat, outline coklat gelap, glow emas dan bayang; latar lutsinar."""
    from PIL import Image, ImageDraw, ImageFont, ImageFilter
    parts = [p.strip() for p in text.replace("\\N", " ").split("|")]
    if len(parts) == 1:  # tiada '|': ayat terakhir jadi perkataan utama
        t = parts[0]; cut = max(t.rfind(". "), t.rfind("? "), t.rfind(", "))
        parts = [t[:cut + 1], t[cut + 2:]] if cut > 0 else ["", t]
    lead, punch = parts[0], parts[1].upper() if len(parts) > 1 else ""
    tail = parts[2] if len(parts) > 2 else ""

    def font(spec, size):
        f = ImageFont.truetype(str(FONTS / spec[0]), size)
        if spec[1]:
            f.set_variation_by_name(spec[1])
        return f

    def wrap(t, f, mw):
        out, cur = [], ""
        for w in t.split():
            c = (cur + " " + w).strip()
            if f.getlength(c) <= mw or not cur:
                cur = c
            else:
                out.append(cur); cur = w
        return out + ([cur] if cur else [])

    rows = []  # (teks, font, saiz)
    if lead:
        f = font(HOOK_LEAD_FONT, lead_size)
        rows += [(l, f, lead_size) for l in wrap(lead, f, max_w)]
    if punch:  # saiz terbesar yang muat dalam <= 2 baris, imbang
        for size in range(punch_max, 56, -4):
            f = font(HOOK_PUNCH_FONT, size); ls = wrap(punch, f, max_w)
            if len(ls) <= 2 and all(f.getlength(l) <= max_w for l in ls):
                break
        rows += [(l, f, size) for l in ls]
    if tail:
        f = font(HOOK_LEAD_FONT, int(lead_size * 0.85))
        rows += [(l, f, int(lead_size * 0.85)) for l in wrap(tail, f, max_w)]
    pad, H = 60, 0
    lay, prev = [], None
    for t, f, size in rows:
        if prev is not None and f is not prev:
            H += 14  # ruang antara ayat pembuka dan perkataan utama
        prev = f
        x0, y0, x1, y1 = f.getbbox(t)
        lay.append((t, f, size, H, y0, y1)); H += int((y1 - y0) + size * 0.22)
    H += 2 * pad
    img = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    mask = Image.new("L", (width, H), 0); stroke = Image.new("L", (width, H), 0)
    md, sd = ImageDraw.Draw(mask), ImageDraw.Draw(stroke)
    fill = Image.new("RGB", (width, H))
    for t, f, size, y, y0, y1 in lay:
        x = (width - f.getlength(t)) / 2; yy = pad + y - y0
        line_mask = Image.new("L", (width, H), 0); ImageDraw.Draw(line_mask).text((x, yy), t, font=f, fill=255)
        md.text((x, yy), t, font=f, fill=255)
        sd.text((x, yy), t, font=f, fill=255, stroke_width=max(4, size // 16), stroke_fill=255)
        fill.paste(_gold_fill(H, pad + y, pad + y + (y1 - y0), width), (0, 0), line_mask)
    shadow = Image.new("RGBA", (width, H), (0, 0, 0, 0))
    shadow.paste((0, 0, 0, 130), (0, 7), stroke.filter(ImageFilter.GaussianBlur(9)))
    glow = Image.new("RGBA", (width, H), (255, 184, 0, 0))
    glow.putalpha(stroke.filter(ImageFilter.GaussianBlur(20)).point(lambda v: int(v * 0.5)))
    outline = Image.new("RGBA", (width, H), (40, 20, 0, 0)); outline.putalpha(stroke)
    gold = fill.convert("RGBA"); gold.putalpha(mask)
    for layer in (shadow, glow, outline, gold):
        img = Image.alpha_composite(img, layer)
    img.save(out)
    return out


# ---------------------------------------------------------------- cut
def keep_ranges(words, dur, max_gap=0.5, pad=0.2, lead=0.25, tail=0.5, keep_gap=None):
    """Julat masa (relatif klip) yang disimpan: jeda antara perkataan > max_gap dipendekkan kepada 2*pad,
    senyap di awal/akhir dibuang. Pulang [(a, b), ...]."""
    if not words:
        return [(0.0, dur)]
    if keep_gap:  # simpan keep_gap saat dalam setiap jeda (cth. visual B-roll), bukan 2*pad
        pad = keep_gap / 2; max_gap = max(max_gap, keep_gap)
    a = max(0.0, words[0]["start"] - lead)
    rng = []
    for w, nx in zip(words, words[1:]):
        if nx["start"] - w["end"] > max_gap:
            rng.append((a, w["end"] + pad)); a = nx["start"] - pad
    rng.append((a, min(dur, words[-1]["end"] + tail)))
    return [(round(x, 3), round(y, 3)) for x, y in rng if y - x > 0.05]


def remap(words, rng):
    """Tukar masa perkataan dari masa klip asal ke masa selepas jeda dibuang."""
    out, off = [], []
    acc = 0.0
    for x, y in rng:
        off.append((x, y, acc)); acc += y - x
    def f(t):
        for x, y, o in off:
            if t <= y:
                return o + max(0.0, t - x)
        return acc
    for w in words:
        out.append({**w, "start": f(w["start"]), "end": f(w["end"])})
    return out, acc


def zoom_expr(change_pts, z=1.06):
    """Punch-in berselang (1.0 / z) pada setiap titik potong: rasa 2 kamera, tutup jump cut."""
    e = "1"
    for i, t in enumerate(sorted(change_pts)):
        e += f"+{(z - 1) if i % 2 == 0 else -(z - 1)}*gte(t,{t:.3f})"
    return e



# ---------------------------------------------------------------- layout podcast (gaya close-up + split screen)
def speaker_labels(pcm, words, sr=16000):
    """Label setiap perkataan 'A' (penutur utama, paling banyak bercakap) atau 'B' ikut pic suara (pYIN),
    dua kelompok log-f0 (2-means), dilicinkan dengan median tetingkap ~1.2 s. Sesuai bila dua pihak beza pic
    (cth. doktor lelaki vs host perempuan)."""
    import librosa
    f0, _, _ = librosa.pyin(pcm, fmin=70, fmax=400, sr=sr, frame_length=1024, hop_length=160)
    raw = []
    for w in words:
        seg = f0[int(w["start"] * 100):int(w["end"] * 100) + 1]
        seg = seg[~np.isnan(seg)]
        raw.append(float(np.median(seg)) if len(seg) else np.nan)
    v = np.log(np.array([x for x in raw if not np.isnan(x)]) if any(not np.isnan(x) for x in raw) else np.array([np.log(120)]))
    lo, hi = np.percentile(v, 20), np.percentile(v, 80)
    for _ in range(20):
        thr = (lo + hi) / 2
        a, b = v[v < thr], v[v >= thr]
        if len(a) == 0 or len(b) == 0:
            break
        lo, hi = a.mean(), b.mean()
    thr = (lo + hi) / 2
    sm = []
    for i, w in enumerate(words):  # median log-f0 perkataan sekitar +-0.6 s
        win = [np.log(raw[j]) for j in range(len(words))
               if abs(words[j]["start"] - w["start"]) <= 0.6 and not np.isnan(raw[j])]
        sm.append(np.median(win) >= thr if win else None)
    for i in range(len(sm)):  # tiada pic: ikut perkataan sebelumnya
        if sm[i] is None:
            sm[i] = sm[i - 1] if i else False
    dur_hi = sum(w["end"] - w["start"] for w, h in zip(words, sm) if h)
    dur_lo = sum(w["end"] - w["start"] for w, h in zip(words, sm) if not h)
    main_hi = dur_hi > dur_lo
    return ["A" if h == main_hi else "B" for h in sm]


_SPK_CACHE = {}


def speaker_labels_ref(src, words, start, pcm, ref, sr=16000):
    """Label 'A'/'B' setiap perkataan dengan model suara (MFCC + GMM) yang dilatih pada julat sumber yang
    diketahui siapa bercakap, cth. ref = {"A": [(362, 379)], "B": [(726.7, 745)]}. Lebih tepat daripada pic
    (penutur yang tiru suara watak dalam cerita tak tersalah label)."""
    import librosa
    from sklearn.mixture import GaussianMixture

    def feats(y):
        return librosa.feature.mfcc(y=y, sr=sr, n_mfcc=20, hop_length=160, n_fft=400)[1:].T

    key = (str(src), repr(ref))
    if key not in _SPK_CACHE:
        def grab(a, b):
            return np.frombuffer(subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{a:.3f}", "-t", f"{b - a:.3f}", "-i", str(src),
                                                 "-vn", "-ac", "1", "-ar", str(sr), "-f", "f32le", "-"],
                                                check=True, capture_output=True).stdout, dtype=np.float32)
        F = {k: np.vstack([feats(grab(a, b)) for a, b in rs]) for k, rs in ref.items()}
        allf = np.vstack(list(F.values())); mu, sd = allf.mean(0), allf.std(0) + 1e-6
        gm = {k: GaussianMixture(16, covariance_type="diag", random_state=0).fit((X - mu) / sd) for k, X in F.items()}
        _SPK_CACHE[key] = (mu, sd, gm)
    mu, sd, gm = _SPK_CACHE[key]
    X = (feats(pcm) - mu) / sd
    diff = gm["A"].score_samples(X) - gm["B"].score_samples(X)
    return ["A" if (diff[int(w["start"] * 100):int(w["end"] * 100) + 1].mean() if int(w["end"] * 100) + 1 > int(w["start"] * 100) else 1) > 0
            else "B" for w in words]


def plan_shots(words, labels, total, min_shot=1.2, mono_full=5.0, mono_split=3.0, blip=0.7):
    """Senarai (t0, t1, jenis): 'full' = close-up penuh A; 'sA' = split A atas, B bawah (B mendengar);
    'sB' = split B atas (B bercakap), A bawah. Sampukan B pendek (< blip s, cth. "okay") tak tukar shot.
    Bahagian A diselang full ~5 s / sA ~3 s (dipotong pada hujung perkataan) supaya ada gerak."""
    if not words:
        return [(0.0, total, "full")]
    runs = []
    for w, l in zip(words, labels):
        if runs and runs[-1][2] == l:
            runs[-1][1] = w["end"]
        else:
            runs.append([w["start"], w["end"], l])
    for r in runs:  # sampukan pendek dianggap A
        if r[2] == "B" and r[1] - r[0] < blip:
            r[2] = "A"
    m = []
    for r in runs:
        if m and m[-1][2] == r[2]:
            m[-1][1] = r[1]
        else:
            m.append(list(r))
    bounds = [0.0] + [(r[1] + n[0]) / 2 for r, n in zip(m, m[1:])] + [total]
    ends = [w["end"] for w in words]
    shots, kind = [], "full"
    for r, a, b in zip(m, bounds, bounds[1:]):
        if r[2] == "B":
            shots.append([a, b, "sB"]); kind = "full"; continue
        t = a
        while t < b:
            tgt = t + (mono_full if kind == "full" else mono_split)
            if tgt >= b - min_shot:
                shots.append([t, b, kind]); break
            cut = min((e for e in ends if t + min_shot < e < b - min_shot), key=lambda e: abs(e - tgt), default=tgt)
            shots.append([t, cut, kind]); t = cut
            kind = "sA" if kind == "full" else "full"
    merged = []
    for sh in shots:  # gabung shot sama jenis / terlalu pendek
        if merged and (sh[2] == merged[-1][2] or sh[1] - sh[0] < min_shot):
            merged[-1][1] = sh[1]
        elif merged and merged[-1][1] - merged[-1][0] < min_shot and len(merged) == 1:
            merged[-1] = [merged[-1][0], sh[1], sh[2]]  # shot pertama terlalu pendek: ikut shot seterusnya
        else:
            merged.append(sh)
    if merged[0][2] == "sA":  # buka dengan close-up (hook di atas)
        merged[0][2] = "full"
    return [tuple(x) for x in merged]


def podcast_crops(src_w, src_h, a_xy, b_xy, panel_h=0.6, panel_h_b=None):
    """Kotak crop (w, h, x, y) untuk close-up penuh A (9:16) dan panel split 9:8 untuk A dan B."""
    def box(cx, cy, h, aspect, face_at):
        h = int(min(h, src_h)) // 2 * 2
        w = int(min(h * aspect, src_w)) // 2 * 2
        x = int(min(max(cx - w / 2, 0), src_w - w))
        y = int(min(max(cy - face_at * h, 0), src_h - h))
        return w, h, x, y
    full = box(a_xy[0], a_xy[1], src_h * 0.95, 9 / 16, 0.30)
    pa = box(a_xy[0], a_xy[1], src_h * panel_h, 9 / 8, 0.33)
    pb = box(b_xy[0], b_xy[1], src_h * (panel_h_b or panel_h), 9 / 8, 0.33)
    return full, pa, pb


def cut_one(src, start, end, out, reframe=True, captions=True, hook=None, wpl=3, style="yellow", hook_secs=3.0,
            align=True, tighten=True, zoom=True, keep_gap=None, skip=(), fit=0.8, credit=None,
            outro=None, outro_secs=2.0, focus_x=None, podcast=None):
    src_w, src_h, fps, _ = probe(src)
    dur = end - start
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    words = load_words(src, start, end) if (captions or tighten or podcast) else []
    pcm = None
    if words and (align or podcast):
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
                              "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
    if words and align:  # jajarkan semula masa perkataan pada audio klip (forced alignment)
        from align import align_words
        words = align_words(np.frombuffer(pcm, dtype=np.float32), words)
    skip_rel = [(a - start, b - start) for a, b in skip]
    if skip_rel:  # buang perkataan dalam julat skip
        words = [w for w in words if not any(a <= (w["start"] + w["end"]) / 2 <= b for a, b in skip_rel)]
    rng = keep_ranges(words, dur, keep_gap=keep_gap) if tighten else [(0.0, dur)]
    for a, b in skip_rel:  # tolak julat skip daripada julat simpan
        nr = []
        for x, y in rng:
            if b <= x or a >= y:
                nr.append((x, y))
            else:
                if a > x: nr.append((x, a))
                if b < y: nr.append((b, y))
        rng = nr
    words_new, new_dur = remap(words, rng)
    shots = None
    if podcast and podcast.get("fixed"):  # split tetap: host (B) atas, tetamu (A) bawah, tiada tukar shot
        shots = [(0.0, new_dur, "sB")]
    elif podcast:
        y = np.frombuffer(pcm, dtype=np.float32)
        labels = ((speaker_labels_ref(src, words, start, y, podcast["ref"]) if podcast.get("ref")
                   else speaker_labels(y, words)) if words else [])
        shots = plan_shots(words_new, labels, new_dur)
        print("shot:", " ".join(f"{k}@{a:.1f}" for a, b, k in shots), file=sys.stderr)
    print(f"tempoh: {dur:.1f}s -> {new_dur:.1f}s ({len(rng) - 1} jeda dibuang)", file=sys.stderr)
    vf, af = [], []
    # fit: nisbah lebar/tinggi kawasan yang diambil dari video sumber. 9/16 = penuh skrin (paling zoom);
    # 0.8 (4:5) = lebih luas, ruang atas/bawah diisi latar kabur daripada video yang sama.
    fit = max(fit, 9 / 16)
    if podcast:
        reframe = False; zoom = False
    if reframe and src_w / src_h > fit + 0.01:
        track = [(0.0, focus_x), (end - start, focus_x)] if focus_x is not None else face_track(src, start, end)
        cw, expr = crop_expr(track, src_w, src_h, aspect=fit)
        vf.append(f"crop={cw}:{src_h}:'{expr}':0")
    if rng != [(0.0, dur)]:
        sel = "+".join(f"between(t,{x:.3f},{y:.3f})" for x, y in rng)
        vf.append(f"select='{sel}',setpts=N/FRAME_RATE/TB")
        af.append(f"aselect='{sel}',asetpts=N/SR/TB")
    if podcast:
        (fw, fh, fx, fy), (aw, ah, ax, ay), (bw, bh, bx, by) = podcast_crops(
            src_w, src_h, podcast["a"], podcast["b"], podcast.get("panel_h", 0.6), podcast.get("panel_h_b"))
        hh = OUT_H // 2
        g = (f"split=3[s1][s2][s3];[s1]crop={fw}:{fh}:{fx}:{fy},scale={OUT_W}:{OUT_H}[full];"
             f"[s2]crop={aw}:{ah}:{ax}:{ay},scale={OUT_W}:{hh},split[pa1][pa2];"
             f"[s3]crop={bw}:{bh}:{bx}:{by},scale={OUT_W}:{hh},split[pb1][pb2];"
             f"[pa1][pb1]vstack[sA];[pb2][pa2]vstack[sB];[full]")
        for i, kind in enumerate(("sA", "sB")):
            en = "+".join(f"between(t,{a:.3f},{b - 0.001:.3f})" for a, b, k in shots if k == kind)
            # label yang tak diguna mesti dibuang (nullsink) supaya graf ffmpeg sah
            g = (g + f"[{kind}]overlay=enable='{en}'[o{i}];[o{i}]") if en else \
                g.replace(f"vstack[{kind}];", f"vstack,nullsink;")
        g += "setsar=1"
        vf.append(g)
    elif fit > 9 / 16 + 0.01:
        vf.append(f"split[a][b];[a]scale={OUT_W // 4}:{OUT_H // 4}:force_original_aspect_ratio=increase,crop={OUT_W // 4}:{OUT_H // 4},"
                  f"gblur=sigma=10,eq=brightness=-0.12,scale={OUT_W}:{OUT_H}[bg];[b]scale={OUT_W}:-2[fg];"
                  f"[bg][fg]overlay=(W-w)/2:min((H-h)/2+{VIDEO_SHIFT}\\,H-h),setsar=1")
    else:
        vf.append(f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=decrease,pad={OUT_W}:{OUT_H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
    if zoom:
        pts, acc, last = [], 0.0, 0.0
        for x, y in rng[:-1]:  # setiap potongan jeda
            acc += y - x; pts.append(acc); last = acc
        for w, nx in zip(words_new, words_new[1:]):  # segmen panjang: punch-in pada hujung ayat / jeda kecil
            if nx["start"] - last > 5 and (w["word"][-1:] in ".?!," or nx["start"] - w["end"] > 0.2):
                pts.append(nx["start"]); last = nx["start"]
        pts = sorted(p for p in pts if 0.5 < p < new_dur - 0.5)
        if pts:
            ze = zoom_expr(pts)
            vf.append(f"scale=w='trunc({OUT_W}*({ze})/2)*2':h='trunc({OUT_H}*({ze})/2)*2':eval=frame,crop={OUT_W}:{OUT_H}")
    af.append("loudnorm=I=-14:TP=-1.5:LRA=11")
    with tempfile.TemporaryDirectory() as td:
        if (captions and words_new) or hook or credit or outro:
            cy = None
            if shots:  # sari kata di sambungan split (tengah), atau bawah dada pada close-up
                def cy(t):
                    for a, b, k in shots:
                        if a <= t < b:
                            return OUT_H // 2 if k != "full" else 1200
                    return 1200
            write_ass(words_new if captions else [], Path(td) / "cap.ass", wpl, style, hook,
                      new_dur if hook_secs <= 0 else min(hook_secs, new_dur), credit, new_dur, outro, outro_secs, cy)
            for ttf in FONTS.glob("*.ttf"):
                shutil.copy(ttf, td)
            # laluan relatif (ffmpeg jalan dalam td): elak masalah "C:" dalam filter di Windows
            vf.append("subtitles=cap.ass:fontsdir=.")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-t", f"{dur:.3f}", "-i", Path(src).resolve(),
             "-vf", ",".join(vf), "-af", ",".join(af), "-r", min(round(fps), 60),
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", out.resolve()], cwd=td)
    print(out)


def cmd_cut(a):
    cut_one(a.input, a.start, a.end, a.out, not a.no_reframe, not a.no_captions, a.hook, a.words_per_line, a.style,
            align=not a.no_align, tighten=not a.no_tighten, zoom=not a.no_zoom, fit=parse_fit(a.fit),
            hook_secs=a.hook_secs, credit=a.credit, outro=a.outro, outro_secs=a.outro_secs, focus_x=a.focus_x,
            podcast=parse_podcast(a))


def cmd_batch(a):
    with open(a.csv) as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            name = row.get("name") or f"klip{i:02}"
            cut_one(a.input, float(row["start"]), float(row["end"]), Path(a.out) / f"{name}.mp4",
                    not a.no_reframe, not a.no_captions, row.get("hook") or None, a.words_per_line, a.style,
                    align=not a.no_align, tighten=not a.no_tighten, zoom=not a.no_zoom,
                    keep_gap=float(row["gap"]) if row.get("gap") else None, fit=parse_fit(a.fit),
                    hook_secs=a.hook_secs, credit=a.credit, outro=row.get("outro") or a.outro, outro_secs=a.outro_secs,
                    focus_x=float(row["focus"]) if row.get("focus") else a.focus_x, podcast=parse_podcast(a),
                    skip=[tuple(map(float, r.split("-"))) for r in (row.get("skip") or "").split(";") if r.strip()])


def parse_podcast(a):
    if not getattr(a, "podcast", None):
        return None
    pa, pb = a.podcast.split(";")
    return {"a": tuple(map(float, pa.split(","))), "b": tuple(map(float, pb.split(","))),
            "panel_h": a.panel_h, "panel_h_b": a.panel_h_b, "fixed": a.split_fixed,
            "ref": {k: [tuple(map(float, r.split("-"))) for r in v.split(",")]
                    for k, v in (x.split(":") for x in a.speaker_ref.split(";"))} if a.speaker_ref else None}


def parse_fit(v):
    a, b = v.split(":")
    return float(a) / float(b)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fetch"); f.add_argument("url"); f.add_argument("-o", "--out", default="work"); f.set_defaults(fn=cmd_fetch)
    t = sp.add_parser("transcribe"); t.add_argument("input"); t.add_argument("--model", default="large-v3-turbo",
        help="small/medium/large-v3-turbo (turbo: terbaik untuk campuran BM-English)")
    t.add_argument("--lang", default=None, help="ms, en, id ... (kosong = auto)"); t.set_defaults(fn=cmd_transcribe)
    r = sp.add_parser("retranscribe", help="transkrip semula julat clips.csv (multibahasa, lebih tepat)")
    r.add_argument("input"); r.add_argument("csv"); r.add_argument("--model", default="large-v3-turbo")
    r.add_argument("--prompt", default=None, help="nama/istilah untuk bantu ejaan (cth. nama brand)")
    r.set_defaults(fn=cmd_retranscribe)
    for name, fn in (("cut", cmd_cut), ("batch", cmd_batch)):
        c = sp.add_parser(name); c.add_argument("input")
        if name == "cut":
            c.add_argument("--start", type=float, required=True); c.add_argument("--end", type=float, required=True)
            c.add_argument("-o", "--out", default="clips/klip.mp4"); c.add_argument("--hook")
        else:
            c.add_argument("csv", help="lajur: start,end[,hook][,name][,gap: saat disimpan dalam setiap jeda][,skip: julat sumber dibuang, cth. 345.9-351.7;400-402]"); c.add_argument("-o", "--out", default="clips")
        c.add_argument("--no-reframe", action="store_true"); c.add_argument("--no-captions", action="store_true")
        c.add_argument("--no-align", action="store_true", help="guna masa Whisper mentah (kurang tepat)")
        c.add_argument("--no-tighten", action="store_true", help="jangan buang jeda > 0.45 s")
        c.add_argument("--no-zoom", action="store_true", help="tiada punch-in zoom")
        c.add_argument("--fit", default="4:5", help="kawasan diambil dari sumber: 4:5 (lebih luas + latar kabur, lalai), 1:1, 9:16 (penuh/zoom)")
        c.add_argument("--words-per-line", type=int, default=3); c.add_argument("--style", default="yellow", choices=["yellow", "green"])
        c.add_argument("--hook-secs", type=float, default=3.0, help="berapa saat hook di skrin (0 = sepanjang klip)")
        c.add_argument("--outro", help="teks CTA penutup di tengah skrin pada saat akhir (lajur CSV 'outro' mengatasi ini)")
        c.add_argument("--outro-secs", type=float, default=2.0, help="berapa saat teks penutup dipapar")
        c.add_argument("--focus-x", type=float, help="crop tetap pada pusat-x ini (0..1), ganti face tracking; cth. 0.88 untuk orang di kanan wide shot (lajur CSV 'focus')")
        c.add_argument("--podcast", help="layout podcast: 'AX,AY;BX,BY' = pusat muka penutur utama A dan pihak lain B "
                       "(piksel sumber). Close-up penuh A, split atas-bawah bila B bercakap, tukar ikut pic suara")
        c.add_argument("--split-fixed", action="store_true", help="layout podcast: split tetap sepanjang klip "
                       "(B/host atas, A/tetamu bawah), tanpa tukar shot. Pilihan lalai pengguna")
        c.add_argument("--speaker-ref", help="contoh suara untuk kesan siapa bercakap: 'A:362-379,403-427;B:726.7-745' "
                       "(saat sumber; A = penutur utama). Tanpa ini guna pic suara")
        c.add_argument("--panel-h", type=float, default=0.6, help="tinggi crop panel split (pecahan tinggi sumber)")
        c.add_argument("--panel-h-b", type=float, default=None, help="tinggi crop panel B (lalai = --panel-h)")
        c.add_argument("--credit", help="teks kredit akaun asal di bawah skrin, kekal sepanjang klip (cth. 'FULL VLOG: YOUTUBE @NAMA')")
        c.set_defaults(fn=fn)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
