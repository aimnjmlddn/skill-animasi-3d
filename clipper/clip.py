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
              outro=None, outro_secs=2.0):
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
                                         text=f"{{\\pos(540,{CAP_Y})}}" + txt, style="Cap"))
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


def cut_one(src, start, end, out, reframe=True, captions=True, hook=None, wpl=3, style="yellow", hook_secs=3.0,
            align=True, tighten=True, zoom=True, keep_gap=None, skip=(), fit=0.8, credit=None,
            outro=None, outro_secs=2.0, focus_x=None):
    src_w, src_h, fps, _ = probe(src)
    dur = end - start
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    words = load_words(src, start, end) if (captions or tighten) else []
    if words and align:  # jajarkan semula masa perkataan pada audio klip (forced alignment)
        from align import align_words
        pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
                              "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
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
    print(f"tempoh: {dur:.1f}s -> {new_dur:.1f}s ({len(rng) - 1} jeda dibuang)", file=sys.stderr)
    vf, af = [], []
    # fit: nisbah lebar/tinggi kawasan yang diambil dari video sumber. 9/16 = penuh skrin (paling zoom);
    # 0.8 (4:5) = lebih luas, ruang atas/bawah diisi latar kabur daripada video yang sama.
    fit = max(fit, 9 / 16)
    if reframe and src_w / src_h > fit + 0.01:
        track = [(0.0, focus_x), (end - start, focus_x)] if focus_x is not None else face_track(src, start, end)
        cw, expr = crop_expr(track, src_w, src_h, aspect=fit)
        vf.append(f"crop={cw}:{src_h}:'{expr}':0")
    if rng != [(0.0, dur)]:
        sel = "+".join(f"between(t,{x:.3f},{y:.3f})" for x, y in rng)
        vf.append(f"select='{sel}',setpts=N/FRAME_RATE/TB")
        af.append(f"aselect='{sel}',asetpts=N/SR/TB")
    if fit > 9 / 16 + 0.01:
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
            write_ass(words_new if captions else [], Path(td) / "cap.ass", wpl, style, hook,
                      new_dur if hook_secs <= 0 else min(hook_secs, new_dur), credit, new_dur, outro, outro_secs)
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
            hook_secs=a.hook_secs, credit=a.credit, outro=a.outro, outro_secs=a.outro_secs, focus_x=a.focus_x)


def cmd_batch(a):
    with open(a.csv) as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            name = row.get("name") or f"klip{i:02}"
            cut_one(a.input, float(row["start"]), float(row["end"]), Path(a.out) / f"{name}.mp4",
                    not a.no_reframe, not a.no_captions, row.get("hook") or None, a.words_per_line, a.style,
                    align=not a.no_align, tighten=not a.no_tighten, zoom=not a.no_zoom,
                    keep_gap=float(row["gap"]) if row.get("gap") else None, fit=parse_fit(a.fit),
                    hook_secs=a.hook_secs, credit=a.credit, outro=row.get("outro") or a.outro, outro_secs=a.outro_secs,
                    focus_x=float(row["focus"]) if row.get("focus") else a.focus_x,
                    skip=[tuple(map(float, r.split("-"))) for r in (row.get("skip") or "").split(";") if r.strip()])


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
        c.add_argument("--credit", help="teks kredit akaun asal di bawah skrin, kekal sepanjang klip (cth. 'FULL VLOG: YOUTUBE @NAMA')")
        c.set_defaults(fn=fn)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
