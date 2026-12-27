// The weekly Regulus fight for real, to the end: which attacks and impacts were painted, page errors, one picture of each, frame times.
// VFX_URL=http://127.0.0.1:4302 [RENDER=pixi] [SIZE=1440x860] node tools/dev/vfx-regulus-battle.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4302', render = process.env.RENDER || 'pixi';
const [width, height] = (process.env.SIZE || '1440x860').split('x').map(Number);
const WANT = { lance: 1.95, rain: 3.12, barrage: 3.2, blade: .95 };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width, height } });
  const errors = [], failed = [];
  page.on('pageerror', e => errors.push(e.message));
  page.on('response', r => { if (r.status() >= 400 && r.url().startsWith(base)) failed.push(r.url()); });
  await page.goto(`${base}/welcome`);
  await page.locator('#isle-name').fill('VfxReview');
  await page.waitForTimeout(500);
  await page.locator('button[type=submit]').click();
  await page.waitForURL('**/home');
  await page.evaluate(() => {
    for (const k of Object.keys(localStorage)) {
      let s; try { s = JSON.parse(localStorage[k]); } catch { continue; }
      const g = s?.heroes ? s : s?.state;
      if (!g?.heroes || !g.team) continue;
      for (const h of g.heroes) { h.level = 10; h.star = 6; }
      localStorage[k] = JSON.stringify(s);
    }
  });
  await page.goto(`${base}/battle?raid=normal&go=1&render=${render}`);
  await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 90000 });
  await page.evaluate(() => {
    const c = ng.getComponent(document.querySelector('app-battle')), scene = ng.getComponent(document.querySelector('app-regulus-scene'));
    window.seen = {}; window.gaps = [];
    const arrive = scene.arrive?.bind(scene);
    if (arrive) scene.arrive = (v, ...rest) => { arrive(v, ...rest); window.seen['landed:' + v.kind] = scene.landings.length; };
    let last = performance.now();
    const tick = now => { window.gaps.push(now - last); last = now; requestAnimationFrame(tick); };
    requestAnimationFrame(tick);
    // nobody dies until everything has been seen
    window.guard = setInterval(() => {
      for (const u of c.engine.units) if (u.heroId && u.alive) { u.hp = u.maxHp; u.mana = 0; }
      const v = c.volley(); if (v) window.seen[v.kind] = 1;
      if (c.phaseAt() >= 0) window.seen.awake = 1;
    }, 40);
  });
  const shots = new Set(), end = Date.now() + 100000;
  const state = () => page.evaluate(() => {
    const c = ng.getComponent(document.querySelector('app-battle'));
    const v = c.volley();
    return { kind: v?.kind, age: v ? c.engine.fightTime - v.start : 0, awake: c.phaseAt() >= 0 ? c.engine.fightTime - c.phaseAt() : -1, result: !!c.result(), seen: window.seen };
  });
  const snap = async name => { if (!shots.has(name)) { shots.add(name); await page.screenshot({ path: `${out}/${render}-${name}.jpg`, type: 'jpeg', quality: 86 }); } };
  let pushed = 0;
  while (Date.now() < end) {
    const s = await state();
    if (s.result) break;
    for (const [kind, at] of Object.entries(WANT)) if (s.kind === kind && s.age >= at && s.age < at + .5) await snap(kind);
    if (s.awake > 1.8 && s.awake < 2.3) await snap('awake');
    const all = Object.keys(WANT).every(k => shots.has(k));
    // both rubies go once he has shown everything, then both cores
    if (all && Date.now() > pushed) {
      pushed = Date.now() + 1500;
      await page.evaluate(() => {
        const c = ng.getComponent(document.querySelector('app-battle'));
        const boss = c.engine.units.filter(u => u.monster && u.alive);
        for (const u of boss) if (c.phaseAt() < 0 || c.engine.fightTime - c.phaseAt() > 9) u.hp = Math.min(u.hp, c.phaseAt() < 0 ? u.maxHp * .5 + 2 : 2);
      });
    }
    await page.waitForTimeout(25);
  }
  await page.waitForTimeout(400);
  await snap('end');
  const r = await page.evaluate(() => { const g = window.gaps.slice(30).sort((a, b) => a - b); return { seen: window.seen, frames: g.length, median: g[g.length >> 1], p95: g[Math.floor(g.length * .95)] }; });
  console.log(render, `${width}x${height}`, JSON.stringify(r), 'pictures', [...shots].join(), 'errors', errors, 'failed', failed);
  await browser.close();
  if (errors.length || failed.length) process.exit(1);
})().catch(e => { console.error(e); process.exit(1); });
