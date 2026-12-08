// Start a new LG promo film from the "lg-promo" template (the finished reference film src/videos/jalan +
// stories/jalan-3-13): same painted look, sets (street of terrace houses + bus stop, open-plan living room with TV,
// air-con, washer, fridge, sofa), Aiman, post chain, subtitles, music/SFX engine and the @lghomecare ending.
// usage: node scripts/new_film.mjs <slug> <CompositionId>     e.g. node scripts/new_film.mjs dapur-sejuk DapurShort
// Then: put the VO in stories/<slug>/voice/, fill stories/<slug>/BRIEF.md, follow "Next" printed at the end.
// The copy keeps Jalan's story as a placeholder (its words.json, shots, cast, captions) so it renders at once;
// rewrite story.ts (PLAN, CAMS, events), cast.ts stage(), Captions.tsx PHRASES and the overlays in Jalan.tsx.
import fs from "node:fs";
import path from "node:path";

const [slug, comp] = process.argv.slice(2);
if (!slug || !comp || !/^[a-z0-9-]+$/.test(slug) || !/^[A-Z][A-Za-z0-9]+$/.test(comp)) {
  console.error("usage: node scripts/new_film.mjs <slug a-z0-9-> <CompositionId PascalCase>"); process.exit(2);
}
const R = path.resolve(".");
const SRC = { code: "src/videos/jalan", story: "stories/jalan-3-13" };
const DST = { code: `src/videos/${slug}`, story: `stories/${slug}`, pub: `public/${slug}` };
for (const p of [DST.code, DST.story]) if (fs.existsSync(p)) { console.error(`${p} exists: pick another slug`); process.exit(1); }
for (const p of [SRC.code, SRC.story, "src/brand/Ending.tsx", "public/brand/outro-vo.wav"]) if (!fs.existsSync(p)) { console.error(`template missing: ${p}`); process.exit(1); }

const fix = (s) => s.replaceAll("stories/jalan-3-13", `stories/${slug}`).replaceAll("jalan-3-13/", `${slug}/`)
  .replaceAll('"jalan-3-13"', `"${slug}"`).replaceAll("scripts/jalan_events.ts", `stories/${slug}/audio/events.ts`);
const copyDir = (a, b, filter = () => true) => {
  fs.mkdirSync(b, { recursive: true });
  for (const e of fs.readdirSync(a, { withFileTypes: true })) {
    const pa = path.join(a, e.name), pb = path.join(b, e.name);
    if (!filter(pa, e)) continue;
    if (e.isDirectory()) copyDir(pa, pb, filter);
    else if (/\.(ts|tsx|py|md|json)$/.test(e.name)) fs.writeFileSync(pb, fix(fs.readFileSync(pa, "utf8")));
    else fs.copyFileSync(pa, pb);
  }
};

// 1. code
copyDir(SRC.code, DST.code);
// 2. story folder: placeholder words.json (Jalan's, so the copy renders now), the score, the events exporter, BRIEF + SCRIPT
fs.mkdirSync(`${DST.story}/voice`, { recursive: true });
fs.copyFileSync(`${SRC.story}/voice/words.json`, `${DST.story}/voice/words.json`);
fs.mkdirSync(`${DST.story}/audio`, { recursive: true });
fs.writeFileSync(`${DST.story}/audio/score.py`, fix(fs.readFileSync(`${SRC.story}/audio/score.py`, "utf8")));
fs.writeFileSync(`${DST.story}/audio/events.ts`, fix(fs.readFileSync("scripts/jalan_events.ts", "utf8"))
  .replace('"../src/videos/jalan/story"', `"../../../src/videos/${slug}/story"`)
  .replace(/^\/\/ Build \+ run:.*$/m, `// Build + run: npx esbuild stories/${slug}/audio/events.ts --bundle --platform=node --format=esm --outfile=out/${slug}/events.mjs; node out/${slug}/events.mjs > stories/${slug}/events.json`));
if (fs.existsSync("../../BRIEF.md")) fs.copyFileSync("../../BRIEF.md", `${DST.story}/BRIEF.md`);
fs.writeFileSync(`${DST.story}/SCRIPT.md`, `# "${slug}" — skrip v1 DRAF (${new Date().toISOString().slice(0, 10)})
Bahasa: Melayu
Format: promosi pendek menegak 9:16, 1080x1920, 30 fps; watak kartun dalam dunia 3D (templat lg-promo).
Suara: \`voice/voice.wav\` (+ VO penutup @lghomecare kalau tiada: scripts/add_outro.py)
Dialog: (ya/tidak; kalau ya, setiap baris "WATAK: ayat" dan lajur Siapa di bawah)
Ending: kad perkenalan + popup follow @lghomecare + watermark (WAJIB, src/brand/Ending.tsx)

| # | Beat | Siapa | Narasi / dialog | Gambar |
|---|------|-------|-----------------|--------|
| 1 | | | | |
| n-1 | Tawaran | AIMAN | saya boleh bantu uruskan dari A sampai Z. | Kad perkenalan muncul. |
| n | Ajakan | AIMAN | Jom follow saya sekarang untuk lebih banyak tips dan info menarik. | Popup follow, tangan tekan FOLLOW. |
`);
fs.mkdirSync(DST.pub, { recursive: true });
if (fs.existsSync("public/jalan-3-13/mix.wav")) fs.copyFileSync("public/jalan-3-13/mix.wav", `${DST.pub}/mix.wav`); // placeholder sound

// 3. register the composition
const rootP = "src/Root.tsx";
let root = fs.readFileSync(rootP, "utf8");
const imp = `import { JalanShort as ${comp}, JALAN_FRAMES as ${comp}_FRAMES } from "./videos/${slug}/Jalan";\n`;
root = root.replace(/(export const Root)/, `${imp}$1`);
if (!/\r?\n  <\/>\r?\n\);/.test(root)) { console.error("Root.tsx: closing '  </>' not found: register the composition by hand"); process.exit(1); }
root = root.replace(/(\r?\n  <\/>\r?\n\);)/, `\n  <Composition id="${comp}" component={${comp}} durationInFrames={${comp}_FRAMES} fps={30} width={1080} height={1920} />$1`);
fs.writeFileSync(rootP, root);

console.log(`new film "${slug}" -> composition ${comp}
  ${DST.code}/      (copy of the reference film: sets, Aiman, post chain, subtitles, brand ending)
  ${DST.story}/     BRIEF.md, SCRIPT.md, voice/words.json (PLACEHOLDER = Jalan's), audio/score.py + events.ts
  ${DST.pub}/       mix.wav (PLACEHOLDER = Jalan's)
Next:
  1. VO -> ${DST.story}/voice/voice.wav (48 kHz mono 16-bit); python scripts/add_outro.py ... if it has no "Jom follow" closing
  2. SCRIPT.md table from the brief; words.json with words_from_voice.py (cartoon-3d-short templates/scripts)
  3. rewrite story.ts PLAN/CAMS/events, cast.ts stage(), Captions.tsx PHRASES, overlays in Jalan.tsx
  4. stills -> preview in Studio -> (user: "boleh render") -> fx_gate.mjs + render_final.mjs --scale 1
  5. events.json (audio/events.ts) -> python ${DST.story}/audio/score.py`);
