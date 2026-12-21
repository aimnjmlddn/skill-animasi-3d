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


def load_words(src, start, end):
    js = Path(src).with_suffix(".json")
    if not js.exists():
        sys.exit(f"Tiada {js}. Jalankan dulu: python clip.py transcribe {src}")
    words = []
    for s in json.loads(js.read_text())["segments"]:
        for w in s["words"]:
            if w["end"] > start and w["start"] < end and w["word"]:
                words.append({"start": max(w["start"], start) - start, "end": min(w["end"], end) - start, "word": w["word"]})
    return words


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
    k = 7
    pad = np.pad(xs, k // 2, mode="edge")
    xs = np.array([np.median(pad[i:i + k]) for i in range(len(xs))])
    pad = np.pad(xs, k // 2, mode="edge")
    xs = np.convolve(pad, np.ones(k) / k, mode="valid")
    return list(zip((times - start).tolist(), xs.tolist()))


def crop_expr(track, src_w, src_h):
    """Ungkapan ffmpeg untuk x crop yang ikut muka (interpolasi linear antara titik)."""
    cw = int(src_h * 9 / 16) // 2 * 2
    pts = [(t, min(max(x * src_w - cw / 2, 0), src_w - cw)) for t, x in track]
    # Kurangkan titik: simpan bila beza > 1% lebar
    keep = [pts[0]]
    for p in pts[1:]:
        if abs(p[1] - keep[-1][1]) > src_w * 0.01:
            keep.append(p)
    if keep[-1] != pts[-1]:
        keep.append(pts[-1])
    expr = f"{keep[-1][1]:.0f}"
    for (t0, x0), (t1, x1) in reversed(list(zip(keep, keep[1:]))):
        seg = f"{x0:.0f}+({x1:.0f}-{x0:.0f})*(t-{t0:.2f})/{max(t1 - t0, 0.01):.2f}"
        expr = f"if(lt(t,{t1:.2f}),{seg},{expr})"
    expr = f"if(lt(t,{keep[0][0]:.2f}),{keep[0][1]:.0f},{expr})"
    return cw, expr


# ---------------------------------------------------------------- captions (ASS karaoke)
def write_ass(words, path, words_per_line=3, style="yellow", hook=None, dur=None):
    import pysubs2
    subs = pysubs2.SSAFile()
    subs.info["PlayResX"], subs.info["PlayResY"] = str(OUT_W), str(OUT_H)
    hi = pysubs2.Color(255, 230, 0) if style == "yellow" else pysubs2.Color(80, 255, 120)
    subs.styles["Cap"] = pysubs2.SSAStyle(fontname="Anton", fontsize=120, bold=False,
                                          primarycolor=pysubs2.Color(255, 255, 255), outlinecolor=pysubs2.Color(0, 0, 0),
                                          outline=8, shadow=4, alignment=pysubs2.Alignment.MIDDLE_CENTER, marginv=0)
    subs.styles["Hook"] = pysubs2.SSAStyle(fontname="Anton", fontsize=80, bold=False,
                                           primarycolor=pysubs2.Color(0, 0, 0), outlinecolor=pysubs2.Color(255, 255, 255),
                                           borderstyle=3, outline=18, shadow=0, alignment=pysubs2.Alignment.TOP_CENTER,
                                           marginv=230, marginl=80, marginr=80)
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
                                         text=r"{\pos(540,1340)}" + txt, style="Cap"))
    if hook:
        subs.append(pysubs2.SSAEvent(start=0, end=int((dur or 3) * 1000), text=hook.replace("\\n", r"\N"), style="Hook"))
    subs.save(str(path))


# ---------------------------------------------------------------- cut
def cut_one(src, start, end, out, reframe=True, captions=True, hook=None, wpl=3, style="yellow", hook_secs=3.0, align=True):
    src_w, src_h, fps, _ = probe(src)
    dur = end - start
    out = Path(out); out.parent.mkdir(parents=True, exist_ok=True)
    vf = []
    if reframe and src_w / src_h > 9 / 16 + 0.01:
        cw, expr = crop_expr(face_track(src, start, end), src_w, src_h)
        vf.append(f"crop={cw}:{src_h}:'{expr}':0")
    vf.append(f"scale={OUT_W}:{OUT_H}:force_original_aspect_ratio=decrease,pad={OUT_W}:{OUT_H}:(ow-iw)/2:(oh-ih)/2:black,setsar=1")
    with tempfile.TemporaryDirectory() as td:
        if captions or hook:
            ass = Path(td) / "cap.ass"
            words = load_words(src, start, end) if captions else []
            if words and align:  # jajarkan semula masa perkataan pada audio klip (forced alignment)
                from align import align_words
                pcm = subprocess.run(["ffmpeg", "-v", "error", "-ss", f"{start:.3f}", "-i", str(src), "-t", f"{dur:.3f}",
                                      "-vn", "-ac", "1", "-ar", "16000", "-f", "f32le", "-"], check=True, capture_output=True).stdout
                words = align_words(np.frombuffer(pcm, dtype=np.float32), words)
            write_ass(words, ass, wpl, style, hook, min(hook_secs, dur))
            for ttf in FONTS.glob("*.ttf"):
                shutil.copy(ttf, td)
            # laluan relatif (ffmpeg jalan dalam td): elak masalah "C:" dalam filter di Windows
            vf.append("subtitles=cap.ass:fontsdir=.")
        run(["ffmpeg", "-y", "-v", "error", "-ss", f"{start:.3f}", "-i", Path(src).resolve(), "-t", f"{dur:.3f}",
             "-vf", ",".join(vf), "-af", "loudnorm=I=-14:TP=-1.5:LRA=11", "-r", min(round(fps), 60),
             "-c:v", "libx264", "-preset", "medium", "-crf", "20", "-pix_fmt", "yuv420p",
             "-c:a", "aac", "-b:a", "160k", "-ar", "48000", "-movflags", "+faststart", out.resolve()], cwd=td)
    print(out)


def cmd_cut(a):
    cut_one(a.input, a.start, a.end, a.out, not a.no_reframe, not a.no_captions, a.hook, a.words_per_line, a.style,
            align=not a.no_align)


def cmd_batch(a):
    with open(a.csv) as f:
        for i, row in enumerate(csv.DictReader(f), 1):
            name = row.get("name") or f"klip{i:02}"
            cut_one(a.input, float(row["start"]), float(row["end"]), Path(a.out) / f"{name}.mp4",
                    not a.no_reframe, not a.no_captions, row.get("hook") or None, a.words_per_line, a.style,
                    align=not a.no_align)


def main():
    p = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sp = p.add_subparsers(dest="cmd", required=True)
    f = sp.add_parser("fetch"); f.add_argument("url"); f.add_argument("-o", "--out", default="work"); f.set_defaults(fn=cmd_fetch)
    t = sp.add_parser("transcribe"); t.add_argument("input"); t.add_argument("--model", default="small",
        help="tiny/base/small/medium/large-v3 (lebih besar = lebih tepat, lebih lambat)")
    t.add_argument("--lang", default=None, help="ms, en, id ... (kosong = auto)"); t.set_defaults(fn=cmd_transcribe)
    for name, fn in (("cut", cmd_cut), ("batch", cmd_batch)):
        c = sp.add_parser(name); c.add_argument("input")
        if name == "cut":
            c.add_argument("--start", type=float, required=True); c.add_argument("--end", type=float, required=True)
            c.add_argument("-o", "--out", default="clips/klip.mp4"); c.add_argument("--hook")
        else:
            c.add_argument("csv", help="lajur: start,end[,hook][,name]"); c.add_argument("-o", "--out", default="clips")
        c.add_argument("--no-reframe", action="store_true"); c.add_argument("--no-captions", action="store_true")
        c.add_argument("--no-align", action="store_true", help="guna masa Whisper mentah (kurang tepat)")
        c.add_argument("--words-per-line", type=int, default=3); c.add_argument("--style", default="yellow", choices=["yellow", "green"])
        c.set_defaults(fn=fn)
    a = p.parse_args(); a.fn(a)


if __name__ == "__main__":
    main()
