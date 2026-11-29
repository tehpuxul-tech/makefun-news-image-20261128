// news-image-20261128 — entrypoint.
//
// The poster is drawn by draw.py (Pillow) at build time and shipped as
// entry.png. This program is the part that runs in the grader: it checks
// the shipped image is a whole 1024x1024 PNG under the 1 MiB cap, prints
// the manifest of the 35 dated stories it carries, and copies it to the
// output directory. No network, no dependencies, deterministic: a copy
// always writes the same bytes it read.
//
// Usage:  MAKEFUN_OUTPUT_DIR=out node main.ts
//         (without the variable it writes ./out/entry.png)

import { copyFileSync, existsSync, mkdirSync, readFileSync, statSync } from "node:fs";
import { createHash } from "node:crypto";
import { dirname, join } from "node:path";
import { fileURLToPath } from "node:url";

const DATE = "2026-11-28";
const DAY = "Saturday 28 November 2026";
const EXPECTED_SIZE = 1024;
const MAX_BYTES = 1048576;

// The 35 stories on the poster: category, headline, detail. Every one
// happened, or was first reported, on 28 November 2026; claims are
// labelled CLAIM in the text itself.
type Story = { cat: string; head: string; detail: string };

const STORIES: Story[] = [
  { cat: "UKRAINE WAR", head: "Russia launches 162 drones overnight", detail: "Ukraine downs 141; Kyiv, Nizhyn and Zaporizhzhia hit" },
  { cat: "UKRAINE WAR", head: "Daylight drone strike hits Kyiv", detail: "1 woman killed, 4+ wounded; power and water at risk" },
  { cat: "UKRAINE WAR", head: "Nizhyn toll confirmed: 7 killed, 7 hurt", detail: "Rescue ends after overnight strike on Chernihiv town" },
  { cat: "UKRAINE WAR", head: "Russia claims 1,246 drones downed", detail: "CLAIM — Moscow's figure, not independently verified" },
  { cat: "UKRAINE WAR", head: "Zaporizhzhia hit by 700+ strikes", detail: "1 killed, 5 injured across the front-line region" },
  { cat: "UKRAINE WAR", head: "Kursk: 2 killed in drone attacks", detail: "Ukrainian drones strike Russia's border region" },
  { cat: "UKRAINE WAR", head: "Novoshakhtinsk refinery hit again", detail: "Second strike on the Rostov plant in a week" },
  { cat: "UKRAINE WAR", head: "Samara oil station ablaze", detail: "Fire at pumping station after overnight strike" },
  { cat: "UKRAINE WAR", head: "Moscow airports restricted", detail: "Flights held at Vnukovo and Domodedovo amid alerts" },
  { cat: "UKRAINE WAR", head: "Power back for 100,000 Kyiv homes", detail: "DTEK crews restore supply after overnight blackouts" },
  { cat: "DIPLOMACY", head: "Abu Dhabi talks end with no deal", detail: "Three days of talks close; envoys move on to Moscow" },
  { cat: "DIPLOMACY", head: "US envoys fly to Moscow", detail: "Washington pushes its peace plan after Abu Dhabi" },
  { cat: "DIPLOMACY", head: "Zelenskyy: US 'not sure' on bases", detail: "President says Washington doubts US bases in Ukraine" },
  { cat: "DIPLOMACY", head: "Libya strike 'not coordinated'", detail: "Zelenskyy tells Meloni allies were not consulted" },
  { cat: "MIDDLE EAST", head: "Houthi cruise missile downed", detail: "Saudi defences intercept missile aimed at Riyadh" },
  { cat: "MIDDLE EAST", head: "Ballistic missile intercepted", detail: "Second Houthi missile stopped over Al-Shuqaiq" },
  { cat: "MIDDLE EAST", head: "Houthis claim airport strikes", detail: "CLAIM — group says it hit King Khalid Airport, Jazan" },
  { cat: "MIDDLE EAST", head: "Sanaa strike wounds 15", detail: "Houthi-run media blame a strike on the capital" },
  { cat: "MIDDLE EAST", head: "Iran claims tankers retaken", detail: "CLAIM — US Central Command calls it 'a fabricated lie'" },
  { cat: "GAZA", head: "MSF clinic strike kills 2 staff", detail: "Charity's Gaza death toll reaches 17 since war began" },
  { cat: "GAZA", head: "One killed in Gaza City strike", detail: "Saturday strike wounds several near al-Shifa" },
  { cat: "GAZA", head: "Gaza toll: 1,705 since ceasefire", detail: "Health Ministry figures, re-reported Sat; 74,772 total" },
  { cat: "ASIA", head: "Kunar school blast kills 10", detail: "Revised toll: 110 wounded in Afghan classroom blast" },
  { cat: "ASIA", head: "Taiwan votes in local elections", detail: "22 cities and counties choose mayors and councils" },
  { cat: "ASIA", head: "Taiwan backs nuclear power", detail: "Referendum passes with 61.99% voting yes" },
  { cat: "ASIA", head: "China sends 33 planes at Taiwan", detail: "8 warships also tracked near the island" },
  { cat: "AUSTRALIA", head: "Victoria turns to the Coalition", detail: "Landslide ends 12 years of Labor rule" },
  { cat: "AUSTRALIA", head: "Premier-elect: first woman", detail: "Jess Wilson wins; Labor's Carroll loses his seat" },
  { cat: "EUROPE", head: "Spain votes on Sunday", detail: "Final polls put PP ahead, Vox in third" },
  { cat: "MARKETS", head: "Black Friday: $13.1bn online", detail: "Adobe: US online sales up 11.1% on last year" },
  { cat: "MARKETS", head: "Oil: Brent $90.84, WTI $83.08", detail: "Brent February contract; WTI at $83.08" },
  { cat: "MARKETS", head: "Gold holds at $3,668.50", detail: "Spot gold quoted at $3,668.50 on Saturday" },
  { cat: "CLIMATE", head: "Piura drowns in record rain", detail: "143mm in 24 hours; 2,000 families hit in Peru" },
  { cat: "CLIMATE", head: "Ecuador floods kill 34", detail: "47,000 affected as El Nino rivers burst banks" },
  { cat: "AMERICAS", head: "Ecuador vote disrupted by floods", detail: "Polling stations moved in five provinces" },
];

function fail(message: string): never {
  console.error(`error: ${message}`);
  process.exit(1);
}

// Read the PNG header: magic bytes, then the IHDR chunk's dimensions.
function readPngInfo(buf: Buffer): { width: number; height: number } {
  const magic = Buffer.from([0x89, 0x50, 0x4e, 0x47, 0x0d, 0x0a, 0x1a, 0x0a]);
  if (buf.length < 33 || !buf.subarray(0, 8).equals(magic)) {
    fail("entry.png is not a PNG (bad magic bytes)");
  }
  if (buf.toString("ascii", 12, 16) !== "IHDR") {
    fail("entry.png has no IHDR chunk where one is expected");
  }
  return {
    width: buf.readUInt32BE(16),
    height: buf.readUInt32BE(20),
  };
}

function sha256(buf: Buffer): string {
  return createHash("sha256").update(buf).digest("hex");
}

function main(): void {
  const here = dirname(fileURLToPath(import.meta.url));
  const src = join(here, "entry.png");
  if (!existsSync(src)) fail(`entry.png not found next to main.ts (${src})`);

  const buf = readFileSync(src);
  if (buf.length > MAX_BYTES) {
    fail(`entry.png is ${buf.length} bytes, over the ${MAX_BYTES} byte cap`);
  }
  const { width, height } = readPngInfo(buf);
  if (width !== EXPECTED_SIZE || height !== EXPECTED_SIZE) {
    fail(`entry.png is ${width}x${height}, expected ${EXPECTED_SIZE}x${EXPECTED_SIZE}`);
  }

  const outDir = process.env.MAKEFUN_OUTPUT_DIR ?? join(process.cwd(), "out");
  mkdirSync(outDir, { recursive: true });
  const dest = join(outDir, "entry.png");
  copyFileSync(src, dest);
  const written = statSync(dest).size;
  if (written !== buf.length) fail("copied file size differs from source");

  console.log(`${DAY} — ${STORIES.length} stories`);
  const cats = [...new Set(STORIES.map((s) => s.cat))];
  console.log(`beats: ${cats.join(", ")}`);
  for (const s of STORIES) console.log(`  [${s.cat}] ${s.head} — ${s.detail}`);
  console.log(`entry.png: ${width}x${height}, ${buf.length} bytes, sha256 ${sha256(buf)}`);
  console.log(`wrote ${dest}`);
}

main();
