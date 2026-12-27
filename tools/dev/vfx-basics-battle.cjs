// The basic attacks of the roster (tools/sprites/hd/basicmelee.py, basicshot.py) in real tower fights: four teams, every flash, shot and hit must
// appear; page errors and failed requests are listed. Usage: VFX_URL=http://127.0.0.1:4302 node tools/dev/vfx-basics-battle.cjs <out dir>
// ONLY=a-pixi,b-dom   SIZE=844x390
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4302';
const [W, H] = (process.env.SIZE || '1440x860').split('x').map(Number);
const FX = {
  bailong: ['bl15-atk-tide'], yuezheng: ['yz15-atk-breath'], moye: ['my15-atk-orchid'], garrick: ['gr15-atk-toll'], kael: ['kl15-atk-cinder'], vaelric: ['vn15-atk-ink'],
  draeven: ['dr15-atk-spill'], aren: ['ar15-atk-gilt'], raven: ['rv15-atk-chop'],
  sylas: ['sy15-atk-loose', 'bolt:sy15-atk-bolt', 'sy15-atk-shard'], mordrienne: ['mo15-atk-flick', 'bolt:mo15-atk-ember', 'mo15-atk-hexed'], lucien: ['lu15-atk-crown', 'bolt:lu15-atk-bead', 'lu15-atk-cross'],
  elira: ['el15-atk-kindle', 'bolt:el15-atk-star', 'el15-atk-dawn'], tangxun: ['tx15-atk-sleeve', 'bolt:tx15-atk-knife', 'tx15-atk-gust'], linxue: ['lx15-atk-dew', 'bolt:lx15-atk-bud', 'lx15-atk-bloom'],
  lysa: ['ly15-atk-bless', 'bolt:ly15-atk-spark', 'ly15-atk-laurel'], fei: ['fe15-atk-pluck', 'bolt:fe15-atk-arrow', 'fe15-atk-pierce'], nyra: ['ny15-atk-gleam', 'bolt:ny15-atk-splinter', 'ny15-atk-cluster'],
};
const TEAMS = { a: ['garrick', 'kael', 'aren', 'sylas', 'lysa'], b: ['bailong', 'moye', 'raven', 'fei', 'linxue'], c: ['yuezheng', 'draeven', 'vaelric', 'mordrienne', 'lucien'], d: ['garrick', 'raven', 'tangxun', 'nyra', 'elira'] };
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (key, floor, render) => {
    const ids = TEAMS[key], want = ids.flatMap(i => FX[i]);
    const page = await browser.newPage({ viewport: { width: W, height: H } });
    const errors = [], lost = [];
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => { if (r.status() >= 400) lost.push(r.url()); });
    await page.goto(`${base}/welcome`);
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
    const seen = {}, end = Date.now() + 45000;
    let best = 0, pics = 0, over = false;
    while (Date.now() < end && !over && !(want.every(n => seen[n]) && pics >= 6)) {
      const s = await page.evaluate(dom => {
        const c = ng.getComponent(document.querySelector('app-battle'));
        for (const u of c.engine.units) if (u.heroId) { u.hp = u.maxHp; u.cd1 = u.cd2 = 9; u.mana = 0; }               // basic attacks only, nobody falls
        const shown = f => { const e = dom && document.querySelector(`.fx-wrap[data-fx="${f.id}"] .fx`); return !dom || (e && +getComputedStyle(e).opacity > .02); };
        return { fx: [...c.fx().filter(shown).map(f => f.name), ...c.projectiles().map(p => 'bolt:' + p.name)], done: !!c.result() };
      }, render === 'dom');
      for (const n of s.fx) seen[n] = (seen[n] ?? 0) + 1;
      over = s.done;
      const now = new Set(s.fx.filter(n => n.includes('15-atk'))).size;
      if (now >= 4 && now >= best - 2 && pics < 14) { best = Math.max(best, now); pics++; await page.screenshot({ path: `${out}/${key}-${render}-${W}-${String(pics).padStart(2, '0')}-${now}.jpg`, type: 'jpeg', quality: 88 }); }
      await page.waitForTimeout(30);
    }
    console.log(key, floor, render, JSON.stringify({ errors, lost, missing: want.filter(n => !seen[n]), pics }));
    await page.close();
  };
  const jobs = Object.keys(TEAMS).flatMap(k => [[k, 6, 'pixi'], [k, 6, 'dom']]).filter(j => !process.env.ONLY || process.env.ONLY.split(',').includes(j[0] + '-' + j[2]));
  await Promise.all([0, 1, 2].map(async lane => { for (let i = lane; i < jobs.length; i += 3) await run(...jobs[i]).catch(e => console.log(jobs[i].join(' '), 'FAILED', String(e).slice(0, 300))); }));
  await browser.close();
})();
