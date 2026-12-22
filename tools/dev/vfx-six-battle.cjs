// The six effects of 2026-12-22 (drawn by tools/sprites/hd) in real battle-page fights: which layers appeared, page errors.
// VFX_URL=http://127.0.0.1:4210 node tools/dev/vfx-six-battle.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4200';
const WANT = ['tx3-s1-coil', 'tx3-s1-blast', 'tx3-s1-wake', 'tx3-s1-bite', 'tx-s2-release0', 'tx3-s2-chain-a', 'tx3-s2-bind-a-front', 'tx3-s2-chain-b', 'tx3-s2-bind-b-front',
  'tx3-s2-snap-a', 'tx3-s2-sever', 'rv3-ult-axe', 'rv3-ult-crater', 'rv3-ult-quake', 'yz3-s2-tiger', 'yz3-s2-burst', 'kl3-s1-sunder', 'kl3-s2-cut', 'kl3-s2-cross',
  'ly-s2-crest', 'bolt:tx3-s1-drill', 'bolt:tx3-s2-nail', 'bolt:tx3-s2-cutter'];
const SHOT = ['tx3-s1-wake', 'tx3-s2-bind-b-front', 'tx3-s2-sever', 'rv3-ult-axe', 'rv3-ult-quake', 'yz3-s2-burst', 'kl3-s1-sunder', 'kl3-s2-cross'];
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (floor, render) => {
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
    await page.evaluate(() => {
      for (const k of Object.keys(localStorage)) {
        let s; try { s = JSON.parse(localStorage[k]); } catch { continue; }
        const g = s?.heroes ? s : s?.state;
        if (!g?.heroes || !g.team) continue;
        const ids = ['yuezheng', 'raven', 'kael', 'tangxun', 'lysa'];
        g.heroes = g.heroes.filter(h => !ids.includes(h.templateId) || g.team.some(t => t.uid === h.uid));
        g.team.forEach((t, i) => { const h = g.heroes.find(x => x.uid === t.uid); if (h && ids[i]) { h.templateId = ids[i]; h.level = 10; h.star = 6; h.gear = {}; } });
        g.cleared = 10;
        localStorage[k] = JSON.stringify(s);
      }
    });
    await page.goto(`${base}/battle?floor=${floor}&mode=tower&go=1&render=${render}`);
    await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 60000 });
    const seen = {}, shots = new Set();
    const end = Date.now() + 60000;
    while (Date.now() < end && !WANT.every(n => seen[n])) {
      const s = await page.evaluate(() => {
        const c = ng.getComponent(document.querySelector('app-battle'));
        const raven = c.engine.units.find(u => u.heroId === 'raven' && u.alive);
        if (raven && !window.__ult) { raven.mana = 100; window.__ult = c.engine.requestUlt(raven.id); }
        return { fx: [...c.fx().map(f => f.name), ...c.projectiles().map(p => 'bolt:' + p.name)], done: !!c.result() };
      });
      for (const n of s.fx) seen[n] = (seen[n] ?? 0) + 1;
      for (const n of SHOT) if (s.fx.includes(n) && !shots.has(n)) { shots.add(n); await page.screenshot({ path: `${out}/battle-${render}-${n}.jpg`, type: 'jpeg', quality: 85 }); }
      if (s.done) break;
      await page.waitForTimeout(40);
    }
    console.log(floor, render, JSON.stringify({ errors, missing: WANT.filter(n => !seen[n]) }));
    await page.close();
  };
  const safe = (...a) => run(...a).catch(e => console.log(a.join(' '), 'FAILED', String(e).slice(0, 300)));
  await Promise.all([safe(10, 'pixi'), safe(9, 'dom')]);
  await browser.close();
})();
