// Start a new LG promo film from the "lg-promo" template (a finished reference film: src/videos/jalan +
// stories/jalan-3-13, or with --from hari-1 src/videos/hari-1 + stories/hari-1): same painted look, sets (street of terrace houses + bus stop, open-plan living room with TV,
// air-con, washer, fridge, sofa), Aiman, post chain, subtitles, music/SFX engine and the @lghomecare ending.
// usage: node scripts/new_film.mjs <slug> <CompositionId> [--from <film>] [--no-headline]   e.g. node scripts/new_film.mjs dapur-sejuk DapurShort
//   --from jalan (default): "Jalan 3-13", a narrated film: street + bus stop, living room with TV and sofa
//   --from hari-1: "Hari 1", Aiman TALKS to the lens (monologue: mouth + hands on every word), the empty living room
//     whose four appliances pop up, the kitchen (counter, sink, hob + hood, LG water purifier, fridge), badge / chips /
//     comparison / Follow-button overlays, thumbs-up pose. Best start for Aiman's "Hari N" talking series.
// Then: put the VO in stories/<slug>/voice/, fill stories/<slug>/BRIEF.md, follow "Next" printed at the end.
// The copy keeps Jalan's story as a placeholder (its words.json, shots, cast, captions) so it renders at once;
// rewrite story.ts (PLAN, CAMS, events), cast.ts stage(), Captions.tsx PHRASES and the overlays in Jalan.tsx.
import fs from "node:fs";
import path from "node:path";
import { addHeadline } from "./add_headline.mjs";

const argv0 = process.argv.slice(2), noHead = argv0.includes("--no-headline"), argv = argv0.filter((a) => a !== "--no-headline"), fi = argv.indexOf("--from");
const from = fi >= 0 ? argv.splice(fi, 2)[1] : "jalan";
const [slug, comp] = argv;
const FROM = { jalan: { code: "src/videos/jalan", story: "stories/jalan-3-13", slug: "jalan-3-13" }, "hari-1": { code: "src/videos/hari-1", story: "stories/hari-1", slug: "hari-1" } }[from];
if (!FROM) { console.error(`--from: jalan or hari-1`); process.exit(2); }
if (!slug || !comp || !/^[a-z0-9-]+$/.test(slug) || !/^[A-Z][A-Za-z0-9]+$/.test(comp)) {
  console.error("usage: node scripts/new_film.mjs <slug a-z0-9-> <CompositionId PascalCase>"); process.exit(2);
}
const R = path.resolve(".");
const SRC = { code: FROM.code, story: FROM.story };
const DST = { code: `src/videos/${slug}`, story: `stories/${slug}`, pub: `public/${slug}` };
for (const p of [DST.code, DST.story]) if (fs.existsSync(p)) { console.error(`${p} exists: pick another slug`); process.exit(1); }
for (const p of [SRC.code, SRC.story, "src/brand/Ending.tsx", "public/brand/outro-vo.wav"]) if (!fs.existsSync(p)) { console.error(`template missing: ${p}`); process.exit(1); }

const fix = (s) => s.replaceAll(`stories/${FROM.slug}`, `stories/${slug}`).replaceAll(`${FROM.slug}/`, `${slug}/`)
  .replaceAll(`"${FROM.slug}"`, `"${slug}"`).replaceAll("scripts/jalan_events.ts", `stories/${slug}/audio/events.ts`);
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

// 1. code (+ the standard top-left headline captions, src/lib/Headline.tsx; --no-headline keeps the old bottom subtitles only)
copyDir(SRC.code, DST.code);
if (!noHead) addHeadline(slug);
// 2. story folder: placeholder words.json (Jalan's, so the copy renders now), the score, the events exporter, BRIEF + SCRIPT
fs.mkdirSync(`${DST.story}/voice`, { recursive: true });
fs.copyFileSync(`${SRC.story}/voice/words.json`, `${DST.story}/voice/words.json`);
fs.mkdirSync(`${DST.story}/audio`, { recursive: true });
fs.writeFileSync(`${DST.story}/audio/score.py`, fix(fs.readFileSync(`${SRC.story}/audio/score.py`, "utf8")));
const evSrc = fs.existsSync(`${SRC.story}/audio/events.ts`) ? `${SRC.story}/audio/events.ts` : "scripts/jalan_events.ts";
fs.writeFileSync(`${DST.story}/audio/events.ts`, fix(fs.readFileSync(evSrc, "utf8"))
  .replace('"../src/videos/jalan/story"', `"../../../src/videos/${slug}/story"`)
  .replace(`"../../../src/videos/${FROM.slug}/story"`, `"../../../src/videos/${slug}/story"`)
  .replace(/^\/\/ Build \+ run:.*$/m, `// Build + run: npx esbuild stories/${slug}/audio/events.ts --bundle --platform=node --format=esm --outfile=out/${slug}/events.mjs; node out/${slug}/events.mjs > stories/${slug}/events.json`));
if (fs.existsSync("../../BRIEF.md")) fs.copyFileSync("../../BRIEF.md", `${DST.story}/BRIEF.md`);
fs.writeFileSync(`${DST.story}/SCRIPT.md`, `# "${slug}" — skrip v1 DRAF (${new Date().toISOString().slice(0, 10)})
Bahasa: Melayu
Format: promosi pendek menegak 9:16, 1080x1920, 30 fps; watak kartun dalam dunia 3D (templat lg-promo).
Suara: \`voice/voice.wav\` (+ VO penutup @lghomecare kalau tiada: scripts/add_outro.py)
Dialog: (ya/tidak; kalau ya, setiap baris "WATAK: ayat" dan lajur Siapa di bawah)
Ending: kad perkenalan + popup follow @lghomecare + watermark (WAJIB, src/brand/Ending.tsx)

## Semakan brief (isi SEBELUM bina; tanda setiap baris dengan stills SEBELUM preview)
Satu baris setiap benda visual yang brief sebut, ikut scene; aksi tepat seperti ditulis (angguk = angguk), objek yang
disebut mesti nampak jelas, perubahan keadaan mesti nampak di skrin, aksi berterusan sepanjang baris dialognya.
Lajur Scene = S1, S2 ... (BUKAN nombor: words_from_voice.py membaca setiap baris "| <nombor> |" sebagai beat).
| Scene | Brief minta (perkataan brief) | Frame | Ada? |
|---|---|---|---|
| S1 | | | |
| Catatan | Tajuk atas skrin / jeda watak / nada suara | | |
| Durasi | (brief) vs (sebenar) | | |

| # | Beat | Narasi | Siapa | Gambar |
|---|------|--------|-------|--------|
| 1 | | | | |
| n-1 | Tawaran | saya boleh bantu uruskan dari A sampai Z. | AIMAN | Kad perkenalan muncul. |
| n | Ajakan | Jom follow saya sekarang untuk lebih banyak tips dan info menarik. | AIMAN | Popup follow, tangan tekan FOLLOW. |
`);
fs.mkdirSync(DST.pub, { recursive: true });
if (fs.existsSync(`public/${FROM.slug}/mix.wav`)) fs.copyFileSync(`public/${FROM.slug}/mix.wav`, `${DST.pub}/mix.wav`); // placeholder sound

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
  ${DST.story}/     BRIEF.md, SCRIPT.md, voice/words.json (PLACEHOLDER = the source film's), audio/score.py + events.ts
  ${DST.pub}/       mix.wav (PLACEHOLDER = the source film's)
Next:
  1. VO -> ${DST.story}/voice/voice.wav (48 kHz mono 16-bit); python scripts/add_outro.py ... if it has no "Jom follow" closing
  2. SCRIPT.md table from the brief; words.json with words_from_voice.py (cartoon-3d-short templates/scripts)
  3. rewrite story.ts PLAN/CAMS/events, cast.ts stage(), headline.ts BLOCKS (styled, from "auto"), Captions.tsx PHRASES
     (only the brand closing shows at the bottom), overlays in Jalan.tsx (keep the top 236..640 for the headline)
  4. stills -> preview in Studio -> (user: "boleh render") -> fx_gate.mjs + render_final.mjs --scale 1
  5. events.json (audio/events.ts) -> python ${DST.story}/audio/score.py`);
