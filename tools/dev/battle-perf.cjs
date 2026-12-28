// What a moment of a fight costs: script time per frame and the gaps between frames, by state of the Regulus fight ("calm" for every other one).
// This page is a development build and the machine may have no graphics card: compare two versions, never read it as a frame rate.
// VFX_URL=http://127.0.0.1:4302 [QUERY='raid=normal'] [SIZE=1440x860] [DPR=2] [CPU=1] [SECONDS=45] node tools/dev/battle-perf.cjs
const { chromium } = require('playwright');
const env = process.env, base = env.VFX_URL || 'http://127.0.0.1:4302', query = env.QUERY || 'raid=normal';
const [width, height] = (env.SIZE || '1440x860').split('x').map(Number), cpu = +(env.CPU || 1), seconds = +(env.SECONDS || 45);
(async () => {
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const context = await browser.newContext({ viewport: { width, height }, deviceScaleFactor: +(env.DPR || 2), ...(height < 500 ? { isMobile: true, hasTouch: true } : {}) });
  const page = await context.newPage(), errors = [];
  page.on('pageerror', e => errors.push(e.message));
  await page.addInitScript(() => {
    const raf = window.requestAnimationFrame.bind(window), P = window.PERF = { on: false, state: '', by: {} };
    P.slot = () => P.by[P.state] ??= { gaps: [], ms: { all: [] } };
    window.requestAnimationFrame = cb => raf(now => {
      const a = performance.now(); cb(now);
      if (!P.on) return;
      const s = P.slot(), all = s.ms.all;
      if (s.now !== now) { s.now = now; all.push(0); }
      all[all.length - 1] += performance.now() - a;
    });
  });
  await page.goto(`${base}/welcome`);
  await page.locator('#isle-name').fill('VfxReview');
  await page.waitForTimeout(400);
  await page.locator('button[type=submit]').click();
  await page.waitForURL('**/home');
  await page.evaluate(() => {
    for (const k of Object.keys(localStorage)) {
      let s; try { s = JSON.parse(localStorage[k]); } catch { continue; }
      const g = s?.heroes ? s : s?.state;
      if (!g?.heroes || !g.team) continue;
      g.cleared = 10;
      for (const h of g.heroes) { h.level = 10; h.star = 6; }
      localStorage[k] = JSON.stringify(s);
    }
  });
  await page.goto(`${base}/battle?${query}&go=1`);
  await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 90000 });
  if (cpu > 1) await (await context.newCDPSession(page)).send('Emulation.setCPUThrottlingRate', { rate: cpu });
  await page.evaluate(() => {
    const P = window.PERF, of = s => { const e = document.querySelector(s); return e && ng.getComponent(e); };
    const c = of('app-battle'), scene = of('app-regulus-scene'), board = of('app-board');
    const wrap = (o, key, name) => { const f = o?.[key]; if (f) o[key] = function (...a) { const t = performance.now(), r = f.apply(this, a); (P.slot().ms[name] ??= []).push(performance.now() - t); return r; }; };
    P.state = 'calm';
    wrap(scene, 'paint', 'his scene'); wrap(board, 'frame', 'board'); wrap(c, 'frame', 'battle');
    let last = performance.now();
    const watch = now => {
      const v = c.volley(), t = c.time(), p = c.phaseAt(), age = v ? t - v.start : 99;
      const live = v && age < v.duration + (v.kind === 'barrage' ? 3.4 : .9);
      P.state = !scene ? 'calm' : p >= 0 && t - p < 4 ? 'awakening' : (p >= 0 ? 'II ' : 'I ') + (live ? v.kind : 'calm');
      P.slot().gaps.push(now - last); last = now;
      requestAnimationFrame(watch);
    };
    requestAnimationFrame(watch);
    // nobody falls, he wakes after 14 s
    setInterval(() => {
      for (const u of c.engine.units) {
        if (u.heroId && u.alive) { u.hp = u.maxHp; u.mana = 0; }
        else if (scene && u.monster && u.alive) u.hp = c.phaseAt() >= 0 ? Math.max(u.hp, u.maxHp * .3) : c.engine.fightTime > 14 ? Math.min(u.hp, u.maxHp * .5 + 2) : Math.max(u.hp, u.maxHp * .8);
      }
    }, 60);
    P.on = true;
  });
  await page.waitForTimeout(seconds * 1000);
  const r = await page.evaluate(() => {
    const at = (a, p) => { const s = [...a].sort((x, y) => x - y); return s.length ? +s[Math.floor((s.length - 1) * p)].toFixed(1) : 0; };
    const layer = ng.getComponent(document.querySelector('app-board')).pixi;
    return { canvases: [...document.querySelectorAll('canvas')].map(c => `${c.width}x${c.height}`),
      memoryMB: layer && Math.round([...layer.packs.values()].flatMap(p => p.sources).reduce((n, s) => n + s.pixelWidth * s.pixelHeight * 4, 0) / 1e6),
      by: Object.fromEntries(Object.entries(PERF.by).map(([k, s]) => [k, { frames: s.gaps.length, gap: [at(s.gaps, .5), at(s.gaps, .95)], ...Object.fromEntries(Object.entries(s.ms).map(([n, ms]) => [n, [at(ms, .5), at(ms, .95)]])) }])) };
  });
  console.log(`${query} ${width}x${height} × ${env.DPR || 2}, processor ${cpu}× slower · canvases ${r.canvases} · pictures ${r.memoryMB} MB · ms: [median, slowest twentieth]`);
  for (const [k, v] of Object.entries(r.by)) console.log(k.padEnd(11), JSON.stringify(v));
  if (errors.length) { console.log('errors', errors); process.exitCode = 1; }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
