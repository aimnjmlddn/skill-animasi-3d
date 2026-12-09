# Style study: the user's reference shorts (pass 1, 2026-12-10)

Four vertical explainer shorts the user picked as the target look for **animation, subtitle motion and typography**
(`D:\Claude Code\REFERENCE\References\`, local only; frames pulled to `workspace/r3d/out/ref-study/`, git-ignored).
Study them a little at a time; each pass adds to this file and moves the proven rules into SKILL.md.
Notes describe technique only; never copy their characters, art, logos or wording.

| # | file | what it is | size |
|---|---|---|---|
| V1 | `6ecd112a….MP4` | sales tips, English: one flat 2D man balancing on a tightrope between two posts | 720x1280 30 fps 52.8 s |
| V2 | `c19decef….MP4` | shop-management tips, Malay: stick figures on a ground line, cream background | 720x1280 30 fps 47.9 s |
| V3 | `ScreenRecording …16-37-03` | AI-video workflow, Malay: mascot fox + UI mock-ups, light grey | 1206x2622 60 fps 82.9 s (phone screen recording) |
| V4 | `ScreenRecording …16-38-36` | local SEO, English: 3D avatar presenter bottom-right + a diorama | 1206x2622 60 fps 49.8 s |

## 1. What all four share (the big lessons)
1. **The words live at the TOP, left-aligned, as a headline**, not as bottom subtitles (V1, V3, V4; margin ~5-6 % of
   the width, first line at ~8-12 % of the height). The bottom third stays for the character and the platform's UI.
   V2 is the exception: a one-line subtitle strip under its ground line, plus a centred two-line section title on top.
2. **One idea on screen at a time; the background is almost empty** (flat white/cream/grey, a soft vignette). No busy
   set: a single prop-metaphor carries the whole film.
3. **A persistent visual metaphor that changes with the story**: V1 the tightrope (the rope sags, bounces, the man
   wobbles, falls on "desperate", lands on "CLOSED"); V4 the shop on a soil block whose roots reach Google/Apple/Bing/
   Yelp (counter 0/4 -> 4/4); V2 the ground line + tally marks; V3 a 15-tile grid filling to 15/15, a balance scale.
4. **Small UI chips and cards pop next to the character** on the word that names them (chat bubbles "Any update?",
   tags PRICE / TIMING / SIGN-OFF, a calendar, a trust meter, folder icons). They stack, dim, or get crossed out.
5. **Counters and progress** (0/4, 06/15 -> 15/15, step 1/5, tally marks |||| with a strike) tick in sync with words.
6. **Emphasis graphics**: red rubber stamps ("STOPPED HERE", "DON'T SKIP", "MATCH"), a red X across a card, a red
   radial glow behind the thing being talked about, hand-written red notes ("*ada syarat").
7. **Ending**: the frame dims (~60 % black), a FOLLOW card + Instagram mark pops over it; or a comment keyword
   ("Comment ROOTS") with a mock comment section and a cursor tapping Following.

## 2. Typography
- **Mixed faces in one line, aligned on the baseline**, sizes jumping 1x -> 2.5x inside a sentence:
  - V1: function words small condensed sans (Oswald-like, dark grey, regular); key nouns condensed BOLD CAPS
    ("FASTEST WAY", "SENDING"); punch words huge heavy grotesk in colour (red "lose", "desperate.", "stop"; green
    "solve.", "calendar.", "honest"); quoted speech in **bold serif italic** (Playfair-like): "not yet.", "maybe next
    month," "first Monday". Tiny connector words ("a", "to", "the") stay tiny between giant words.
  - V3: geometric grotesk heavy (lowercase), a small setup line over a 2x punch line; the punch word gets a **yellow
    highlighter bar** behind its lower half ("15 video", "berbaloi.", "Pro.", "3 benda.", "1 reference").
  - V4: one clean sans regular (black) + one **serif italic in red** for the accent word ("set up.", "step 1,",
    "Apple", "billion", "skip", "doesn't", "every", "message", "ROOTS"); a tiny mono code-comment label at the very top
    ("// 03 — set up profile") as a chapter marker.
  - V2: rounded geometric sans heavy CAPS for titles (black line + orange line + short orange underline bar);
    subtitles small bold sans, key word orange.
- **Colour = meaning**: red for the pain/negative, green for the fix/positive (V1); one accent colour only (V2 orange,
  V4 red, V3 yellow highlighter + blue link word).
- No outlines or drop shadows on the type (clean flat backgrounds make them unnecessary). Our current subtitles use a
  thick ink outline because they sit over a busy 3D scene: a headline style needs a calm area (sky, wall) behind it.

## 3. Subtitle / headline motion (measured from 15-20 fps frame strips)
- **Word-by-word build, ON the voice**: each word appears exactly when spoken and STAYS; the sentence accumulates line
  by line (V1, V3), or a short 1-4 word chunk replaces the previous chunk (V4).
- **Entry = fade-in, no bounce**: a word goes from ~20 % (pale grey / pale tint of its colour) to full in ~2-4 frames
  (70-130 ms at 30 fps; V3 a bit slower, ~200 ms), rising 2-4 px. No scale pop, no overshoot, no rotation. Our
  current captions pop with easeOutBack + scale 0.5 -> 1.06: far busier than any reference.
- **V3 karaoke grey**: a word can appear first in light grey and darken to black as it is said.
- **V2 karaoke colour**: the whole subtitle line is shown; the word being spoken turns orange, the rest stay black.
- **Highlighter (V3)**: AFTER the punch word has settled, the yellow bar wipes in left -> right behind it in ~12 frames
  (~0.4 s), ease-out.
- **Exit**: the whole block fades out together in ~2-3 frames at the end of the sentence (a beat of silence), then
  the next sentence starts empty. Never a word-by-word exit.
- **Section titles (V2)**: drop 10-15 px + fade in, the underline bar grows from the centre right after.

## 4. Character and object animation
- **V1 (flat 2D man)**: never still. Balancing idle: arms out, the body sways side to side, the rope under him sags
  and rebounds (secondary motion on the PROP, timed with the body). Phone in hand lowered when not in use. Big story
  beats are physical: he loses balance and falls on the negative word; arms up in a cheer on the win.
- **V4 (3D avatar)**: large, cropped at the bottom-right, gesturing toward the graphic (open palm), head nods on
  stresses; the graphic does the storytelling, the presenter "presents" it.
- **V3 (mascot sticker)**: a small mascot in the bottom-right corner swaps expression per beat (shock, sleepy "zzz",
  proud, confused) with a pop; it reacts, it never explains.
- **V2 (stick figures)**: almost no body animation; the meaning is in the props (tally marks drawn one per count,
  angry marks above a head, a second figure walks in from the edge).
- **Objects**: cards pop with a quick scale-in (3-4 frames) and a hard offset shadow (V2: black outline + solid
  shadow 4-6 px down-right, neo-brutal); a balance scale enters from below and settles with a damped tilt; grid tiles
  fill one by one; scene changes are a fast **vertical push** (old content slides up and out, new slides in from
  below, ~5 frames, ease-in-out) or a hard cut. V4's camera drifts slowly on the diorama and dollies out to reveal.

## 5. Applying it to our 3D films (proposals, to try one at a time)
1. **Headline captions at the top** (new `Headline.tsx`, opt-in per film): left-aligned at x 64, top ~230 (under the
   @lghomecare watermark), baseline-aligned mixed faces, word fade-in 3 f + 3 px rise, block fade-out 3 f at a pause;
   styles: base (small condensed), key (bold condensed caps), punch (huge heavy, red = pain / green = fix / LG red),
   quote (bold serif italic), highlight (yellow bar wipe, 12 f, after the word). Needs a calm upper frame: frame the
   3D shots with the wall/sky in the top 35 % and Aiman in the lower 60 %.
2. **Calm the bottom subtitles** when both are used: drop the easeOutBack pop for a 3 f fade + small rise.
3. **One metaphor per film** carried through every shot (e.g. a bill/receipt that shrinks to monthly blocks; the
   appliances as a row that fills 0/4 -> 4/4).
4. **Counters** synced to words, red stamps / X for "don't", a dimmed frame behind the ending cards.
5. **Never-still characters**: an idle sway + a prop that answers his motion (phone, the badge on its lanyard).

## Prototype 1 (2026-12-10): `Headline.tsx` on Hari 1 (sandbox film `hari-1h`, local only)
- `src/videos/hari-1h/Headline.tsx`: BLOCKS of tokens, one per spoken word, " / " = line break, prefix = style
  (^ key, ! red, + green, & blue, @ LG red, _ quote, = highlighter). Each line auto-shrinks to fit 800 px. A block stays
  until the next starts (hard replace when it follows straight on), else fades out 4 f, at most 30 f after its last word.
  Fonts are system fonts (Bahnschrift condensed, Segoe UI Black, Georgia bold italic): no font files to ship.
- Calm top: a paper band (rgba(247,244,238) 0.86 -> 0.74 at 520 px -> 0 at 820 px) while the headline is on, and the
  3D picture slides 190 px down with `cam.setViewOffset(1080,1920,0,-190,1080,1920)` (no camera rail edits; eases back
  over 24 f when the headline ends). Overlays on the right moved down (badge card 660, chips 700/840, compare 990).
- The bottom subtitles only come back for the brand closing lines (under the agent's card).
- Measured in the draft: pale -> full in 3 f, matches V1/V4. Waiting for the user's verdict before it goes into the
  lg-promo template.

## Next passes (to do)
- Measure exact frame counts per word entry at 60 fps on V3/V4 (single-frame strips) and the highlighter timing.
- Study V1's rope + fall timing frame by frame (anticipation, fall, recovery) and V4's presenter gestures.
- Study the scene-transition push of V3 and the stamp hits of V4 (scale 1.4 -> 1, rotation, shake?).
- Prototype `Headline.tsx` in a sandbox composition and compare side by side with V1/V4 stills.
