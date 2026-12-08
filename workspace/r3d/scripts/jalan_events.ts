// Prints the frame of every story event of "Jalan 3-13" as JSON, for the soundtrack script (stories/jalan-3-13/audio).
// Build + run: npx esbuild scripts/jalan_events.ts --bundle --platform=node --format=esm --outfile=out/jalan/events.mjs; node out/jalan/events.mjs
import * as S from "../src/videos/jalan/story";

const pick: Record<string, unknown> = {};
for (const [k, v] of Object.entries(S)) if (typeof v === "number") pick[k] = v;
pick.SHOTS = S.SHOTS.map((s: { id: number; a: number; b: number }) => ({ id: s.id, a: s.a, b: s.b }));
pick.SH = S.SH;
console.log(JSON.stringify(pick, null, 1));
