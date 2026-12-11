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

## Every video: the @lghomecare ending (REQUIRED, the user's standing rule)
Every film made with this kit, whatever its story, carries the LG Home Care brand pack. Never skip it, never ask
whether to add it; only its timing follows the film. Code: `$KIT/workspace/r3d/src/brand/` (`Ending.tsx`, `cues.ts`);
assets: `$KIT/workspace/r3d/public/brand/` (`agent-photo.jpg`, `lg-subscribe.jpg`, `outro-vo.wav`). In a copied project
keep both folders; in a non-Remotion tool (HyperFrames, motlab) rebuild the same look from `Ending.tsx`.
**The pack is LOCAL ONLY** (on the user's PC; excluded in `.git/info/exclude`: the user's photo, phone number and voice
never go into the repo, by the user's choice). Never `git add` it; if it is missing (cloud), ask the user for it.
The agent's details live only in `Ending.tsx` (`AGENT`), not in this file.
1. **Watermark** `<Watermark />`: "@lghomecare", small, top-left (60, 172), soft-light blended so it melts into the
   scene: visible on close look, never loud. On every frame of the film.
2. **Closing voice-over**: the film must end with *"saya boleh bantu uruskan dari A sampai Z. Jom follow saya sekarang
   untuk lebih banyak tips dan info menarik."* If the user's VO already closes with its own "Jom follow ..." line, use
   theirs. Otherwise append the user's recorded closing before transcribing:
   `python scripts/add_outro.py voice.wav voice_full.wav --words words.json` (it skips when the closing is already
   there), add its two printed lines as the last beats of SCRIPT.md, and make words.json from `voice_full.wav`.
   Pass the transcript of the voice as it was HEARD: add_outro.py reads `words_raw.json` next to `--words` (a
   words.json aligned to a SCRIPT.md that already lists the closing beats has interpolated "Jom follow" words and made
   it skip wrongly on Hari 1). Ask the user once whether to add it when their VO has its own follow call but no "Jom follow".
3. **Agent's card** `<AgentCard f at={cardIn} />`: photo, name, position, phone number (`AGENT` in `Ending.tsx`),
   LG Subscribe logo; pops on "saya boleh bantu" and stays to the last frame (top 250..800).
4. **Follow pop-up** `<FollowCard f at={followIn} click={click} />`: Instagram + TikTok marks, "FOLLOW KAMI
   @lghomecare", a hand cursor taps FOLLOW on "sekarang" and the button turns to "Following"; under the card (836..1036).
5. Frames: `const { cardIn, followIn, click } = outroCues(WORDS, FPS)` (`src/brand/cues.ts`) finds them in words.json.
   Keep the closing shot clear of the cards (the character low in frame, under y 1050), subtitles (if any) use
   `OUTRO_PHRASES`, and end the film 40 f after the last word so the closing chord rings out under the cards.
6. Sound: pop on the card, pop on the follow pop-up, a swish as the hand comes in, a click + bright chime on
   "Following"; the music lands its final chord after the last word (see `stories/jalan-3-13/audio/score.py`).
Reference films with all of it: `workspace/r3d/src/videos/jalan/` + `stories/jalan-3-13/` (narrated LG Subscribe promo)
and `src/videos/hari-1/` + `stories/hari-1/` ("Hari 1: Monolog Pengenalan Diri", Aiman talking to the lens). Both are
LOCAL ONLY like the brand pack (the user's voice): `.git/info/exclude`, never `git add` them.

## Every video: the VO sound (the user's choice, Hari 1, Dec 2026): a Shure dynamic mic, clean
The user's VO is a phone recording (noise floor about -60 dBFS, only ~10 dB under speech in the pauses, room tone).
After add_outro.py and words.json, polish it to a broadcast "Shure SM7B" sound with the noise taken out:
`python scripts/vo_shure.py voice_dry.wav voice.wav --words words.json --ab out/<slug>/ab/vo_ab.wav`
(keep the untouched voice as `voice_dry.wav`). It first gates the noise profiled from the VO's own pauses
(`scripts/denoise_vo.py`: speech harmonics are protected, the speech level must not drop: check the 90th-percentile
level before/after), then high-pass, warmth +2.5 dB @115 Hz, mud -2.5 dB @350 Hz, presence +3 dB @4.6 kHz, de-esser,
3:1 compressor, a soft gate on the pauses, limiter. Length and timing stay identical. Send the user the A/B clip.
Never compress before denoising (it lifts the noise ~5 dB). Sound changed after the final render: rebuild the mix
(`score.py`) and remux it (`ffmpeg -i film.mp4 -i public/<slug>/mix.wav -map 0:v -map 1:a -c:v copy -c:a aac -b:a 320k
-shortest -movflags +faststart out.mp4`): no re-render of the picture.
**Cutting the VO is allowed** (the user's standing OK, Hari 2): drop retakes, shorten long pauses, set the pause where
the speaker changes. Before add_outro: `python scripts/vo_retime.py voice_raw.wav dry.wav --words words_raw.json
--drop a-b --who ALI:0-17,AIMAN:18-91,... --change 0.4 --max 0.38 [--after i:0.6] [--voice ALI:2:1.05]` (`--map` first:
prints the silences, speakers and planned edits). Cuts only inside silences, 10 ms crossfades, room tone for padding.
Then re-transcribe the result and read it back: every word must still be there (a retake shows as a repeated line in
the first transcript: drop the FIRST take). Brief length is a guide; the recording's pace decides.

## New LG promo film: start from the lg-promo template (saves most of the tokens)
The user fills `$KIT/BRIEF.md` (Malay form: VO, script or dialogue, voices, characters, sets, products, overlays,
music, subtitles) and sends it with the VO in a NEW session. Then, in `workspace/r3d`:
`node scripts/new_film.mjs <slug> <CompositionId> [--from jalan|hari-1]` copies a reference film (painted look, post
chain, sets, Aiman, subtitles, music/SFX score, brand ending), registers the composition, and makes `stories/<slug>/`
(BRIEF.md, SCRIPT.md skeleton, placeholder words.json, `audio/score.py`, `audio/events.ts`).
- `--from jalan` (default): narrated; street + bus stop, living room with TV, sofa, air-con, washer, fridge.
- `--from hari-1`: **Aiman talks to the lens** (the "Hari N" series): mouth on every word + head nods + hand gestures
  (`talkAll`, `beatAt` in story.ts, `...talk` into every `stand()`), an EMPTY modern living room whose water purifier,
  air-con, washer and fridge pop up one by one (`Parts.pops` groups scaled by `popAt` in world.ts), a kitchen set
  `dapur` (navy counter, sink, hob + hood, LG countertop water purifier, fridge, pantry, dining table), arm pose
  `"thumb"` (thumbs up), and overlays: top title for mute viewers, lanyard ID badge (LG Subscribe logo + "sah" tick),
  promise chips, LG ThinQ phone screen, tips cards, a no-prices "Beli tunai VS LG Subscribe" comparison, FOLLOW /
  KOMEN buttons at the bottom. Its score: calm no-drums intro for the problem, the groove lands on "Salam".
Rewrite only the film-specific parts: `story.ts` (PLAN, CAMS, events), `cast.ts` `stage()`, `headline.ts` BLOCKS,
`Captions.tsx` PHRASES (only the brand closing shows at the bottom now), the overlays in `Jalan.tsx`, new characters' outfits in `jalanfx.ts`; new sets only when the brief needs a place the two
sets cannot play. Do not edit `src/videos/jalan` itself (it is the template) except to fix a bug.
**Dialogue films**: SCRIPT.md gets a `Siapa` column AFTER `Narasi` (`| # | Beat | Narasi | Siapa | Gambar |`:
words_from_voice.py reads the 3rd column), one speaker per line; `story.ts` `SPEAKER` maps line -> speaker and
`talkOf(who, f)` gives each person their own lips and talk drive (the listener gets none: give them a look at the
speaker and a reaction on the big words). Example: `src/videos/hari-2` (Ali + Aiman, local). the speaker of each word comes from its
line, so talk/lip/expression drive the speaker and the listeners react. Voices, by the brief's choice: (1) real
recordings, one file per voice or one mixed file split by the script's lines; (2) the user reads every part and each
character's lines are pitch/formant-shifted per speaker span from words.json (librosa / ffmpeg, offline, cartoonish);
(3) TTS (Microsoft ms-MY Osman / Yasmin + pitch for more characters, or ElevenLabs): the script text leaves the PC,
say so first. The closing VO stays the user's own voice.
Workflow: brief -> VO (add_outro, words.json, vo_shure) -> build -> stills + Studio preview -> one batch of fixes ->
**2D motion-graphic film** (the user's choice for history / fact stories, Hari 3): no 3D world; one SVG stage
1080x1920 on warm paper, flat icons with ink outlines, every fact popping on its own spoken word (`story.ts` `K(i, word)`
checks the index against words.json), the standard headline on top, the past in sepia + film grain, brand ending as
usual. Example: `src/videos/hari-3/Sejarah.tsx` (local). No post FX, so no fx_gate: final =
`npx remotion render src/index.ts <Comp> out.mp4 --scale=1.3333333333333333 --crf=16 --audio-bitrate=320k`.
**Follow the brief scene by scene (the user's rule, Hari 2):** before building, list every visual the brief names, per
scene, in SCRIPT.md "Semakan brief"; stage the exact action (a nod stays a nod, not a livelier swap), make every named
object visible and big enough (a "compressor" is the compressor, not the unit's fan), show every state change on screen
("the room goes cold" = a thermometer drops), keep sustained actions through their line, meet timed items (title 3 s).
Before the preview, tick each row against the stills and tell the user any unmet row and why (e.g. length vs VO pace).
"boleh render" -> fx_gate + render_final (`--scale 1` = 1080x1920) -> copy to `D:\Claude Code\Done Video\`.
Lessons from Hari 1: the film is as long as the recording (a 35-40 s brief with a 49 s VO + 7.7 s closing = 58 s):
say so in the first preview, never speed the voice up unasked. The recording may differ from the written script:
SCRIPT.md + captions follow what was SAID. Framing in 9:16: Aiman's card is ~1.8 m tall; a "close" shot is ~2.5-3 m
from him at fov 42-44, a medium shot with overlays beside him ~3.5 m at fov 47-50 with the look point 0.4-0.5 m to
his side (he sits left, cards on the right x 560..1030). No screen glow card at phone height in a close shot (it sits
on his face). The template's thumbs-up drawn as a raised fist read as scratching his head: hold it out at shoulder height.

## The user's target look: motion + typography (STYLE_STUDY.md, from their 4 reference shorts)
**STANDARD captions = the top-left HEADLINE** (the user's choice, 2026-12-10): `src/lib/Headline.tsx` (in the repo),
put into every new film by `new_film.mjs` (`--no-headline` to skip; an older film: `node scripts/add_headline.mjs <slug>`).
The film's `src/videos/<slug>/headline.ts` holds `BLOCKS`: one token per spoken word up to the brand closing, `" / "`
breaks a line, prefix = style: none base · `^` KEY caps · `!` red punch (the pain) · `+` green punch (the fix) · `&` blue
· `@` LG red · `_` serif-italic quote · `=` yellow highlighter. It starts as `"auto"` (plain draft cut at punctuation):
ALWAYS rewrite it styled, 2-3 lines a block, 1-2 punch words a block, short lines (each line auto-shrinks to 800 px).
A stale list (VO re-cut) throws naming the word. While it is on: a paper band calms the top and the 3D picture sits
190 px lower (`headShift` -> `cam.setViewOffset`, rails untouched): keep overlays out of the top 236..640 and the
character's head under ~y 650; the brand closing lines go back to the bottom subtitles under the agent's card.
Example of a styled list: `src/videos/hari-1h/headline.ts` (local).
`~` hides a token (counted, not drawn): use it for the words said under an opening title shown in the headline's place
(the brief's "teks atas skrin 3 s pertama"); the title itself is a small overlay in the same style (hari-2 `TopTitle`).
Read `$KIT/STYLE_STUDY.md` before designing captions, overlays or acting. It grows pass by pass; the rules so far:
- Words as a **top-left headline** (V1/V3/V4), not only bottom subtitles: mixed faces on one baseline (small condensed
  connectors, bold condensed caps keys, huge heavy colour punch words, bold serif italic for quoted speech), red =
  pain, green = fix, one accent colour per film; a yellow highlighter bar wiped in AFTER a punch word.
- **Calm motion**: each word fades in on its spoken frame in 2-4 f with a 2-4 px rise, no bounce/scale pop; the
  sentence builds and stays, then the whole block fades out in ~3 f at the pause. (Our current easeOutBack pop is
  busier than every reference: tone it down.)
- One **persistent visual metaphor** per film that changes with the story; small UI chips pop next to the character
  on the word that names them; counters (0/4 -> 4/4) and red stamps / X synced to words; the ending dims the frame
  behind the FOLLOW card.
- Characters are **never still** (idle sway + a prop that answers the motion) and act the big beats physically.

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
