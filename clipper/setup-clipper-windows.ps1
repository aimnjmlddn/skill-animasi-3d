# setup-clipper-windows.ps1 - pasang kit clipping pada PC Windows:
#   FilmCraft (editor video), ffmpeg, Python + faster-whisper (Whisper), yt-dlp, auto-editor, MediaPipe, OpenCV.
# Jalankan dari folder repo:   powershell -ExecutionPolicy Bypass -File .\clipper\setup-clipper-windows.ps1
# Selamat dijalankan berulang kali. NOTA: ditulis di cloud (Linux), belum diuji pada Windows sebenar;
# kalau satu langkah gagal, minta Claude betulkan langkah itu sahaja.

$ErrorActionPreference = "Stop"
$HERE = Split-Path -Parent $MyInvocation.MyCommand.Path
function Step($m) { Write-Host "`n=== $m" -ForegroundColor Cyan }
function Have($c) { [bool](Get-Command $c -ErrorAction SilentlyContinue) }
function Refresh-Path { $env:Path = [Environment]::GetEnvironmentVariable("Path","Machine") + ";" + [Environment]::GetEnvironmentVariable("Path","User") }
Refresh-Path

Step "1/4 Program asas: Python, ffmpeg"
foreach ($a in @(@{c="python";id="Python.Python.3.12"}, @{c="ffmpeg";id="Gyan.FFmpeg"})) {
  if (Have $a.c) { Write-Host "  ok  $($a.c)" }
  else { winget install --id $a.id -e --accept-source-agreements --accept-package-agreements --silent }
}
Refresh-Path

Step "2/4 Pakej Python: faster-whisper, yt-dlp, auto-editor, scenedetect, mediapipe, opencv, pysubs2"
python -m pip install -U pip
python -m pip install -U yt-dlp faster-whisper auto-editor scenedetect opencv-python mediapipe pysubs2 numpy onnxruntime unidecode

Step "3/4 FilmCraft (installer .msi terbaru dari GitHub)"
$fc = Get-ChildItem "$env:ProgramFiles\FilmCraft","$env:LOCALAPPDATA\Programs\FilmCraft" -Filter filmcraft.exe -Recurse -ErrorAction SilentlyContinue | Select-Object -First 1
if ($fc) { Write-Host "  ok  FilmCraft: $($fc.FullName)" }
else {
  $arch = if ($env:PROCESSOR_ARCHITECTURE -eq "ARM64") { "arm64" } else { "x64" }
  $rel = Invoke-RestMethod "https://api.github.com/repos/storytold/filmcraft/releases/latest" -Headers @{ "User-Agent" = "clipper-setup" }
  $msi = $rel.assets | Where-Object { $_.name -like "*windows-$arch.msi" } | Select-Object -First 1
  if (-not $msi) { throw "Tiada .msi windows-$arch dalam release $($rel.tag_name). Muat turun manual: https://getartcraft.com/apps/filmcraft" }
  $dst = Join-Path $env:TEMP $msi.name
  Write-Host "  muat turun $($msi.name) ..."
  Invoke-WebRequest $msi.browser_download_url -OutFile $dst
  Start-Process msiexec.exe -ArgumentList "/i `"$dst`" /passive" -Wait
  Write-Host "  FilmCraft $($rel.tag_name) dipasang. Kalau app tak terbuka: `$env:WGPU_BACKEND='vulkan' (lihat README FilmCraft)."
}

Step "4/4 Muat turun model Whisper 'large-v3-turbo' sekali (supaya klip pertama tak tunggu)"
python -c "from faster_whisper import WhisperModel; WhisperModel('large-v3-turbo', device='auto', compute_type='int8'); print('whisper large-v3-turbo ok')"

# Daftar skill /skill-clipper untuk Claude Code: junction ke folder ini (tak perlu admin)
$skills = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force -Path $skills | Out-Null
$link = "$skills\skill-clipper"
if (Test-Path $link) { Write-Host "  ok  $link sudah ada" }
else { New-Item -ItemType Junction -Path $link -Target $HERE | Out-Null; Write-Host "  dibuat: $link" }

Write-Host "`nSiap. Cuba:  python `"$HERE\clip.py`" --help" -ForegroundColor Green
