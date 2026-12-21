# skill-animasi-3d

Kit untuk buat **kartun animasi 3D** dengan Claude Code (skill `/skill-animasi-3d`).
Watak kartun 2D dalam dunia 3D, dirender dengan three.js dalam Remotion, serta HyperFrames, motlab, anatomy,
anatomy-reveal, hairline, three.quarks, Rapier, Tweakpane, ffmpeg, auto-editor, librosa dan Openverse.

- `SKILL.md`: arahan untuk Claude (tool mana untuk kerja apa, setting Windows/Linux, peraturan yang dah terbukti)
- `TEST_REPORT.md`: keputusan ujian setiap tool
- `workspace/r3d`: projek permulaan Remotion + three.js (CartoonTest, QuarksTest, RailShort)
- `setup-windows.ps1` / `setup.sh`: pasang semua tools (8 repo diclone ke `tools/`)

## Pasang di PC Windows

1. Pasang Claude Code (PowerShell): `irm https://claude.ai/install.ps1 | iex`, kemudian buka terminal baru dan taip `claude`.
2. Clone repo ni:
   ```powershell
   git clone https://github.com/aimnjmlddn/skill-animasi-3d "$env:USERPROFILE\skill-animasi-3d"
   cd "$env:USERPROFILE\skill-animasi-3d"
   powershell -ExecutionPolicy Bypass -File .\setup-windows.ps1
   ```
   Atau buka Claude Code dalam folder tu dan suruh: *"jalankan setup-windows.ps1 dan betulkan kalau ada error"*.
3. Buka sesi Claude Code baru dan taip `/skill-animasi-3d`.

Sumber tools: post Threads oleh @elbiilll. Setiap tool kekal di bawah lesen asalnya (MIT / Apache-2.0); template
`cartoon-3d-short` dalam `workspace/r3d/src/videos/rail` adalah MIT (fahniazz/claude-shorts-skills).

## Kit Clipper (baru)

Folder `clipper/`: video panjang -> klip 9:16 bersari kata untuk campaign clipping (Clippers Farm dll.).
FilmCraft (editor), Whisper (faster-whisper), yt-dlp, ffmpeg, MediaPipe reframe, auto-editor, PySceneDetect.
Lihat [`clipper/README.md`](clipper/README.md). Skill Claude Code: **`/skill-clipper`** ([`clipper/SKILL.md`](clipper/SKILL.md)); dapatan A/B test dalam [`clipper/LEARNINGS.md`](clipper/LEARNINGS.md).
