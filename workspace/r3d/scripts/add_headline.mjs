// Put the STANDARD top-left headline captions (src/lib/Headline.tsx, STYLE_STUDY.md) into an lg-promo film made from
// the jalan or hari-1 template. new_film.mjs runs it on every new film; run it by hand on an older film.
// usage: node scripts/add_headline.mjs <slug>
//   - writes src/videos/<slug>/headline.ts (BLOCKS = "auto": a first draft; replace it with the styled block list)
//   - Jalan.tsx: paper band over the 3D, the headline, the bottom subtitles only after it (the brand closing lines),
//     drops the opening TopTitle (the headline says it)
//   - world.ts: the 3D picture sits HEAD_SHIFT px lower while the headline is on (view offset, the rails are untouched)
//   - hari-1 overlays: the badge, chips and comparison card moved below a three-line headline
// Safe to run twice (it stops when the film already has it).
import fs from "node:fs";

export function addHeadline(slug, log = console.log) {
  const dir = `src/videos/${slug}`, J = `${dir}/Jalan.tsx`, W = `${dir}/world.ts`, H = `${dir}/headline.ts`;
  for (const p of [J, W, `${dir}/Captions.tsx`]) if (!fs.existsSync(p)) throw new Error(`add_headline: ${p} missing`);
  // patch with LF line ends, write back with the file's own (Windows checkouts may have CRLF)
  const read = (p) => { const t = fs.readFileSync(p, "utf8"); return { t: t.replace(/\r\n/g, "\n"), crlf: t.includes("\r\n") }; };
  const write = (p, t, crlf) => fs.writeFileSync(p, crlf ? t.replace(/\n/g, "\r\n") : t);
  const RJ = read(J), RW = read(W);
  let jal = RJ.t, wor = RW.t;
  if (jal.includes("lib/Headline")) { log(`add_headline: ${slug} already has the headline`); return; }
  const story = fs.readFileSync(`${dir}/Captions.tsx`, "utf8").match(/"(\.\.\/\.\.\/\.\.\/stories\/[^"]+\/voice\/words\.json)"/);
  if (!story) throw new Error("add_headline: no words.json import in Captions.tsx");
  const must = (s, a, b, what) => { if (!s.includes(a)) throw new Error(`add_headline: anchor not found (${what}): patch by hand`); return s.replace(a, b); };

  if (!fs.existsSync(H)) fs.writeFileSync(H, `// The headline captions of this film (src/lib/Headline.tsx has the rules): one token per spoken word up to the brand
// closing, " / " breaks a line; prefix = style: (none) base · ^ key (bold condensed caps) · ! punch red (the pain) ·
// + punch green (the fix) · & punch blue · @ LG red · _ quote (bold serif italic) · = highlight (yellow bar).
// "auto" = a first draft cut at punctuation; replace it with the styled list (a stale list throws with the word).
import WORDS from "${story[1]}";
import { makeHeadline, Word } from "../../lib/Headline";

export const BLOCKS: string[] | "auto" = "auto";
export const HL = makeHeadline(WORDS as Word[], BLOCKS);
`);
  jal = must(jal, `import { Captions } from "./Captions";`, `import { Captions } from "./Captions";\nimport { Headline, HeadlinePaper } from "../../lib/Headline";\nimport { HL } from "./headline";`, "Captions import");
  jal = must(jal, `alpha={l.alpha} />)}\n`, `alpha={l.alpha} />)}\n      <HeadlinePaper hl={HL} f={f} />\n`, "shot layers");
  jal = must(jal, `      <Captions f={f} />`, `      <Headline hl={HL} f={f} />\n      {f > HL.end && <Captions f={f} />}`, "Captions");
  if (jal.includes("      <TopTitle f={f} />\n")) jal = jal.replace("      <TopTitle f={f} />\n", "") + "void TopTitle; // the headline opens the film now\n";
  // hari-1 overlays: below a three-line headline (top 236 .. ~640)
  const moves = [
    ['x={560} y={500} w={470} icon="bolt"', 'x={560} y={700} w={470} icon="bolt"'],
    ['x={560} y={640} w={470} icon="wrench" col={GREEN} text="Jaga', 'x={560} y={840} w={470} icon="wrench" col={GREEN} text="Jaga'],
    ["top: f0 ? 790 : 790,", "top: 990,"],
    ["height: 470 * Math.min(1, s)", "height: 660 * Math.min(1, s)"],
    ['position: "absolute", left: 0, top: 470, width: 400, height: 560', 'position: "absolute", left: 0, top: 660, width: 400, height: 560'],
  ];
  let moved = 0;
  for (const [a, b] of moves) if (jal.includes(a)) { jal = jal.replace(a, b); moved++; }
  write(J, jal, RJ.crlf);

  // Captions.tsx: the bottom subtitles now only carry the brand closing: keep its phrases from "saya boleh bantu" on
  // and start counting words at the closing (HL.words)
  const CP = `${dir}/Captions.tsx`, RC = read(CP);
  let cap = RC.t;
  const m = cap.match(/const PHRASES = \[\n([\s\S]*?)\n\];/), k = m ? m[1].split("\n").findIndex((l) => l.includes('"saya boleh bantu')) : -1;
  if (m && k >= 0 && cap.includes("  let i = 0;")) {
    cap = cap.replace(m[0], `const PHRASES = [ // the brand closing only: the headline (headline.ts) carries everything before it\n${m[1].split("\n").slice(k).join("\n")}\n];`)
      .replace("  let i = 0;", "  let i = HL.words; // the words before the closing are the headline's")
      .replace(/(import WORDS from [^\n]+\n)/, `$1import { HL } from "./headline";\n`);
    write(CP, cap, RC.crlf);
  } else log("add_headline: Captions.tsx not trimmed (no 'saya boleh bantu' phrase or no 'let i = 0'): trim PHRASES to the closing by hand");

  const cam = "cam.fov = c.fov; cam.near = 0.15; cam.far = 1500; cam.updateProjectionMatrix(); cam.updateMatrixWorld();";
  wor = must(wor, cam, `${cam}
    // headline: the picture sits lower (a view offset, no camera move) so the top third stays calm for the words
    const sh = headShift(HL, f);
    if (sh > 0.5) cam.setViewOffset(1080, 1920, 0, -sh, 1080, 1920); else cam.clearViewOffset();`, "camera in world.ts");
  wor = `import { headShift } from "../../lib/Headline";\nimport { HL } from "./headline";\n` + wor;
  write(W, wor, RW.crlf);
  log(`add_headline: ${slug}: headline.ts (BLOCKS "auto"), Jalan.tsx, world.ts${moved ? `, ${moved} overlay moves` : ""}`);
}

if (process.argv[1] && process.argv[1].replace(/\\/g, "/").endsWith("scripts/add_headline.mjs")) {
  const slug = process.argv[2];
  if (!slug) { console.error("usage: node scripts/add_headline.mjs <slug>"); process.exit(2); }
  addHeadline(slug);
}
