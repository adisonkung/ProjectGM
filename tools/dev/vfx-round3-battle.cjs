// The Blender effects of 2026-12-22 (round 3, or SET=round4 … round9) (tools/sprites/hd/blend.py) in real battle-page fights: which layers appeared, page errors.
// VFX_URL=http://127.0.0.1:4210 [SET=round4|round5|round6|round7|round8|round9] node tools/dev/vfx-round3-battle.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4200';
const two = (...names) => names.flatMap(n => [n + '-back', n + '-front']);
const TEAMS = process.env.SET === 'round9' ? {
  a: { ids: ['bailong', 'vaelric', 'mordrienne', 'linxue', 'kael'], down: 'kael',   // the great lotus wakes a fallen ally
    want: ['bl5-s1-dragon', ...two('bl9-ult-charge', 'bl9-ult-breath', 'bl9-ult-climb', 'bl9-ult-slam', 'vn9-ult-surge', 'vn9-ult-eclipse', 'vn9-ult-burial', 'mo9-ult-conjure', 'mo9-ult-rise', 'mo9-ult-hold', 'mo9-ult-fall', 'lx9-ult-gather', 'lx9-ult-spring', 'lx9-ult-wake')],
    shot: ['bl9-ult-charge-front', 'bl9-ult-breath-front', 'bl9-ult-slam-front', 'vn9-ult-eclipse-front', 'vn9-ult-burial-front', 'mo9-ult-hold-front', 'lx9-ult-spring-front', 'lx9-ult-wake-front'],
    after: { 'bl9-ult-charge-front': 1700, 'bl9-ult-breath-front': 2550, 'bl9-ult-slam-front': 3700, 'vn9-ult-eclipse-front': 3700, 'vn9-ult-burial-front': 4750 },   // listed from the cast on, drawn later
    order: [['bailong', 'ult', 'bl9-ult-slam-front'], ['vaelric', 'ult', 'vn9-ult-burial-front'], ['mordrienne', 'ult', 'mo9-ult-rise-front'], ['linxue', 'ult', 'lx9-ult-wake-front', 'fallen'], ['bailong', 'skill', 'bl5-s1-dragon']] },
  b: { ids: ['han', 'garrick', 'mirelle', 'sylvara', 'elira'], want: [...two('hn9-atk-sweep', 'el9-ult-rise', 'el9-ult-hold', 'el9-ult-leave'), 'el9-ult-gather', 'mf9-atk-flick', 'bolt:mf9-atk-shard', 'mf9-atk-chip', 'sw9-atk-loose', 'bolt:sw9-atk-shaft', 'sw9-atk-pluck'],
    shot: ['hn9-atk-sweep-front', 'el9-ult-hold-front', 'mf9-atk-chip', 'sw9-atk-pluck'],
    order: [['elira', 'ult', 'el9-ult-rise-front']] },
} : process.env.SET === 'round8' ? {
  a: { ids: ['yuezheng', 'aren', 'tangxun', 'fei', 'linxue'], want: ['yz8-s1-call-back', 'yz8-s1-call-front', 'yz8-s1-guard-back', 'yz8-s1-guard-front', 'ar8-ult-oath-back', 'ar8-ult-oath-front', 'ar8-ult-vanish', 'ar8-ult-arrive',
    'ar8-ult-cut1', 'ar8-ult-cut5', 'ar8-ult-judgement-back', 'ar8-ult-judgement-front', 'ar8-ult-return', 'tx8-ult-halo-back', 'tx8-ult-halo-front', 'tx8-ult-tempest-back', 'tx8-ult-tempest-front', 'tx8-ult-cut1',
    'tx8-ult-snare-back', 'tx8-ult-snare-front', 'fe8-ult-phoenix-back', 'fe8-ult-phoenix-front', 'bolt:fe8-ult-arrow-c', 'fe8-ult-bloom', 'lx8-s1-lamp', 'lx8-s1-school-back', 'lx8-s1-school-front', 'lx8-s1-ripple-back', 'lx8-s1-ripple-front'],
    shot: ['yz8-s1-call-front', 'yz8-s1-guard-front', 'ar8-ult-judgement-front', 'tx8-ult-halo-front', 'tx8-ult-tempest-front', 'fe8-ult-phoenix-front', 'lx8-s1-school-front'],
    order: [['yuezheng', 'skill', 'yz8-s1-guard-front'], ['aren', 'ult', 'ar8-ult-judgement-front'], ['tangxun', 'ult', 'tx8-ult-snare-front'], ['fei', 'ult', 'fe8-ult-bloom'], ['linxue', 'skill', 'lx8-s1-ripple-front']] },
  b: { ids: ['han', 'kael', 'garrick', 'mirelle', 'elira'], want: ['hn8-ult-gather', 'hn8-ult-peaks-back', 'hn8-ult-peaks-front', 'hn8-ult-ward-back', 'hn8-ult-ward-front', 'kl8-ult-oath-back', 'kl8-ult-oath-front', 'kl8-ult-sweep',
    'kl8-ult-cross-back', 'kl8-ult-cross-front', 'kl8-ult-crush', 'mf8-ult-gather', 'mf8-ult-rise-back', 'mf8-ult-rise-front', 'mf8-ult-hold-back', 'mf8-ult-hold-front', 'mf8-ult-shatter-back', 'mf8-ult-shatter-front'],
    shot: ['hn8-ult-peaks-front', 'hn8-ult-ward-front', 'kl8-ult-oath-front', 'kl8-ult-cross-front', 'mf8-ult-hold-front', 'mf8-ult-shatter-front'],
    order: [['han', 'ult', 'hn8-ult-ward-front'], ['kael', 'ult', 'kl8-ult-crush'], ['mirelle', 'ult', 'mf8-ult-rise-front']] },
} : process.env.SET === 'round7' ? {
  a: { ids: ['draeven', 'moye', 'vaelric', 'sylvara', 'lucien'], want: ['dr7-s1-lead-back', 'dr7-s1-lead-front', 'dr7-s1-debt-back', 'dr7-s1-debt-front', 'dr7-s1-reprisal-back', 'dr7-s1-reprisal-front',
    'my7-s2-flight', 'my7-s2-wings', 'my7-s2-wound', 'vn7-s2-requiem-back', 'vn7-s2-requiem-front', 'lu7-s2-veil-back', 'lu7-s2-veil-front', 'lu7-s2-thread', 'lu7-s2-heart', 'lu7-ult-wings', 'lu7-ult-dawn', 'lu7-ult-tide', 'lu7-ult-feather'],
    shot: ['dr7-s1-debt-front', 'dr7-s1-reprisal-front', 'my7-s2-wings', 'vn7-s2-requiem-front', 'lu7-s2-heart', 'lu7-ult-wings', 'lu7-ult-tide'],
    order: [['draeven', 'skill', 'dr7-s1-reprisal-front'], ['lucien', 'ult', 'lu7-ult-feather'], ['moye', 'skill2', 'my7-s2-wound'], ['vaelric', 'skill2', 'vn7-s2-requiem-front']] },
  b: { ids: ['garrick', 'yuezheng', 'kael', 'mirelle', 'elira'], want: ['gr7-s1-wall-back', 'gr7-s1-wall-front', 'gr7-s1-guard-back', 'gr7-s1-guard-front', 'gr7-ult-gate-back', 'gr7-ult-gate-front', 'yz7-ult-gather-back', 'yz7-ult-gather-front', 'yz7-ult-bastion-back', 'yz7-ult-bastion-front'],
    shot: ['gr7-s1-wall-front', 'gr7-s1-guard-front', 'gr7-ult-gate-front', 'yz7-ult-gather-front', 'yz7-ult-bastion-front'],
    order: [['garrick', 'skill', 'gr7-s1-guard-front'], ['garrick', 'ult', 'gr7-ult-gate-front'], ['yuezheng', 'ult', 'yz7-ult-bastion-front']] },
} : process.env.SET === 'round6' ? {
  a: { ids: ['draeven', 'bailong', 'mordrienne', 'nyra', 'elira'], want: ['dr6-s2-well-back', 'dr6-s2-well-front', 'dr6-s2-claw', 'dr6-ult-oath-back', 'dr6-ult-oath-front', 'dr6-ult-crown-back', 'dr6-ult-crown-front',
    'mo6-s2-eye', 'mo6-s2-gaze-back', 'mo6-s2-gaze-front', 'ny7-s2-crystals-back', 'ny7-s2-crystals-front', 'el6-s1-wick', 'el6-s1-lantern-back', 'el6-s1-lantern-front', 'el6-s2-wings-back', 'el6-s2-wings-front'],
    shot: ['dr6-s2-claw', 'dr6-ult-crown-front', 'mo6-s2-gaze-front', 'ny7-s2-crystals-front', 'el6-s1-lantern-front', 'el6-s2-wings-front'],
    order: [['draeven', 'ult', 'dr6-ult-crown-front'], ['mordrienne', 'skill2', 'mo6-s2-gaze-front'], ['nyra', 'skill2', 'ny7-s2-crystals-front']] },
  b: { ids: ['garrick', 'moye', 'kael', 'sylvara', 'lucien'], want: ['my6-ult-cut1', 'my6-ult-cut2', 'my6-ult-cut3', 'my-ult-aura', 'my6-ult-lance', 'my6-ult-pierce', 'lu-s1-cross', 'lu6-s1-chalice-back', 'lu6-s1-chalice-front', 'lu6-s1-thorns-back', 'lu6-s1-thorns-front'],
    shot: ['my6-ult-cut3', 'my6-ult-lance', 'my6-ult-pierce', 'lu6-s1-chalice-front'],
    order: [['moye', 'ult', 'my6-ult-pierce']] },
} : process.env.SET === 'round5' ? {
  a: { ids: ['aren', 'moye', 'vaelric', 'sylvara', 'lysa'], want: ['ar6-s1-sun', 'ar6-s1-cut', 'my5-s1-orchid', 'vn5-s1-mirror', 'sw6-ult-loose', 'sw6-ult-meadow-in', 'sw6-ult-open', 'sw6-ult-meadow', 'sw6-ult-skyfall', 'sw6-ult-strike',
    'sw6-ult-meadow-out', 'sw6-ult-close', 'ly6-s1-staff', 'ly6-s1-laurel-back', 'ly6-s1-laurel-front'],
    shot: ['ar6-s1-sun', 'my5-s1-orchid', 'vn5-s1-mirror', 'sw6-ult-strike', 'ly6-s1-laurel-front'],
    order: [['sylvara', 'ult', 'sw6-ult-loose'], ['vaelric', 'skill', 'vn5-s1-mirror']] },
  b: { ids: ['yuezheng', 'bailong', 'mirelle', 'nyra', 'elira'], want: ['bl6-s2-moon', 'bl6-s2-cut', 'mf5-s2-seal', 'mf5-s2-cage-back', 'mf5-s2-cage-front', 'mf5-s2-cuff', 'ny6-ult-gate', 'ny6-ult-fall', 'ny6-ult-crash-back', 'ny6-ult-crash-front'],
    shot: ['bl6-s2-moon', 'mf5-s2-cage-front', 'ny6-ult-fall', 'ny6-ult-crash-front'],
    order: [['nyra', 'ult', 'ny6-ult-fall'], ['mirelle', 'skill2', 'mf5-s2-cuff']] },
} : process.env.SET === 'round4' ? {
  a: { ids: ['han', 'aren', 'sylas', 'mordrienne', 'lysa'], want: ['hn5-s2-bell-back', 'hn5-s2-bell-front', 'ar5-s2-swords', 'ar5-s2-flash', 'ar5-s2-aura', 'ar5-s2-aura-back', 'sy5-s1-eclipse', 'bolt:sy5-s1-moonbolt', 'sy5-s1-brand',
    'sy5-s1-mark-in', 'sy5-s1-mark', 'mo5-s1-gather', 'bolt:mo5-s1-skull', 'mo5-s1-brand', 'mo5-s1-mark-in', 'mo5-s1-mark', 'ly5-s2-spark', 'ly5-s2-rose-back', 'ly5-s2-rose-front', 'ly5-s2-halo'],
    shot: ['hn5-s2-bell-front', 'ar5-s2-swords', 'ar5-s2-aura', 'sy5-s1-brand', 'mo5-s1-brand', 'ly5-s2-rose-back'] },
  b: { ids: ['garrick', 'bailong', 'fei', 'sylvara', 'elira'], want: ['bl5-s1-dragon', 'bl5-s1-splash', 'fe5-s1-loose', 'bolt:fe5-s1-swallow', 'fe5-s1-plume', 'sw5-s1-nock', 'bolt:sw5-s1-thorn', 'sw5-s1-tree-back', 'sw5-s1-tree-front'],
    shot: ['bl5-s1-dragon', 'fe5-s1-plume', 'sw5-s1-tree-back'] },
} : {
  a: { ids: ['garrick', 'raven', 'han', 'sylas', 'lysa'], want: ['gr4-s2-hammer', 'gr4-s2-quake', 'rv4-s1-one', 'rv4-s1-two', 'hn4-s1-staff', 'hn4-s1-mountain', 'sy4-s2-muzzle1', 'sy4-s2-muzzle3', 'sy4-s2-pin-a',
    'sy4-s2-pin-b', 'sy4-s2-burst', 'bolt:sy4-s2-bolt', 'bolt:sy4-s2-final', 'ly4-ult-prayer', 'ly4-ult-revive-back', 'ly4-ult-revive-front'], shot: ['gr4-s2-quake', 'rv4-s1-two', 'hn4-s1-mountain', 'sy4-s2-burst', 'ly4-ult-revive-front'] },
  b: { ids: ['yuezheng', 'mirelle', 'nyra', 'fei', 'elira'], want: ['mf4-s1-gather', 'mf4-s1-bloom', 'bolt:mf4-s1-spear', 'ny4-s1-focus', 'ny4-s1-geode', 'bolt:ny4-s1-comet', 'fe4-s2-draw', 'fe4-s2-wake', 'fe4-s2-pierce', 'bolt:fe4-s2-shot'],
    shot: ['mf4-s1-bloom', 'ny4-s1-geode', 'fe4-s2-draw', 'fe4-s2-pierce'] },
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (key, floor, render) => {
    const { ids, want, shot, order = [], down, after = {} } = TEAMS[key];   // order: what the player asks for until its layer has been seen (gauge and cooldown filled)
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
    const seen = {}, first = {}, shots = new Set();
    const end = Date.now() + 55000;
    while (Date.now() < end && !(want.every(n => seen[n]) && shot.every(n => shots.has(n)))) {
      const s = await page.evaluate(([others, revive, order, down, dom]) => {
        const c = ng.getComponent(document.querySelector('app-battle')), units = c.engine.units;
        const lysa = units.find(u => u.heroId === 'lysa' && u.alive), raven = units.find(u => u.heroId === 'raven');
        if (lysa && raven?.alive && others && !window.__down) { raven.hp = 1; raven.shield = 0; window.__down = 1; }          // her Ultimate needs a fallen ally
        if (revive && lysa && raven && !raven.alive && !window.__ult) { lysa.mana = 100; window.__ult = c.engine.requestUlt(lysa.id); }
        const fall = down && units.find(u => u.heroId === down);
        if (fall?.alive && !window.__down) { fall.hp = 1; fall.shield = 0; if (c.engine.fightTime > 25) window.__down = 1; }
        for (const [id, slot, , when] of order) {
          const u = units.find(x => x.heroId === id && x.alive);
          if (!u || (when === 'fallen' && fall?.alive)) continue;
          u.hp = u.maxHp;
          if (slot === 'ult') { if (!u.ultQueued) { u.mana = u.maxMana; c.engine.requestUlt(u.id); } }
          else if (u.skillQueued !== slot && u.castLock <= 0) { u[slot === 'skill' ? 'cd1' : 'cd2'] = 0; c.engine.requestSkill(u.id, slot); }
        }
        // DOM: only what is really shown (an effect with a delay is listed from the cast on)
        const shown = f => { const e = dom && document.querySelector(`.fx-wrap[data-fx="${f.id}"] .fx`); return !dom || (e && +getComputedStyle(e).opacity > .02); };
        return { fx: [...c.fx().filter(shown).map(f => f.name), ...c.projectiles().map(p => 'bolt:' + p.name)], done: !!c.result() };
      }, [!!seen['rv4-s1-two'], want.includes('ly4-ult-prayer'), order.filter(o => !seen[o[2]]), down, render === 'dom']);
      for (const n of s.fx) { seen[n] = (seen[n] ?? 0) + 1; first[n] ??= Date.now(); }
      for (const n of shot) if (s.fx.includes(n) && seen[n] >= (process.env.SET ? 4 : 3) && (render === 'dom' || Date.now() - first[n] >= (after[n] ?? 0)) && !shots.has(n)) { shots.add(n); await page.screenshot({ path: `${out}/battle-${render}-${n}.jpg`, type: 'jpeg', quality: 85 }); }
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
