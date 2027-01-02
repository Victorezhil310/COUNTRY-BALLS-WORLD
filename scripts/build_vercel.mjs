import { cpSync, existsSync, mkdirSync, rmSync } from "node:fs";
import { join } from "node:path";

const root = process.cwd();
const outDir = join(root, "public");

if (existsSync(outDir)) {
  rmSync(outDir, { recursive: true, force: true });
}
mkdirSync(join(outDir, "static"), { recursive: true });
mkdirSync(join(outDir, "assets", "flags"), { recursive: true });
mkdirSync(join(outDir, "assets", "geo"), { recursive: true });

// Copy frontend assets
cpSync(join(root, "frontend", "index.html"), join(outDir, "index.html"));
cpSync(join(root, "frontend"), join(outDir, "static"), { recursive: true });

// Copy authentic SVG flags & Natural Earth + Historical Basemaps GeoJSONs (exclude large TTS binaries)
cpSync(join(root, "backend", "assets", "flags"), join(outDir, "assets", "flags"), { recursive: true });
cpSync(join(root, "backend", "assets", "geo"), join(outDir, "assets", "geo"), { recursive: true });

console.log("Built Vercel static bundle in public/ cleanly.");
