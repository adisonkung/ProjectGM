// Real sprite-lab playback of the five reference-inspired effects, frozen page clock for exact times.
// VFX_URL=http://127.0.0.1:4210 [VFX_RENDER=dom] node tools/dev/vfx-ref-browser.cjs <out dir> [case]
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], only = process.argv[3], render = process.env.VFX_RENDER || 'pixi';
const base = process.env.VFX_URL || 'http://127.0.0.1:4200';
// query, action, sample times (ms), placement of the target [r, c] relative to the default one (optional)
const CASES = {
  raven: ['hero=raven&distance=1&enemy=alpha_wolf', 'skill2', [300, 470, 540, 620, 760, 940]],
  sylvara: ['hero=sylvara&distance=4&enemy=alpha_wolf', 'skill2', [760, 900, 1300, 2200, 3000, 3600]],
  square: ['hero=sylvara&distance=4&enemy=forest_slime&formation=square', 'skill2', [800, 2200]],
  linxue: ['hero=linxue&distance=3&bg=misty-1', 'skill2', [250, 520, 660, 760, 1000, 1500]],
  sylas: ['hero=sylas&distance=4&enemy=alpha_wolf&bg=twilight-1', 'ult', [1000, 1650, 1800, 1880, 1980, 2200]],
  sylasLane: ['hero=sylas&distance=4&enemy=alpha_wolf&bg=twilight-1', 'ult', [1650, 1800, 1880, 1980], 1],
  guardian: ['monster=ancient_forge_guardian&bg=equipment-hunt&distance=4', 'forge_core_detonation', [300, 650, 950, 1080, 1250, 1700]],
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const report = {};
  const run = async name => {
    const [query, action, times, lane] = CASES[name];
    const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 1 });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(base);
    await page.waitForURL('**/welcome');
    await page.locator('#isle-name').fill('VfxReview');
    await page.waitForTimeout(500);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/home');
    await page.goto(`${base}/sprite-lab?render=${render}&combat=1&${query}`);
    await page.locator('app-sprite-lab').waitFor();
    await page.waitForTimeout(2500);
    const lab = fn => page.evaluate(fn);
    if (lane) await page.evaluate(d => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); const u = c.units()[1]; c.place(u.id, { r: u.r + d, c: u.c }); }, lane);
    const id = await page.evaluate(a => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); const list = c.actions(); return (list.find(x => x.id === a) ?? list.find(x => (x.label + JSON.stringify(x)).toUpperCase().includes(a.replaceAll('_', ' ').toUpperCase())))?.id ?? JSON.stringify(list); }, action);
    const play = () => page.evaluate(a => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.speed.set(1); c.loop.set(false); c.play(a); }, id);
    await play();                                 // warm every strip once
    await page.waitForTimeout(5000);
    await page.clock.install();
    await page.clock.pauseAt(await page.evaluate(() => Date.now() + 5000));
    await play();
    let at = 0;
    const shots = [];
    for (const t of times) {
      await page.clock.runFor(t - at);
      at = t;
      const state = await lab(() => { const c = ng.getComponent(document.querySelector('app-sprite-lab')), b = ng.getComponent(document.querySelector('app-board')); return { pixi: b.pixiLive(), fx: c.fx().map(f => `${f.name}${f.angle ? '@' + Math.round(f.angle) : ''}`), bolts: c.projectiles().length }; });
      await page.locator('.stage').screenshot({ path: `${out}/${name}-${t}.jpg`, type: 'jpeg', quality: 88 });
      shots.push({ t, ...state });
    }
    await page.clock.runFor(6000);
    const left = await lab(() => ng.getComponent(document.querySelector('app-sprite-lab')).fx().map(f => f.name));
    report[name] = { action: id, errors, left, shots };
    await page.close();
  };
  const names = Object.keys(CASES).filter(n => !only || only.split(',').includes(n));
  for (let i = 0; i < names.length; i += 2) await Promise.all(names.slice(i, i + 2).map(n => run(n).catch(e => { report[n] = { failed: String(e).slice(0, 400) }; })));
  await browser.close();
  fs.writeFileSync(`${out}/report-${render}.json`, JSON.stringify(report, null, 1));
  for (const [n, r] of Object.entries(report)) console.log(n, r.failed ?? JSON.stringify({ action: r.action, errors: r.errors, left: r.left, shots: r.shots.map(s => [s.t, s.pixi, s.bolts, ...s.fx]) }));
})();
