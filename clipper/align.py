"""align.py - forced alignment: betulkan masa setiap perkataan Whisper supaya caption tally dengan suara.

Whisper selalu salah letak masa perkataan di sekitar jeda (perkataan selepas jeda diberi masa terlalu awal).
Di sini teks Whisper dijajarkan semula pada audio dengan model CTC MMS (wav2vec2, 1100+ bahasa termasuk BM/EN/ID),
format ONNX (onnxruntime, tanpa torch). Ketepatan ~20 ms.
"""
import os, re, sys
from pathlib import Path
import numpy as np

SR = 16000
MODEL_URL = "https://huggingface.co/deskpai/ctc_forced_aligner/resolve/main/04ac86b67129634da93aea76e0147ef3.onnx"
MODEL_PATH = Path(os.environ.get("CLIPPER_ALIGN_MODEL", Path.home() / ".cache" / "clipper" / "mms_fa.onnx"))
VOCAB = {'<blank>': 0, '<pad>': 1, '</s>': 2, '<unk>': 3, 'a': 4, 'i': 5, 'e': 6, 'n': 7, 'o': 8, 'u': 9, 't': 10,
         's': 11, 'r': 12, 'm': 13, 'k': 14, 'l': 15, 'd': 16, 'g': 17, 'h': 18, 'y': 19, 'b': 20, 'p': 21,
         'w': 22, 'c': 23, 'v': 24, 'j': 25, 'z': 26, 'f': 27, "'": 28, 'q': 29, 'x': 30}
STAR = 31  # token "apa-apa bunyi" antara perkataan (bunyi bising, perkataan yang Whisper terlepas)
_session = None


def _model():
    global _session
    if _session is None:
        import onnxruntime as ort
        if not MODEL_PATH.exists():
            import urllib.request
            MODEL_PATH.parent.mkdir(parents=True, exist_ok=True)
            print(f"muat turun model alignment (1.2 GB, sekali sahaja) -> {MODEL_PATH}", file=sys.stderr)
            tmp = MODEL_PATH.with_suffix(".part")
            urllib.request.urlretrieve(MODEL_URL, tmp)
            tmp.rename(MODEL_PATH)
        _session = ort.InferenceSession(str(MODEL_PATH), providers=["CPUExecutionProvider"])
    return _session


def _emissions(audio, win=30, ctx=2):
    """Log-probabiliti per bingkai 20 ms, tetingkap 30 s dengan konteks 2 s di kiri/kanan."""
    sess = _model()
    out, W, C = [], win * SR, ctx * SR
    padded = np.pad(audio, (C, C + W))
    for s in range(0, len(audio), W):
        chunk = padded[s:s + W + 2 * C][None].astype(np.float32)
        chunk = (chunk - chunk.mean()) / (chunk.std() + 1e-7)
        lg = sess.run(["logits"], {"input_values": chunk})[0][0]
        fps = lg.shape[0] / (chunk.shape[1] / SR)
        a, n = int(round(ctx * fps)), int(round(min(W, len(audio) - s) / SR * fps))
        out.append(lg[a:a + n])
    lg = np.concatenate(out).astype(np.float64)
    lg -= lg.max(1, keepdims=True)
    lp = lg - np.log(np.exp(lg).sum(1, keepdims=True))
    lp = np.concatenate([lp, np.zeros((len(lp), 1))], 1)  # lajur <star>: log(1)
    return lp, len(audio) / SR / len(lp)


def _norm(word):
    from unidecode import unidecode
    w = unidecode(word).lower().replace("’", "'")
    return re.sub(r"[^a-z']", "", w)


def _viterbi(lp, tokens):
    """CTC forced alignment (Viterbi). Pulang indeks keadaan bagi setiap bingkai."""
    T = len(lp)
    S = 2 * len(tokens) + 1
    lab = np.zeros(S, dtype=int); lab[1::2] = tokens  # blank di indeks genap
    can_skip = np.zeros(S, bool)
    can_skip[3::2] = np.array(tokens[1:]) != np.array(tokens[:-1])
    NEG = -1e18
    dp = np.full(S, NEG); dp[0] = lp[0, 0]; dp[1] = lp[0, lab[1]]
    bp = np.zeros((T, S), dtype=np.int8)
    for t in range(1, T):
        stay = dp
        prev1 = np.concatenate([[NEG], dp[:-1]])
        prev2 = np.where(can_skip, np.concatenate([[NEG, NEG], dp[:-2]]), NEG)
        cand = np.stack([stay, prev1, prev2])
        k = cand.argmax(0)
        dp = cand[k, np.arange(S)] + lp[t, lab]
        bp[t] = k
    s = S - 1 if dp[S - 1] >= dp[S - 2] else S - 2
    path = np.empty(T, dtype=int)
    for t in range(T - 1, -1, -1):
        path[t] = s
        s -= int(bp[t, s])
    return path


def _align_chunk(audio, words):
    """audio: float32 16 kHz (mula pada masa 0 klip). words: [{start,end,word}] (masa relatif klip).
    Pulang senarai baharu dengan start/end dijajarkan. Perkataan tanpa huruf (cth. nombor) kekal masa Whisper,
    diapit jiran."""
    if not words or len(audio) < SR // 2:
        return words
    lp, stride = _emissions(audio)
    toks, owner = [], []  # <star> antara setiap perkataan dan di hujung (bukan di awal: ia "makan" permulaan perkataan pertama)
    for i, w in enumerate(words):
        n = _norm(w["word"])
        if not n:
            continue
        for ch in n:
            toks.append(VOCAB[ch]); owner.append(i)
        toks.append(STAR); owner.append(-1)
    if len(toks) * 2 + 1 > len(lp) * 2:
        return words  # audio terlalu pendek untuk teks (tak sepatutnya berlaku)
    path = _viterbi(lp, toks)
    first, last = {}, {}
    for t, s in enumerate(path):
        if s % 2 == 1:  # keadaan token (bukan blank)
            i = owner[(s - 1) // 2]
            if i >= 0:
                first.setdefault(i, t); last[i] = t
    out = [dict(w) for w in words]
    for i in first:
        out[i]["start"] = round(first[i] * stride, 3)
        out[i]["end"] = round((last[i] + 1) * stride, 3)
    # perkataan tak dijajar (nombor/simbol): kekal, tapi jangan bertindih dengan jiran
    for i, w in enumerate(out):
        if i not in first:
            lo = out[i - 1]["end"] if i else 0.0
            hi = out[i + 1]["start"] if i + 1 < len(out) else w["end"]
            w["start"] = min(max(w["start"], lo), hi)
            w["end"] = max(min(w["end"], hi), w["start"])
    return out


def align_words(audio, words, gap=1.0, pad=0.4):
    """Jajarkan per ketulan ucapan (dipecah pada jeda Whisper > gap s), setiap ketulan hanya dalam tetingkap audionya
    sendiri (+pad). Elak perkataan 'meleret' merentasi muzik/jeda panjang. Semakan: perkataan lebih panjang
    daripada 2 s guna masa Whisper."""
    if not words:
        return words
    chunks, cur = [], [words[0]]
    for w in words[1:]:
        if w["start"] - cur[-1]["end"] > gap:
            chunks.append(cur); cur = []
        cur.append(w)
    chunks.append(cur)
    out = []
    for ch in chunks:
        a = max(0.0, ch[0]["start"] - pad); b = min(len(audio) / SR, ch[-1]["end"] + pad)
        seg = audio[int(a * SR):int(b * SR)]
        rel = [{**w, "start": w["start"] - a, "end": w["end"] - a} for w in ch]
        try:
            al = _align_chunk(seg, rel)
        except Exception as e:  # jangan gagalkan render kerana alignment
            print("alignment gagal untuk satu ketulan, guna masa Whisper:", e, file=sys.stderr)
            al = rel
        for w0, w in zip(ch, al):
            st, en = w["start"] + a, w["end"] + a
            if en - st > 2.0:  # perkataan "meleret" = alignment gagal untuk perkataan ini
                st, en = w0["start"], w0["end"]
            out.append({**w0, "start": round(st, 3), "end": round(en, 3)})
    for x, y in zip(out, out[1:]):  # urutan mesti menaik
        if y["start"] < x["start"]:
            y["start"] = x["start"]; y["end"] = max(y["end"], y["start"])
    for x, y in zip(out, out[1:]):  # tiada pertindihan
        if y["start"] < x["end"]:
            x["end"] = max(x["start"], y["start"])
    return out
