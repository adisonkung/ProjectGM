// The eight Blender effects of 2026-12-22 (tools/sprites/hd/blend.py) in real battle-page fights: which layers appeared, page errors.
// VFX_URL=http://127.0.0.1:4210 node tools/dev/vfx-round3-battle.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4200';
const TEAMS = {
  a: { ids: ['garrick', 'raven', 'han', 'sylas', 'lysa'], want: ['gr4-s2-hammer', 'gr4-s2-quake', 'rv4-s1-one', 'rv4-s1-two', 'hn4-s1-staff', 'hn4-s1-mountain', 'sy4-s2-muzzle1', 'sy4-s2-muzzle3', 'sy4-s2-pin-a',
    'sy4-s2-pin-b', 'sy4-s2-burst', 'bolt:sy4-s2-bolt', 'bolt:sy4-s2-final', 'ly4-ult-prayer', 'ly4-ult-revive-back', 'ly4-ult-revive-front'], shot: ['gr4-s2-quake', 'rv4-s1-two', 'hn4-s1-mountain', 'sy4-s2-burst', 'ly4-ult-revive-front'] },
  b: { ids: ['yuezheng', 'mirelle', 'nyra', 'fei', 'elira'], want: ['mf4-s1-gather', 'mf4-s1-bloom', 'bolt:mf4-s1-spear', 'ny4-s1-focus', 'ny4-s1-geode', 'bolt:ny4-s1-comet', 'fe4-s2-draw', 'fe4-s2-wake', 'fe4-s2-pierce', 'bolt:fe4-s2-shot'],
    shot: ['mf4-s1-bloom', 'ny4-s1-geode', 'fe4-s2-draw', 'fe4-s2-pierce'] },
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (key, floor, render) => {
    const { ids, want, shot } = TEAMS[key];
    const page = await browser.newPage({ viewport: { width: 1440, height: 860 } });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(base);
    await page.waitForURL('**/welcome');
    await page.locator('#isle-name').fill('VfxReview');
    await page.waitForTimeout(500);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/home');
    await page.waitForTimeout(500);
    await page.evaluate(ids => {
      for (const k of Object.keys(localStorage)) {
        let s; try { s = JSON.parse(localStorage[k]); } catch { continue; }
        const g = s?.heroes ? s : s?.state;
        if (!g?.heroes || !g.team) continue;
        g.heroes = g.heroes.filter(h => !ids.includes(h.templateId) || g.team.some(t => t.uid === h.uid));
        g.team.forEach((t, i) => { const h = g.heroes.find(x => x.uid === t.uid); if (h && ids[i]) { h.templateId = ids[i]; h.level = 10; h.star = 6; h.gear = {}; } });
        g.cleared = 10;
        localStorage[k] = JSON.stringify(s);
      }
    }, ids);
    await page.goto(`${base}/battle?floor=${floor}&mode=tower&go=1&render=${render}`);
    await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 60000 });
    const seen = {}, shots = new Set();
    const end = Date.now() + 55000;
    while (Date.now() < end && !want.every(n => seen[n])) {
      const s = await page.evaluate(others => {
        const c = ng.getComponent(document.querySelector('app-battle')), units = c.engine.units;
        const lysa = units.find(u => u.heroId === 'lysa' && u.alive), raven = units.find(u => u.heroId === 'raven');
        if (lysa && raven?.alive && others && !window.__down) { raven.hp = 1; raven.shield = 0; window.__down = 1; }          // her Ultimate needs a fallen ally
        if (lysa && raven && !raven.alive && !window.__ult) { lysa.mana = 100; window.__ult = c.engine.requestUlt(lysa.id); }
        return { fx: [...c.fx().map(f => f.name), ...c.projectiles().map(p => 'bolt:' + p.name)], done: !!c.result() };
      }, !!seen['rv4-s1-two']);
      for (const n of s.fx) seen[n] = (seen[n] ?? 0) + 1;
      for (const n of shot) if (s.fx.includes(n) && seen[n] >= 3 && !shots.has(n)) { shots.add(n); await page.screenshot({ path: `${out}/battle-${render}-${n}.jpg`, type: 'jpeg', quality: 85 }); }
      if (s.done) break;
      await page.waitForTimeout(40);
    }
    console.log(key, floor, render, JSON.stringify({ errors, missing: want.filter(n => !seen[n]) }));
    await page.close();
  };
  const safe = (...a) => run(...a).catch(e => console.log(a.join(' '), 'FAILED', String(e).slice(0, 300)));
  const jobs = [['a', 10, 'pixi'], ['b', 10, 'pixi'], ['a', 9, 'dom'], ['b', 9, 'dom']].filter(j => !process.env.ONLY || process.env.ONLY.split(',').includes(j[0] + '-' + j[2]));
  await Promise.all(jobs.map(j => safe(...j)));
  await browser.close();
})();
