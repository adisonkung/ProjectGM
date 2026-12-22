// The five effects inside real battle-page fights: which layers appeared, whether any stayed behind, page errors.
// VFX_URL=http://127.0.0.1:4210 node tools/dev/vfx-ref-battle.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4200';
const WANT = {
  heroes: ['rv-s2-gather-front', 'rv-s2-ring-front', 'rv-s2-burst', 'sy3-s2-whip', 'sy3-s2-vine-in', 'sy3-s2-vine-loop', 'sy3-s2-vine-out',
    'lx-s2-cranes-front', 'lx-s2-heal-front', 'sy-ult-rings-front', 'sy-ult-break-front', 'sy-ult-wake'],
  forge: ['forge-core-call', 'forge-core-call-rock', 'forge-core-blast', 'forge-core-blast-fire'],
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (name, url, render) => {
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
        const ids = ['yuezheng', 'raven', 'sylvara', 'linxue', 'sylas'];
        g.heroes = g.heroes.filter(h => !ids.includes(h.templateId) || g.team.some(t => t.uid === h.uid));
        g.team.forEach((t, i) => { const h = g.heroes.find(x => x.uid === t.uid); if (h && ids[i]) { h.templateId = ids[i]; h.level = 10; h.star = 6; h.gear = {}; } });
        g.cleared = 10;
        localStorage[k] = JSON.stringify(s);
      }
    });
    await page.goto(`${base}/battle?${url}&render=${render}`);
    await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 60000 });
    const seen = {}, shots = new Set();
    const end = Date.now() + 90000;
    while (Date.now() < end && !WANT[name].every(n => seen[n])) {
      const s = await page.evaluate(() => { const c = ng.getComponent(document.querySelector('app-battle'));
        // fast-forward to the Guardian; Sylas fires as soon as his gauge allows
        const boss = c.engine.units.some(u => u.alive && u.monster?.definitionId.startsWith('ancient_forge_guardian'));
        if (location.search.includes('hunt')) c.speed.set(boss ? 1 : 4);
        const sylas = c.engine.units.find(u => u.heroId === 'sylas' && u.alive);
        if (sylas && !location.search.includes('hunt') && !window.__ult) { sylas.mana = 100; window.__ult = c.engine.requestUlt(sylas.id); } return { fx: c.fx().map(f => f.name), done: !!c.result() }; });
      for (const n of s.fx) seen[n] = (seen[n] ?? 0) + 1;
      for (const n of ['rv-s2-burst', 'sy3-s2-vine-loop', 'lx-s2-heal-front', 'sy-ult-rings-front', 'sy-ult-break-front', 'forge-core-call-rock', 'forge-core-blast-fire'])
        if (s.fx.includes(n) && !shots.has(n) && !(n.endsWith('vine-loop') && s.fx.includes('sy3-s2-vine-in'))) { shots.add(n); await page.screenshot({ path: `${out}/battle-${render}-${n}.jpg`, type: 'jpeg', quality: 85 }); }
      if (s.done) break;
      await page.waitForTimeout(60);
    }
    console.log(name, render, JSON.stringify({ errors, missing: WANT[name].filter(n => !seen[n]), team: await page.evaluate(() => ng.getComponent(document.querySelector('app-battle')).party().map(v => v.heroId)) }));
    await page.close();
  };
  const safe = (...a) => run(...a).catch(e => console.log(a.join(' '), 'FAILED', String(e).slice(0, 300)));
  await Promise.all([safe('heroes', 'floor=10&mode=tower&go=1', 'pixi'), safe('forge', 'farm=hunt_5&go=1', 'pixi'), safe('heroes', 'floor=10&mode=tower&go=1', 'dom')]);
  await browser.close();
})();
