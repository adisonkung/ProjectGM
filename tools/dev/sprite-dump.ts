/**
 * Prints what the sprite optimizer (tools/sprites/optimize.py) needs to know about every file in public/sprites:
 * FX strips (frames in the file, frame size) and character sheets (grid) — JSON on stdout.
 * npm run sprites:dump > dist/sprite-dump.json
 */
import { battleSpriteFiles } from '../../src/app/battle/render/battle-assets';
import { KINDS } from '../../src/app/core/data/artifacts';
import { HEROES } from '../../src/app/core/data/heroes';
import { AnimDef, FRAME_MS, FX, IDLE_FRAME_MS, SHEETS } from '../../src/app/core/data/sprites';

declare const console: { log(s: string): void };
const out: Record<string, unknown> = {};
// what a fight can load today: older strips stay defined, but nothing shows them
const used = new Set([...battleSpriteFiles(Object.keys(SHEETS), KINDS), ...Object.entries(FX).filter(([n]) => n.startsWith('rg14-')).map(([, d]) => d.file)]);
for (const [name, d] of Object.entries(FX)) {
  const strip = d.stripFrames ?? d.frames;
  const prev = out[d.file] as { strip: number; names: string[] } | undefined;
  if (prev && prev.strip !== strip) throw new Error(`${d.file}: ${name} says ${strip} frames, another FX says ${prev.strip}`);
  out[d.file] = { kind: 'fx', strip, w: d.w, h: d.h, pixelated: !!d.pixelated, used: used.has(d.file), names: [...(prev?.names ?? []), name] };
}
// the sky island shows its heroes from films of their own (tools/sprites/isle.py)
const heroes = new Set(HEROES.map(h => h.sprite));
const row = (a: AnimDef, ms: number) => ({ row: a.row, seq: a.seq && !a.steps ? a.seq : Array.from({ length: a.frames }, (_, i) => i), ms: a.ms ?? ms });
for (const [file, d] of Object.entries(SHEETS)) {
  const { idle, walk } = d.anims;
  out[file] = { kind: 'sheet', cols: d.cols, rows: d.rows, cellW: d.cellW ?? 132, cellH: d.cellH ?? 100, pixelated: !!d.pixelated, idle: idle?.row,
    ...(heroes.has(file) && idle && walk ? { isle: { idle: row(idle, IDLE_FRAME_MS), walk: row(walk, FRAME_MS) } } : {}) };
}
console.log(JSON.stringify(out, null, 1));
