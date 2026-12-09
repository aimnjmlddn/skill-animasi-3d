// STANDARD captions of the lg-promo films (the user's choice, 2026-12-10; STYLE_STUDY.md): a top-left HEADLINE that builds
// word by word ON the voice and stays, in mixed faces on one baseline (small condensed connectors, bold condensed caps
// keys, huge heavy colour punch words, bold serif italic quotes, a yellow highlighter wiped in after a word); calm
// motion: each word fades in over 4 f with a 4 px rise, no bounce; at a pause the whole block fades out in 4 f.
// While it is on: a paper band calms the top of the frame and the 3D picture sits HEAD_SHIFT px lower (headShift() ->
// cam.setViewOffset in world.ts). The brand closing lines ("saya boleh bantu ... Jom follow ...") are left to the
// bottom subtitles under the agent's card. System fonts only (Bahnschrift, Segoe UI Black, Georgia: every Windows PC).
//
// A film keeps its blocks in src/videos/<slug>/headline.ts:
//   export const HL = makeHeadline(WORDS, [ "Nak ^LENGKAPKAN / =barang =elektrik / di rumah,", ... ]);
// one token per spoken word in order (checked against words.json: a stale block list throws), " / " breaks the line;
// prefix = style: (none) base · ^ key · ! punch red (the pain) · + punch green (the fix) · & punch blue · @ LG red ·
// _ quote · = highlight · ~ hidden (counted, not shown: words said under the opening title). "auto" instead of the list: blocks cut at punctuation / pauses, the longest word as key: a
// first draft to replace with the styled list.
import React from "react";

export type Word = { w: string; s: number; e: number };
type Sty = "base" | "key" | "red" | "green" | "blue" | "lg" | "quote" | "hl" | "hide";
type Tok = { text: string; sty: Sty; s: number };
type Block = { lines: { toks: Tok[]; k: number }[]; a: number; b: number; cut: boolean };
export type HeadlineData = { list: Block[]; end: number; words: number };

const PREFIX: Record<string, Sty> = { "^": "key", "!": "red", "+": "green", "&": "blue", "@": "lg", "_": "quote", "=": "hl", "~": "hide" };
/** font size (px) and a rough glyph width factor (for fitting a line into MAXW) */
const SIZE: Record<Sty, number> = { base: 56, key: 84, red: 124, green: 124, blue: 116, lg: 108, quote: 96, hl: 104, hide: 0 };
const WIDTH: Record<Sty, number> = { base: 0.44, key: 0.47, red: 0.7, green: 0.7, blue: 0.7, lg: 0.7, quote: 0.5, hl: 0.62, hide: 0 };
const MAXW = 800, GAP = 16;
export const HEAD_SHIFT = 190;
const bare = (w: string) => w.toLowerCase().replace(/[^a-z0-9-]/g, "");

/** index of the first word of the brand closing ("saya boleh bantu" before the last "Jom"; else that "Jom") */
const outroStart = (words: Word[]) => {
  let j = -1;
  for (let i = words.length - 1; i >= 0; i--) if (bare(words[i].w) === "jom") { j = i; break; }
  if (j < 0) return words.length;
  for (let i = j - 1; i >= 1; i--) if (bare(words[i].w) === "saya" && bare(words[i + 1]?.w ?? "") === "boleh") return i;
  return j;
};

/** a first draft: blocks cut after , . ? ! (3+ words), at a pause > 0.35 s or at 7 words; 3 words a line; longest = key */
const autoBlocks = (words: Word[]) => {
  const out: string[] = [];
  let cur: string[] = [];
  const flush = () => {
    if (!cur.length) return;
    const li = cur.reduce((m, w, i) => (w.length > cur[m].length ? i : m), 0);
    const toks = cur.map((w, i) => (i === li && w.length > 3 ? "^" + w.toUpperCase() : w));
    const lines: string[] = [];
    for (let i = 0; i < toks.length; i += 3) lines.push(toks.slice(i, i + 3).join(" "));
    out.push(lines.join(" / "));
    cur = [];
  };
  words.forEach((w, i) => {
    cur.push(w.w);
    const gap = i + 1 < words.length ? words[i + 1].s - w.e : 9;
    if ((/[,.?!]$/.test(w.w) && cur.length >= 3) || gap > 0.35 || cur.length >= 7) flush();
  });
  flush();
  return out;
};

export const makeHeadline = (WORDS: Word[], blocks: string[] | "auto", fps = 30): HeadlineData => {
  const n = outroStart(WORDS), spoken = WORDS.slice(0, n);
  const BL = blocks === "auto" ? autoBlocks(spoken) : blocks;
  const wf = spoken.map((w) => ({ s: Math.round(w.s * fps), e: Math.round(w.e * fps) }));
  let i = 0;
  const list: Block[] = [];
  for (const blk of BL) {
    const i0 = i;
    const lines = blk.split(" / ").map((ln) => {
      const toks = ln.split(" ").filter(Boolean).map((raw) => {
        const sty = PREFIX[raw[0]] ?? "base", text = PREFIX[raw[0]] ? raw.slice(1) : raw;
        if (i >= spoken.length) throw new Error(`headline: more tokens than the ${spoken.length} spoken words (before the closing) at "${text}"`);
        if (bare(text) !== bare(spoken[i].w)) throw new Error(`headline: token ${i} "${text}" but the voice says "${spoken[i].w}": update the blocks to words.json`);
        return { text, sty, s: wf[i++].s };
      });
      const shown = toks.filter((t) => t.sty !== "hide");
      const w = shown.reduce((acc, t) => acc + t.text.length * SIZE[t.sty] * WIDTH[t.sty], 0) + GAP * (shown.length - 1);
      return { toks: shown, k: Math.min(1, MAXW / Math.max(1, w)) };
    }).filter((ln) => ln.toks.length);
    if (lines.length) list.push({ lines, a: lines[0].toks[0].s - 2, b: wf[i - 1].e, cut: false });
    void i0;
  }
  if (i !== spoken.length) throw new Error(`headline: ${i} tokens for ${spoken.length} spoken words; next word "${spoken[i]?.w}"`);
  // a block stays until the next one begins (a hard replace when it follows straight on), at most 30 f after its last word
  list.forEach((p, k) => {
    const next = k + 1 < list.length ? list[k + 1].a - 1 : Infinity;
    p.cut = next < p.b + 10;
    p.b = Math.min(next, p.b + 30);
  });
  // the last block clears 10 f before the brand closing starts (the agent's card pops 8 f before "saya")
  if (list.length && n < WORDS.length) { const last = list[list.length - 1]; last.b = Math.max(last.a + 8, Math.min(last.b, Math.round(WORDS[n].s * fps) - 10)); last.cut = false; }
  return { list, end: list.length ? list[list.length - 1].b : -1, words: n };
};

/** px (of 1920) the 3D picture sits lower while the headline is on; eases back over 24 f after it.
 *  In world.ts after the camera is set: `const sh = headShift(HL, f); if (sh > 0.5) cam.setViewOffset(1080, 1920, 0, -sh, 1080, 1920); else cam.clearViewOffset();` */
export const headShift = (hl: HeadlineData, f: number) => {
  const u = Math.min(1, Math.max(0, (f - hl.end) / 24));
  return HEAD_SHIFT * (1 - u * u * (3 - 2 * u));
};

/** the calm paper band behind the headline (the references' flat top); under the overlays, over the 3D */
export const HeadlinePaper: React.FC<{ hl: HeadlineData; f: number }> = ({ hl, f }) =>
  f > hl.end + 12 ? null : (
    <div style={{ position: "absolute", inset: 0, opacity: Math.min(1, (hl.end + 12 - f) / 12),
      background: "linear-gradient(180deg, rgba(247,244,238,0.86) 0px, rgba(247,244,238,0.74) 520px, rgba(247,244,238,0) 820px)" }} />
  );

const INKC = "#1d2433";
const COL: Record<Sty, string> = { base: "#3a3f4b", key: INKC, red: "#d2372c", green: "#23955a", blue: "#2f6fd0", lg: "#a50034", quote: INKC, hl: INKC, hide: INKC };
const HEAVY = "'Segoe UI Black', 'Arial Black', sans-serif", COND = "Bahnschrift, 'Segoe UI', sans-serif";
const FAMILY: Record<Sty, React.CSSProperties> = {
  base: { fontFamily: COND, fontStretch: "condensed", fontWeight: 600 },
  key: { fontFamily: COND, fontStretch: "condensed", fontWeight: 700, letterSpacing: 0.5 },
  red: { fontFamily: HEAVY, fontWeight: 900, letterSpacing: -2 },
  green: { fontFamily: HEAVY, fontWeight: 900, letterSpacing: -2 },
  blue: { fontFamily: HEAVY, fontWeight: 900, letterSpacing: -2 },
  lg: { fontFamily: HEAVY, fontWeight: 900, letterSpacing: -2 },
  quote: { fontFamily: "Georgia, 'Times New Roman', serif", fontStyle: "italic", fontWeight: 700, letterSpacing: -1 },
  hl: { fontFamily: "'Segoe UI', sans-serif", fontWeight: 800, letterSpacing: -1.5 },
  hide: {},
};
/** a soft light halo so the dark type reads over the 3D wall (no outline: the references are flat) */
const HALO = "0 0 22px rgba(255,255,255,0.7), 0 0 6px rgba(255,255,255,0.6)";
const clamp01 = (x: number) => Math.max(0, Math.min(1, x));

const HWord: React.FC<{ t: Tok; f: number; k: number }> = ({ t, f, k }) => {
  const a = f - t.s, u = clamp01((a + 1) / 4);
  const style: React.CSSProperties = { ...FAMILY[t.sty], fontSize: Math.round(SIZE[t.sty] * k), color: COL[t.sty], lineHeight: 1.0, whiteSpace: "nowrap",
    opacity: a < 0 ? 0 : 0.15 + 0.85 * u, transform: `translateY(${4 * (1 - u) ** 2}px)`, display: "inline-block", textShadow: HALO };
  if (t.sty === "hl") {
    // the yellow bar wipes in left -> right behind the lower part of the word, after the word has settled
    const w = clamp01((a - 4) / 12), e = 1 - (1 - w) ** 3;
    Object.assign(style, { backgroundImage: "linear-gradient(#ffd23f, #ffd23f)", backgroundRepeat: "no-repeat", backgroundPosition: "0 92%",
      backgroundSize: `${(e * 100).toFixed(1)}% 40%`, padding: "0 6px", margin: "0 -6px" });
  }
  return <span style={style}>{t.text}</span>;
};

/** the headline at frame f: top-left, under the @lghomecare watermark (top 236 .. ~640) */
export const Headline: React.FC<{ hl: HeadlineData; f: number }> = ({ hl, f }) => {
  const p = hl.list.find((q) => f >= q.a && f <= q.b);
  if (!p) return null;
  const left = p.b - f, out = !p.cut && left < 4 ? left / 4 : 1;
  return (
    <div style={{ position: "absolute", left: 64, top: 236, width: MAXW + 40, display: "flex", flexDirection: "column", alignItems: "flex-start", gap: 6, opacity: out }}>
      {p.lines.map((ln, i) => (
        <div key={i} style={{ display: "flex", alignItems: "baseline", columnGap: GAP * ln.k }}>
          {ln.toks.map((t, j) => <HWord key={j} t={t} f={f} k={ln.k} />)}
        </div>
      ))}
    </div>
  );
};
