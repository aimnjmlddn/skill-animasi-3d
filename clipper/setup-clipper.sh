#!/usr/bin/env bash
# Pasang kit clipper di Linux / container cloud (diuji 2026-12-21).
set -e
HERE="$(cd "$(dirname "$0")" && pwd)"
pip install -q -U yt-dlp faster-whisper auto-editor scenedetect opencv-python mediapipe pysubs2 numpy onnxruntime unidecode
# MediaPipe perlukan libEGL (kalau tiada, clip.py tetap jalan dengan Haar cascade)
command -v apt-get >/dev/null && (apt-get install -y -qq libegl1 libgles2 ffmpeg >/dev/null 2>&1 || true)
# FilmCraft CLI (filmcraft-cli: 650+ arahan + MCP server). Bina dari source; ~beberapa minit pertama kali.
if ! command -v filmcraft-cli >/dev/null; then
  [ -d "$HOME/filmcraft-src" ] || GIT_LFS_SKIP_SMUDGE=1 git clone -q --depth 1 https://github.com/storytold/filmcraft "$HOME/filmcraft-src"
  (cd "$HOME/filmcraft-src" && cargo install --path apps/filmcraft-cli --locked)
fi
# Daftar skill /skill-clipper untuk Claude Code
mkdir -p ~/.claude/skills && ln -sfn "$HERE" ~/.claude/skills/skill-clipper
echo "clipper ready: python $HERE/clip.py --help  (skill: /skill-clipper)"
