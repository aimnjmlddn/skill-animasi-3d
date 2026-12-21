# Kit Clipper (campaign clipping: Clippers Farm dll.)

Tukar video panjang (podcast, stream, interview) kepada klip pendek **9:16** dengan sari kata gaya viral,
sedia upload ke TikTok / Reels / Shorts.

| Tool | Guna untuk |
|---|---|
| **FilmCraft** | Editor video (NLE) open-source untuk kemasan akhir: B-roll, zoom, SFX, muzik, warna. Ada CLI + MCP server supaya Claude boleh kawal. |
| **faster-whisper** (Whisper) | Transkrip audio, masa setiap perkataan (untuk cari momen + caption karaoke). |
| **yt-dlp** | Muat turun video sumber daripada link campaign. |
| **ffmpeg** | Potong, crop, bakar caption, loudness -14 LUFS. |
| **MediaPipe + OpenCV** | Kesan muka, reframe 16:9 ke 9:16 ikut penutur. |
| **Forced alignment** (`align.py`, model MMS ONNX) | Betulkan masa perkataan Whisper supaya caption tally dengan suara (Whisper boleh lari sampai ~2 s di sekitar jeda). Automatik dalam `cut`/`batch`; model 1.2 GB dimuat turun sekali ke `~/.cache/clipper/`. |
| **auto-editor** | Buang senyap / jeda mati (`auto-editor klip.mp4 --margin 0.2s`). |
| **PySceneDetect** | Cari pertukaran shot (`scenedetect -i source.mp4 list-scenes`). |
| `clip.py` | Pipeline semua di atas dalam 3 arahan. |

## Pasang

- **Windows:** `powershell -ExecutionPolicy Bypass -File .\clipper\setup-clipper-windows.ps1`
- **Linux / cloud:** `bash setup.sh` (dari root repo) kemudian `bash clipper/setup-clipper.sh`

## Aliran kerja satu video

```bash
python clipper/clip.py fetch "https://youtube.com/watch?v=..." -o work/     # 1. muat turun
python clipper/clip.py transcribe work/source.mp4                            # 2. transkrip (auto; jangan --lang ms untuk video campur BM/EN)
#   -> work/source.txt : transkrip bertanda masa. Bagi pada Claude:
#      "cari 5 momen paling viral 20-60 saat dalam work/source.txt, tulis clips.csv dengan hook"
python clipper/clip.py batch work/source.mp4 clips.csv -o clips/            # 3. render semua klip
```

`clips.csv`:
```csv
start,end,hook,name
125.4,170.2,DIA TAK SANGKA JAWAPAN NI,klip01
610.0,655.5,RAHSIA GAJI RM10K,klip02
```

Satu klip sahaja: `python clipper/clip.py cut work/source.mp4 --start 125.4 --end 170.2 --hook "TEKS HOOK" -o clips/k1.mp4`
Pilihan: `--no-reframe` (sumber dah menegak), `--no-captions`, `--no-align` (masa Whisper mentah), `--words-per-line 2`, `--style green`.

Nak kemas lagi (B-roll, zoom-in, SFX)? Buka `clips/k1.mp4` dalam FilmCraft dan export semula 1080x1920.

### Melalui Google Drive (Claude Code di cloud)

Folder Drive `Claude Clipper/` = video sumber (letak video yang dah download di sini),
`Claude Clipper/Done Video/` = klip siap. Suruh Claude: *"clip video baru dalam Claude Clipper"*. Claude akan:
1. cari video dalam `Claude Clipper` (connector Google Drive), muat turun ke `work/`;
2. `transcribe`, pilih momen terbaik, tulis `clips.csv` dengan hook, `batch`;
3. upload setiap klip ke `Done Video` (nama: `<video asal>-klip01.mp4`) dan bagi senarai hook + caption post.

### FilmCraft tanpa tetingkap (Claude boleh jalankan)

```jsonl
{"id":"file.import","params":{"paths":["clips/k1.mp4"]}}
{"id":"file.newSequenceFromClip","params":{"items":[1]}}
{"id":"file.exportMedia","params":{"path":"clips/k1_final.mp4","format":"h264","loudnessLufs":-14,"wait":true}}
```
`filmcraft-cli run edit.jsonl` (diuji). `filmcraft-cli commands` senarai 790+ arahan (zoom, keyframe, warna, audio).
Untuk Claude Desktop/Code: daftar `filmcraft-cli mcp` sebagai MCP server, hidupkan
Settings › AI Integrations › *Let AI agents use this window* dalam FilmCraft, dan Claude boleh edit dalam app terus.

## Tips campaign

- Baca brief setiap campaign: had panjang klip, sama ada caption/watermark/tag wajib, platform yang dikira,
  dan larangan (cth. tiada reupload penuh). Peraturan berbeza ikut campaign.
- 3 saat pertama = hook. Mula klip tepat pada ayat paling kuat, bukan pada "so, um...".
- Jangan guna emoji dalam `--hook` (font caption tak lukis emoji); tambah emoji dalam caption post.
- Lalai `large-v3-turbo` paling tepat untuk BM campur English. `medium` jadikan BM terlalu formal; `--lang ms` terjemah ayat English; `--prompt` boleh buat halusinasi.
- Skill Claude Code: `/skill-clipper` (`clipper/SKILL.md`), didaftar oleh skrip setup. Dapatan A/B test: `clipper/LEARNINGS.md`.

Lesen: font Anton (SIL OFL, `fonts/OFL-Anton.txt`); model BlazeFace (Apache-2.0, Google MediaPipe).
