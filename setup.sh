#!/usr/bin/env bash
# Re-creates the skill-animasi-3d toolkit in a fresh container (every command here was run and verified on 2026-12-08).
set -e
KIT="$(cd "$(dirname "$0")" && pwd)"
mkdir -p "$KIT/tools" && cd "$KIT/tools"
for r in fahniazz/claude-shorts-skills heygen-com/hyperframes remotion-dev/skills staryone/motlab \
         wheresryan22/anatomy annnguyentt/anatomy-reveal-skill lucasmarkes/hairline WyattBlue/auto-editor; do
  d="${r/\//_}"; [ -d "$d" ] || git clone -q --depth 1 "https://github.com/$r" "$d"
done
# Python: auto-editor, librosa, faster-whisper (word timings), helpers
pip install -q auto-editor librosa soundfile faster-whisper pillow numpy scipy
# Global CLIs
npm install -g --no-audit --no-fund hyperframes @motlab/cli
# motlab wants Node 24+: a private Node 24 plus a wrapper command `motlab24`
mkdir -p /opt/node24 && npm install --prefix /opt/node24 --no-audit --no-fund node@24
cat > /usr/local/bin/motlab24 <<'W'
#!/bin/sh
exec /opt/node24/node_modules/.bin/node "$(npm root -g)/@motlab/cli/bin/motlab.js" "$@"
W
chmod +x /usr/local/bin/motlab24
# Starter Remotion project deps (package.json already lists them)
if [ -f "$KIT/workspace/r3d/package.json" ]; then
  (cd "$KIT/workspace/r3d" && npm install --no-audit --no-fund)
fi
# Make the skill visible to Claude Code as /skill-animasi-3d
mkdir -p ~/.claude/skills && ln -sfn "$KIT" ~/.claude/skills/skill-animasi-3d
echo "skill-animasi-3d ready"
