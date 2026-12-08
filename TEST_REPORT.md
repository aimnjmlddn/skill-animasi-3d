# Laporan ujian — skill-animasi-3d (8 Dis 2026)

Sumber: 3 post Threads @elbiilll (`/share/_68QaasKR`, `/share/BATiOsEciN`, `/share/BAMmpr6FTw`).

| # | Tool (nama dalam post) | Sumber | Ujian yang dibuat | Keputusan |
|---|---|---|---|---|
| 1 | cartoon_3d_short | github.com/fahniazz/claude-shorts-skills | Template `rail` penuh dalam Remotion: 4 still (malam, close-up, pejabat, kereta api) | ✅ (perlu pin `@react-three/postprocessing@3.0.4`) |
| 1b | ↳ skrip Python (QA, contact sheet, captions, audio) | sama | `--help` semua skrip, `contact_sheet.py`, `captions.py` (green-screen + preview), import modul audio | ✅ |
| 1c | ↳ `words_from_voice.py` (faster-whisper) | sama | pip install OK; muat turun model dari Hugging Face **ditolak oleh pengelas keselamatan** | ⏳ perlu kebenaran pengguna |
| 2 | hyperframes / hyperframes_cli / hyperframes_registry | github.com/heygen-com/hyperframes | `init`, `doctor` (semua OK), `add cuboid-carousel` (blok 3D three.js), `lint`, `render` 1080p 6.7 s | ✅ (lambat dengan GL software: 5.5 min) |
| 3 | remotion_best_practices | github.com/remotion-dev/skills | 14 skill dokumentasi; Remotion 4.0.549 render MP4 + still | ✅ |
| 4 | motlab | github.com/staryone/motlab | `motlab new` + `render` projek contoh (3 babak, audio, 4K) dalam 16 s; `doctor` OK dengan Node 24 | ✅ (guna `motlab24`) |
| 5 | anatomy | github.com/wheresryan22/anatomy | build + capture contoh push-button (console bersih) | ✅ |
| 6 | anatomy_reveal | github.com/annnguyentt/anatomy-reveal-skill | projek baru (mesin espresso 82 bahagian), `figure`, `film` 3 s 9:16, render + encode → `film.mp4` 1080×1920, 4.1 s | ✅ (`MAGICK=convert`; render 26 min di CPU)
| 7 | hairline_create | github.com/lucasmarkes/hairline | `@lucasmarkes/hairline` 33 figura; render `terrain` + `exploded` dalam Chromium | ✅ |
| 8 | ffmpeg_skill | FFmpeg | jana audio/video, overlay, contact sheet | ✅ (ffmpeg 6.1.1) |
| 9 | auto_editor | github.com/WyattBlue/auto-editor | potong senyap: 3.70 s → 2.64 s | ✅ (v31.12.0) |
| 10 | three_quarks | npm three.quarks 0.18 | partikel dalam Remotion (44 partikel pada frame 40) | ✅ (root mesti `THREE.Scene`) |
| 11 | react_three_rapier | npm @react-three/rapier 2.2 / rapier3d-compat | bola jatuh + lantun, fizik dibakar per frame | ✅ |
| 12 | tweakpane | npm tweakpane 4.0.5 | panel 3 kawalan dalam Chromium | ✅ |
| 13 | librosa | pip librosa 1.0.1 | tempo 117.5 BPM, 15 onset tepat setiap 0.5 s | ✅ |
| 14 | openverse | api.openverse.org | cari "whoosh" (240 hasil CC0), muat turun MP3 dari Freesound | ✅ |

Fail ujian: `workspace/r3d/out/` (cartoon-test.mp4, rail-*.png, quarks.png, tweakpane.png, hairline.png),
`workspace/hf-test/out.mp4`, `workspace/motlab-test/out.mp4`, `workspace/reveal-test/out/`.
