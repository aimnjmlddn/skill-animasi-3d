---
name: skill-animasi-3d
description: Toolkit for making 3D cartoon animation videos (vertical Shorts/TikTok/Reels or any ratio) - "2D cartoon characters in a 3D world" rendered with three.js inside Remotion, plus HyperFrames, motlab, anatomy/anatomy-reveal, hairline, three.quarks particles, Rapier physics, Tweakpane, ffmpeg, auto-editor, librosa and Openverse CC assets. Use for any request to make a 3D cartoon/animation video, kartun 3D, animasi 3D, a story short with cartoon characters, or when the user types /skill-animasi-3d.
---

# skill-animasi-3d — kit kartun animasi 3D

Every tool below was downloaded from the three Threads posts by @elbiilll (Dec 2026) and **tested in the cloud
container** (see `TEST_REPORT.md`). `$KIT` = the folder holding this SKILL.md
(cloud: `/home/user/skill-animasi-3d`; Windows PC: `%USERPROFILE%\.claude\skills\skill-animasi-3d`, a junction to the cloned repo).
If `$KIT/tools` is missing: Linux `bash $KIT/setup.sh`, Windows `powershell -ExecutionPolicy Bypass -File $KIT\setup-windows.ps1`.
Repo: `github.com/aimnjmlddn/skill-animasi-3d` (private). After improving the kit, commit and push there.

## Which tool for which job

| Job | Tool | Where | Notes |
|---|---|---|---|
| **Main path: 55-70 s cartoon 3D story short** (script → voice → shots → render → QA) | `cartoon-3d-short` skill (three.js in Remotion) | `$KIT/tools/fahniazz_claude-shorts-skills/skills/cartoon-3d-short/SKILL.md` | Read its SKILL.md + `references/lessons-summary.md` before step 1. Templates: rail (default), bridge, palace, court (PBR), diorama |
| Word-synced green-screen captions | `captions` skill + `templates/scripts/captions.py` | `.../claude-shorts-skills/skills/captions/` | `captions.py words.json <OUT_DIR> --preview film.mp4` (OUT is a **folder**) |
| Remotion rules / API | remotion-dev skills (14) | `$KIT/tools/remotion-dev_skills/skills/*/SKILL.md` | start with `remotion-best-practices`, `remotion-render`, `remotion-multimedia` |
| HTML → video, motion graphics, 3D blocks from a registry | HyperFrames CLI (`hyperframes`) | `$KIT/tools/heygen-com_hyperframes/skills/{hyperframes,hyperframes-cli,hyperframes-registry,media-use}` | 3D blocks: `cuboid-carousel`, `frost-sequence-camera-orbit`, `orbit-card`, `glass-shard-title`, `wireframe-portal-title` |
| Canvas scenes as code + review viewer, depth layers, matte, sprite rigs | motlab (`motlab24` = motlab on Node 24) | `$KIT/tools/staryone_motlab/skills/{motlab,motlab-assets,motlab-styles}` | |
| Explain an idea as an isometric working object | anatomy | `$KIT/tools/wheresryan22_anatomy/SKILL.md` | |
| Exploded-view "reveal film" of any physical object (MP4 9:16/1:1/4:5/16:9) | anatomy-reveal | `$KIT/tools/annnguyentt_anatomy-reveal-skill/SKILL.md` | heavy render (motion blur) |
| Isometric line figures (33) for UI/explainers | hairline (`@lucasmarkes/hairline`) | `$KIT/tools/lucasmarkes_hairline/skills/{hairline-create,hairline-adopt}` | |
| Particles (sparkles, smoke, magic) | three.quarks | npm `three.quarks` | see rule Q below |
| Physics (falls, bounces, collisions) | Rapier (`@react-three/rapier`, `@dimforge/rapier3d-compat`) | npm | see rule P below |
| Live parameter sliders while designing a look | Tweakpane | npm `tweakpane` | studio/preview only, never in the render |
| Cut silences, edit by audio | auto-editor | `auto-editor` CLI + `$KIT/tools/WyattBlue_auto-editor/skills/` | `auto-editor in.mp4 --edit audio:threshold=0.04 -o out.mp4 --no-open` |
| Beats / onsets for music sync | librosa | Python | `librosa.beat.beat_track`, `librosa.onset.onset_detect(units='time')` |
| Encode, mix, probe | ffmpeg / ffprobe | system | |
| CC0 / CC-BY SFX, music, images | Openverse API | `https://api.openverse.org/v1/audio/?q=...&license_type=commercial` | files usually on `cdn.freesound.org`; record licence + link in `sources.md` |

## Starter project (already works)

`$KIT/workspace/r3d` is a Remotion 4 + three.js project with everything installed and three compositions:
- `CartoonTest` — toon character (squash/stretch, blink, hop), Rapier ball, three.quarks sparkles, moving camera.
- `QuarksTest` — particle sanity check (prints particle count).
- `RailShort` — the full `cartoon-3d-short` rail template (uses a placeholder `stories/air-brake/voice/words.json`).

For a new film: copy `r3d` (without `out/`), or copy a template from cartoon-3d-short into `src/videos/<name>/` and
register it in `src/Root.tsx`, exactly as that skill says.

## Platform settings

| | Cloud container (Linux, no GPU) | User's PC: Windows, Ryzen 5 3600, GTX 1650 4 GB, 16 GB RAM |
|---|---|---|
| Remotion GL | `swangle` + `/opt/pw-browsers/chromium_headless_shell` (auto in `remotion.config.ts`) | `angle` = GPU (auto in `remotion.config.ts`); check with `npx remotion gpu` |
| Remotion concurrency | default (2) | 1080p: `--concurrency 6`; 2K final with post FX: `--concurrency 3` (4 GB VRAM) |
| Chrome for HyperFrames / motlab / anatomy | `CHROME_PATH=/usr/bin/google-chrome` | found automatically (`C:\Program Files\Google\Chrome\Application\chrome.exe`) |
| motlab | `motlab24` (Node 24 wrapper) | `motlab` (Node 24 LTS) |
| ImageMagick | `MAGICK=convert` (IM 6) | `magick` (IM 7, default) |
| Python | `python3` | `python` |
| Shell | bash | PowerShell: no `&&` in 5.1, set env with `$env:NAME="value"` |

## Proven rules (learned while testing — follow them)

1. **Platform:** read the table above first and use the right column.
2. **Pin `@react-three/postprocessing@3.0.4`.** Newer versions render a *blank* canvas under Remotion with three 0.187
   (the rail template showed only the background until pinned). Check `npm ls postprocessing three @react-three/postprocessing`: one version each.
   `stats-gl` (pulled in by drei) brings its own three 0.170 and fails the cartoon-3d-short FX gate: `workspace/r3d/package.json`
   pins it with `"overrides": {"stats-gl": {"three": "$three"}}`; keep that override in any copied project.
3. **Q — three.quarks:** the root of the particle group must be a `THREE.Scene`, otherwise `ParticleSystem.update`
   disposes itself and draws nothing. For frame-accurate renders rebuild the system per frame and step it
   `frame` times with `1/fps`; set `frustumCulled = false` on its objects.
4. **P — Rapier:** never let physics run live in a Remotion render. Bake it: `await RAPIER.init()` inside
   `delayRender`, step a world with `timestep = 1/fps` for the whole duration, store positions per frame, then read `track[frame]`.
5. **Camera:** set it every frame from a component using `useThree()` (`camera.position.set(...); camera.lookAt(...)`),
   not from `onCreated` (that runs once).
6. **cartoon-3d-short templates need `words.json`** (word timings `{w,s,e,beat}`) at the path its `story.ts` imports. Produce it
   from the real voice with `templates/scripts/words_from_voice.py voice.wav SCRIPT.md words.json <lang>` (faster-whisper).
7. **Speed here (4 CPU, software GL):** 90 frames 540x960 simple scene ≈ 26 s; rail template still at scale 0.33 ≈ 30-60 s each;
   HyperFrames 3D block 6.7 s 1080p ≈ 5.5 min; anatomy-reveal 3 s film ≈ 26 min (motion-blur subframes) — run it in the background. Iterate with stills / `--scale 0.33` / short frame ranges, final render last.
8. **HyperFrames:** export `HYPERFRAMES_NO_TELEMETRY=1 DO_NOT_TRACK=1`; don't run `events`/`feedback`/`share`/`publish`
   or any cloud command unless the user asks.
9. **Python helpers** in cartoon-3d-short `templates/audio/` import each other: run them from that folder (or put it on `sys.path`).
10. Never put the user's private data into prompts to outside services; Openverse/Freesound queries carry only the search words.

## Language
The user writes in Malay. Reply in Malay. Voice-over language comes from the script preamble (`Bahasa:`).
