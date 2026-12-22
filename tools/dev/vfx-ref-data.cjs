// Sheet, clip and FX definitions the VFX samples need (tools/sprites/vfx_ref_samples.py), straight from the game data.
// npx tsc -p tsconfig.sim.json && node tools/dev/vfx-ref-data.cjs > <data.json>
const path = require('path');
const D = path.join(__dirname, '../../dist/sim/src/app/core/data');
const s = require(path.join(D, 'sprites.js'));
const { HERO_DEFINITIONS } = require(path.join(D, 'hero-skills.js'));
const sheets = {};
for (const [f, clip] of [['hero-raven.png', 'skill2'], ['hero-sylvara.png', 'skill2'], ['hero-linxue.png', 'skill2'], ['hero-sylas.png', 'ult'],
  ['hero-kael.png'], ['enemy-fa-alpha-wolf.png'], ['enemy-ancient-forge-guardian.png']]) {
  const d = s.SHEETS[f];
  const a = { idle: d.anims.idle, hurt: d.anims.hurt };
  if (clip) a[clip] = d.anims[clip];
  if (d.casts?.core) a.core = d.casts.core;
  sheets[f] = { cols: d.cols, rows: d.rows, cellW: d.cellW ?? 132, cellH: d.cellH ?? 100, displayScale: d.displayScale, pixelated: d.pixelated, anims: a };
}
const fx = {};
for (const [n, d] of Object.entries(s.FX)) {
  if (!/^(rv-s2|sy2-s2|sw-s2|lx-s2|sy-ult|forge-core)/.test(n)) continue;
  const owner = { rv: 'raven', sy2: 'sylvara', sw: 'sylvara', lx: 'linxue', sy: 'sylas' }[n.split('-')[0]];
  fx[n] = { ...d, off: s.fxOffset(n, owner && `hero-${owner}.png`) };
}
const sylas = HERO_DEFINITIONS.sylas;
const ult = (sylas.kit ?? sylas).ult;
console.log(JSON.stringify({ sheets, fx, sylasSpeed: ult.projectileSpeed ?? 1 }));
