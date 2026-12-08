# setup-windows.ps1 - pasang kit skill-animasi-3d pada PC Windows (PowerShell 5.1 atau 7).
# Jalankan dari folder repo ini:   powershell -ExecutionPolicy Bypass -File .\setup-windows.ps1
# Selamat dijalankan berulang kali: langkah yang sudah siap akan dilangkau.
# NOTA: skrip ini ditulis di cloud (Linux) dan belum diuji pada Windows. Kalau satu langkah gagal,
#       baca mesejnya dan minta Claude betulkan langkah itu sahaja.

$ErrorActionPreference = "Stop"
$KIT = Split-Path -Parent $MyInvocation.MyCommand.Path
Set-Location $KIT

function Step($msg) { Write-Host "`n=== $msg" -ForegroundColor Cyan }
function Have($cmd) { return [bool](Get-Command $cmd -ErrorAction SilentlyContinue) }
function Refresh-Path {
  $env:Path = [Environment]::GetEnvironmentVariable("Path", "Machine") + ";" + [Environment]::GetEnvironmentVariable("Path", "User")
}
# Terminal lama mungkin belum nampak program yang baru dipasang (cth. Git), jadi muat semula PATH dulu.
Refresh-Path

# 1. Program asas (winget). Setiap satu dipasang hanya kalau belum ada.
Step "1/7 Program asas: Git, Node.js, Python, ffmpeg, Chrome, ImageMagick"
$apps = @(
  @{ cmd = "git";    id = "Git.Git" },
  @{ cmd = "node";   id = "OpenJS.NodeJS.LTS" },
  @{ cmd = "python"; id = "Python.Python.3.13" },
  @{ cmd = "ffmpeg"; id = "Gyan.FFmpeg" },
  @{ cmd = "magick"; id = "ImageMagick.ImageMagick" }
)
foreach ($a in $apps) {
  if (Have $a.cmd) { Write-Host "  ok  $($a.cmd)" }
  else {
    Write-Host "  pasang $($a.id) ..."
    winget install --id $a.id -e --accept-source-agreements --accept-package-agreements --silent
  }
}
$chrome = "$env:ProgramFiles\Google\Chrome\Application\chrome.exe"
if (-not (Test-Path $chrome)) { winget install --id Google.Chrome -e --accept-source-agreements --accept-package-agreements --silent }
Refresh-Path

$nodeMajor = [int]((node --version).TrimStart("v").Split(".")[0])
Write-Host "  Node.js v$nodeMajor"
if ($nodeMajor -lt 24) { Write-Warning "motlab perlukan Node 24+. Jalankan: winget upgrade OpenJS.NodeJS.LTS  (atau pasang Node 24 dari nodejs.org)" }

# 2. Clone 8 repo tools (shallow). HyperFrames besar: ambil folder skills + registry sahaja.
Step "2/7 Muat turun tools dari GitHub"
git config --global core.longpaths true
New-Item -ItemType Directory -Force -Path "$KIT\tools" | Out-Null
$repos = @("fahniazz/claude-shorts-skills", "remotion-dev/skills", "staryone/motlab", "wheresryan22/anatomy",
           "annnguyentt/anatomy-reveal-skill", "lucasmarkes/hairline", "WyattBlue/auto-editor")
foreach ($r in $repos) {
  $d = "$KIT\tools\" + ($r -replace "/", "_")
  if (Test-Path $d) { Write-Host "  ok  $r" } else { git clone -q --depth 1 "https://github.com/$r" $d }
}
$hf = "$KIT\tools\heygen-com_hyperframes"
if (Test-Path $hf) { Write-Host "  ok  heygen-com/hyperframes" }
else {
  git clone -q --depth 1 --filter=blob:none --sparse "https://github.com/heygen-com/hyperframes" $hf
  git -C $hf sparse-checkout set skills registry .claude/skills
}

# 3. Python packages
Step "3/7 Pakej Python: auto-editor, librosa, faster-whisper, pillow, numpy, scipy"
python -m pip install --upgrade --quiet auto-editor librosa soundfile faster-whisper pillow numpy scipy

# 4. CLI global
Step "4/7 CLI: hyperframes, motlab"
npm install -g --no-audit --no-fund hyperframes @motlab/cli
Refresh-Path

# 5. Projek permulaan Remotion + three.js
Step "5/7 Projek permulaan workspace\r3d (npm install)"
Push-Location "$KIT\workspace\r3d"
npm install --no-audit --no-fund
Pop-Location

# 6. Daftar skill untuk Claude Code: %USERPROFILE%\.claude\skills\skill-animasi-3d -> folder ini (junction, tak perlu admin)
Step "6/7 Daftar skill /skill-animasi-3d"
$skills = "$env:USERPROFILE\.claude\skills"
New-Item -ItemType Directory -Force -Path $skills | Out-Null
$link = "$skills\skill-animasi-3d"
if (Test-Path $link) { Write-Host "  ok  $link sudah ada" }
else { New-Item -ItemType Junction -Path $link -Target $KIT | Out-Null; Write-Host "  dibuat: $link" }

# 7. Ujian: satu still 3D, dan semakan GPU
Step "7/7 Ujian render (CartoonTest frame 45)"
Push-Location "$KIT\workspace\r3d"
# PowerShell 5.1 + "Stop" menganggap apa-apa stderr dari program luar sebagai ralat; langkah ini guna "Continue".
$ErrorActionPreference = "Continue"
$t = Measure-Command { npx remotion still src/index.ts CartoonTest out/windows-test.png --frame=45 --log=error }
Write-Host ("  still siap dalam {0:N1} s -> workspace\r3d\out\windows-test.png" -f $t.TotalSeconds)
# "npx remotion gpu" gagal pada Windows (chrome-headless-shell tak buka chrome://gpu -> net::ERR_FAILED),
# jadi baca renderer WebGL terus dari browser render yang sama, dengan tetapan --gl dari remotion.config.ts.
Write-Host "  Semakan GPU (renderer WebGL dalam render Remotion):"
$probe = npx remotion still src/gpu-probe.tsx GpuProbe out/gpu-probe.png --log=verbose 2>&1 |
  ForEach-Object { "$_" } | Select-String -CaseSensitive "GPU-PROBE webgl=(\w+) vendor=.*? renderer=(.*?)`"" | Select-Object -First 1
if ($probe) {
  $kind = $probe.Matches[0].Groups[1].Value; $renderer = $probe.Matches[0].Groups[2].Value
  if ($kind -eq "hardware") { Write-Host "    WebGL: Hardware accelerated" -ForegroundColor Green }
  else { Write-Warning "    WebGL: Software only (GPU tak digunakan)" }
  Write-Host "    Renderer: $renderer"
} else { Write-Warning "    Probe GPU tak berjaya baca renderer WebGL." }
$ErrorActionPreference = "Stop"
Pop-Location

Write-Host "`nSiap. Buka sesi Claude Code baru dan taip /skill-animasi-3d" -ForegroundColor Green
