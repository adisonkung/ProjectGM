// The artifact effects (tools/sprites/hd/relics.py) in real tower fights: three teams wear them and the engine's own rules set them off; every
// effect must appear in both depth layers. Page errors and failed requests are listed.
// Usage: VFX_URL=http://127.0.0.1:4302 node tools/dev/vfx-relics-battle.cjs <out dir>      ONLY=a-pixi,b-dom   SIZE=844x390
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4302';
const [W, H] = (process.env.SIZE || '1440x860').split('x').map(Number);
const SPLIT = ['dragon_pearl', 'thunder_eye', 'crimson_thorn', 'eternal_aegis', 'jade_heart', 'jade_lotus', 'dawn_bell'];
const TEAMS = {
  a: [['bailong', 'dragon_pearl'], ['kael', 'night_fang'], ['garrick', 'eternal_aegis'], ['yuezheng', 'jade_heart'], ['lysa', 'dawn_bell']],
  b: [['aren', 'thunder_eye'], ['draeven', 'crimson_thorn'], ['vaelric', 'moon_chalice'], ['sylas', 'star_core'], ['linxue', 'jade_lotus']],
  c: [['mordrienne', 'fate_hourglass'], ['garrick', 'soul_lantern'], ['raven'], ['han'], ['elira']],
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (key, floor, render) => {
    const team = TEAMS[key], want = team.flatMap(([, k]) => { if (!k) return []; const n = 'rl16-' + k.replace('_', '-'); return SPLIT.includes(k) ? [n + '-back', n] : [n]; });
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
    await page.evaluate(([team, floor]) => {
      for (const k of Object.keys(localStorage)) {
        let s; try { s = JSON.parse(localStorage[k]); } catch { continue; }
        const g = s?.heroes ? s : s?.state;
        if (!g?.heroes || !g.team) continue;
        const ids = team.map(t => t[0]);
        g.heroes = g.heroes.filter(h => !ids.includes(h.templateId) || g.team.some(t => t.uid === h.uid));
        g.team.forEach((t, i) => { const h = g.heroes.find(x => x.uid === t.uid); if (h && ids[i]) Object.assign(h, { templateId: ids[i], level: 10, star: 6, gear: {},
          artifact: team[i][1] && { id: 900 + i, kind: team[i][1], stars: 5, stat: 'atk', level: 0, locked: false, rolls: 0 } }); });
        Object.assign(g, { cleared: floor, nextItemId: Math.max(g.nextItemId ?? 0, 1000) });   // a worn artifact needs a known item number, or the save is refused
        localStorage[k] = JSON.stringify(s);
      }
    }, [team, floor]);
    await page.goto(`${base}/battle?floor=${floor}&mode=tower&go=1&render=${render}`);
    await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 60000 });
    const seen = {}, shot = {}, end = Date.now() + 60000;
    let over = false;
    while (Date.now() < end && !over && !want.every(n => seen[n])) {
      const s = await page.evaluate(dom => {
        const c = ng.getComponent(document.querySelector('app-battle')), all = c.engine.units.filter(u => u.heroId && u.alive);
        for (const u of all) {                                                     // nobody falls; the shield waits for a wound, the hourglass for the ultimate
          const kind = u.mods?.artifact?.kind;
          u.hp = kind === 'eternal_aegis' ? Math.max(u.hp, u.maxHp * .41) : kind === 'jade_lotus' ? u.maxHp * .7 : Math.max(u.hp, u.maxHp * .8);
          if (kind === 'star_core') u.mana = Math.min(u.mana, 40);                 // it adds to the ultimate gauge: never on a full one
          if (kind === 'fate_hourglass' && !window.__glass && !u.ultQueued && u.castLock <= 0) { u.mana = u.maxMana; u.cd1 = Math.max(u.cd1, 3); c.engine.requestUlt(u.id); }
        }
        if (c.fx().some(f => f.name === 'rl16-fate-hourglass')) window.__glass = true;         // one ultimate is enough, it holds the whole field
        if (all.some(u => u.mods?.artifact?.kind === 'eternal_aegis')) for (const u of all) if (u.mods.artifact.kind === 'eternal_aegis' && !u.shield) u.hp = Math.min(u.hp, u.maxHp * .42);
        const shown = f => { const e = dom && document.querySelector(`.fx-wrap[data-fx="${f.id}"] .fx`); return !dom || (e && +getComputedStyle(e).opacity > .02); };
        return { fx: c.fx().filter(shown).map(f => f.name).filter(n => n.startsWith('rl16')), done: !!c.result() };
      }, render === 'dom');
      for (const n of s.fx) seen[n] = (seen[n] ?? 0) + 1;
      over = s.done;
      for (const n of s.fx) if (!n.endsWith('-back') && seen[n] >= 4 && !shot[n]) { shot[n] = 1; await page.screenshot({ path: `${out}/${key}-${render}-${W}-${n.slice(5)}.jpg`, type: 'jpeg', quality: 88 }); }
      await page.waitForTimeout(25);
    }
    console.log(key, floor, render, W, JSON.stringify({ errors, lost, missing: want.filter(n => !seen[n]), seen: Object.keys(seen).length }));
    await page.close();
  };
  // floor 15 has shamans and witches: the lantern waits for a hex to burn
  const FLOOR = { a: 14, b: 14, c: 15 };
  const jobs = Object.keys(TEAMS).flatMap(k => [[k, FLOOR[k], 'pixi'], [k, FLOOR[k], 'dom']]).filter(j => !process.env.ONLY || process.env.ONLY.split(',').includes(j[0] + '-' + j[2]));
  const lanes = 2;
  await Promise.all([...Array(lanes).keys()].map(async lane => { for (let i = lane; i < jobs.length; i += lanes) await run(...jobs[i]).catch(e => console.log(jobs[i].join(' '), 'FAILED', String(e).slice(0, 300))); }));
  await browser.close();
})();
