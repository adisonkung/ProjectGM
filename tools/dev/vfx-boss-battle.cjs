// The redrawn skills of the bosses (goblinking ... solaroculus in tools/sprites/hd/) in real fights, tower floors and daily dungeons:
// which layers appeared, page errors, one picture per skill. The waves before the boss are cut short and nobody dies.
// VFX_URL=http://127.0.0.1:4200 [ONLY=7-pixi,training_5-dom,aegis-pixi] [SKILLS=alpha_howl,trial_pulse] node tools/dev/vfx-boss-battle.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4200';
const two = (...names) => names.flatMap(n => [n + '-back', n + '-front']);
// floor or dungeon: boss, [skill, layers it must show, [layer, ms after it appeared] for the picture], how to open the fight when the key does not say it
const FIGHTS = {
  3: ['alpha_wolf', [['alpha_howl', two('aw11-gather', 'aw11-howl', 'aw11-mantle-on', 'aw11-mantle', 'aw11-mantle-off'), ['aw11-howl-front', 350]], ['charge_claw', ['aw11-claw'], ['aw11-claw', 200]]]],
  7: ['goblin_king', [['crown_quake', two('gk10-quake-charge', 'gk10-quake'), ['gk10-quake-front', 350]], ['crimson_rally', two('gk10-throne', 'gk10-decree', 'gk10-gate'), ['gk10-gate-front', 500]]]],
  10: ['elder_treant', [['heavy_root_slam', [...two('et10-slam-gather', 'et10-slam'), 'et10-splinter'], ['et10-slam-front', 450]], ['entangling_roots', two('et10-roots-call', 'et10-grasp', 'et10-hold', 'et10-wither'), ['et10-hold-front', 1600]],
    ['call_of_the_forest', two('et11-ring', 'et11-ring-open', 'et11-bud'), ['et11-bud-front', 700]], ['bark_guard', two('et11-guard-gather', 'et11-guard-on', 'et11-guard', 'et11-guard-off'), ['et11-guard-front', 1200]]]],
  13: ['sicklehorn', [['mycelium_snare', two('sh11-moonrise', 'sh11-snare-on', 'sh11-snare', 'sh11-snare-off'), ['sh11-snare-front', 1000]], ['crescent_gore', two('sh11-lower', 'sh11-gore'), ['sh11-gore-front', 350]]]],
  17: ['hollow_maw', [['blight_bellow', two('hm10-breath', 'hm10-bellow', 'hm10-spore'), ['hm10-bellow-front', 450]], ['blood_rend', two('hm10-claw', 'hm10-rend'), ['hm10-rend-front', 450]]]],
  20: ['forest_oblivion', [['oblivion_pulse', two('fo10-pulse-gather', 'fo10-pulse-tide', 'fo10-pulse-burst'), ['fo10-pulse-tide-front', 200]], ['oblivion_root_eruption', ['fo10-root-mark', ...two('fo10-root-spire')], ['fo10-root-spire-front', 350]],
    ['oblivion_root_crush', two('fo11-maw-warn', 'fo11-maw'), ['fo11-maw-front', 300]], ['oblivion_dark_mist', two('fo11-pour', 'fo11-mere-rise', 'fo11-mere', 'fo11-mere-sink'), ['fo11-mere-front', 2500]]]],
  // monsters of the tower floors; 'phase:<status>' = drop the boss below half and look at the rage it falls into
  rage_king: ['goblin_king', [['phase:thorn_fury', two('gk13-fury-on', 'gk13-fury'), ['gk13-fury-front', 1800]]], 'floor=7&mode=tower'],
  rage_maw: ['hollow_maw', [['phase:scarlet_fever', two('hm13-fever-on', 'hm13-fever'), ['hm13-fever-front', 1800]]], 'floor=17&mode=tower'],
  guard: ['briar_guard', [['briar_stance', ['bg13-ward-on', 'bg13-ward', 'bg13-ward-off', 'bg13-ward-hit'], ['bg13-ward', 1200]]], 'floor=7&mode=tower'],
  seer: ['spore_seer', [['spore_burst', [...two('ss13-lantern', 'ss13-burst', 'ss13-haze'), 'proj:ss13-shot'], ['ss13-burst-front', 250]]], 'floor=8&mode=tower'],
  beetle: ['blister_beetle', [['blister_bite', ['bb13-venom', ...two('bb13-bite', 'bb13-blight')], ['bb13-bite-front', 200]]], 'floor=11&mode=tower'],
  wraith: ['mist_wraith', [['mist_shift', two('mw13-fade', 'mw13-arrive'), ['mw13-arrive-front', 250]], ['spectral_slash', ['mw13-scythe', ...two('mw13-reap')], ['mw13-scythe', 450]]], 'floor=12&mode=tower'],
  shaman: ['dark_shaman', [['weakening_hex', two('ds13-nails', 'ds13-pin-on', 'ds13-pin', 'ds13-pin-off'), ['ds13-pin-front', 1500]], ['dark_chant', two('ds13-chant', 'ds13-chorus', 'ds13-mantle-on', 'ds13-mantle', 'ds13-mantle-off'), ['ds13-chorus-front', 250]]], 'floor=14&mode=tower'],
  witch: ['mist_witch', [['black_fog', two('wt13-pour', 'wt13-fog-rise', 'wt13-fog', 'wt13-fog-sink'), ['wt13-fog-front', 1800]], ['veil_curse', two('wt13-spin', 'wt13-web-on', 'wt13-web', 'wt13-web-off'), ['wt13-web-front', 1500]]], 'floor=15&mode=tower'],
  examiner: ['spirit_examiner', [['training_chant', two('se13-scroll', 'se13-decree', 'se13-band-on', 'se13-band', 'se13-band-off'), ['se13-decree-front', 250]]], 'farm=training_3'],
  training_5: ['grand_training_sentinel', [['training_slam', two('ts11-raise', 'ts11-slam'), ['ts11-slam-front', 300]], ['trial_pulse', two('ts11-gate', 'ts11-burst', 'ts11-breaker'), ['ts11-breaker-front', 250]]]],
  hunt_5: ['ancient_forge_guardian', [['furnace_breath', two('af11-draw', 'af11-blast', 'af11-slag'), ['af11-blast-front', 350]]]],
  aegis: ['aegis_sentinel', [['aegis_guard', [...two('ae12-call', 'ae12-wall-on', 'ae12-wall', 'ae12-wall-off'), 'ae12-wall-hit'], ['ae12-wall-front', 1500]], ['aegis_judgement', [...two('ae12-seal', 'ae12-doors'), 'ae12-tip', 'ae12-struck'], ['ae12-doors-front', 350]],
    ['aegis_lance', [...two('ae12-forge', 'ae12-river', 'ae12-recoil'), 'ae12-struck'], ['ae12-river-front', 900]]], 'farm=ascension_1&boss=aegis_sentinel'],
  jade: ['jadecrest_guardian', [['jadecrest_stomp', [...two('jc12-mark', 'jc12-slam'), 'jc12-paw-near', 'jc12-paw-far', 'jc12-struck'], ['jc12-slam-front', 300]], ['jadecrest_pounce', [...two('jc12-crouch', 'jc12-target', 'jc12-land'), 'jc12-trail'], ['jc12-land-front', 550]],
    ['jadecrest_roar', two('jc12-breath', 'jc12-roar', 'jc12-fury-on', 'jc12-fury', 'jc12-fury-off', 'jc12-dread-on', 'jc12-dread', 'jc12-dread-off'), ['jc12-roar-front', 350]]], 'farm=ascension_1&boss=jadecrest_guardian'],
  solar: ['solar_oculus', [['solar_seals', ['so12-gaze', ...two('so12-seal', 'so12-noon')], ['so12-noon-front', 250]], ['solar_sweep', ['so12-gaze', 'so12-rod', 'so12-lens', ...two('so12-furrow')], ['so12-rod', 250]],
    ['solar_eclipse', ['so12-gaze', ...two('so12-eclipse', 'so12-total', 'so12-sentence')], ['so12-total-front', 300]]], 'farm=ascension_1&boss=solar_oculus'],
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async (floor, render) => {
    const [boss, skills, query = isNaN(floor) ? `farm=${floor}` : `floor=${floor}&mode=tower`] = FIGHTS[floor];
    const page = await browser.newPage({ viewport: { width: 1440, height: 860 } });
    const errors = [];
    page.on('pageerror', e => errors.push(e.message));
    await page.goto(`${base}/welcome`);  // the root is the title screen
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
        for (const h of g.heroes) { h.level = 10; h.star = 6; }
        g.cleared = 20;
        localStorage[k] = JSON.stringify(s);
      }
    });
    await page.goto(`${base}/battle?${query}&go=1&render=${render}`);
    await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 90000 });
    const missing = [], shots = [];
    for (const [skill, want, [key, after]] of skills.filter(s => !process.env.SKILLS || process.env.SKILLS.split(',').includes(s[0]))) {
      const seen = {};
      let end = Date.now() + 150000, met = false, first = 0, shot = false;
      while (Date.now() < end && !(want.every(n => seen[n]) && shot)) {
        const names = await page.evaluate(([boss, skill, go, dom]) => {
          const c = ng.getComponent(document.querySelector('app-battle')), units = c.engine.units;
          const is = u => u.monster?.definitionId.split('@')[0] === boss;
          for (const u of units) {
            if (u.heroId) { if (u.alive) { u.hp = u.maxHp; u.mana = 0; u.cd1 = u.cd2 = 9; } }
            else if (u.alive && is(u)) u.hp = skill.startsWith('phase:') ? Math.min(u.hp, u.maxHp * .45) : u.maxHp;
            else if (u.alive && !units.some(b => b.alive && is(b))) u.hp = Math.min(u.hp, 1);
          }
          const b = units.find(u => u.alive && is(u));
          if (b) for (const s of b.castSkills) if (s.def.id !== skill) s.cd = Math.max(s.cd, 5);        // one skill at a time
          if (b && go && !b.casting && !skill.startsWith('phase:')) { b.castSkills.find(x => x.def.id === skill).cd = 0; c.engine.requestMonsterSkill(b.id, skill); }
          const shown = f => { const e = dom && document.querySelector(`.fx-wrap[data-fx="${f.id}"] .fx`); return !dom || (e && +getComputedStyle(e).opacity > .02); };
          return [...c.fx().filter(shown).map(f => f.name), ...c.projectiles().map(p => 'proj:' + p.name), ...(b ? ['boss'] : [])];
        }, [boss, skill, !want.some(n => seen[n]), render === 'dom']);
        if (names.includes('boss') && !met) { met = true; end = Date.now() + 60000; }                             // the minute starts when the boss is there
        for (const n of names) seen[n] = 1;
        if (names.includes(key)) first ||= Date.now();
        if (first && !shot && Date.now() - first >= after) { shot = true; await page.screenshot({ path: `${out}/${render}-${floor}-${skill}.jpg`, type: 'jpeg', quality: 86 }); shots.push(skill); }
        await page.waitForTimeout(30);
      }
      missing.push(...want.filter(n => !seen[n]));
      await page.waitForTimeout(1200);
    }
    console.log(floor, boss, render, JSON.stringify({ errors, missing, shots }));
    await page.close();
  };
  const jobs = Object.keys(FIGHTS).flatMap(f => ['pixi', 'dom'].map(r => [f, r])).filter(([f, r]) => !process.env.ONLY || process.env.ONLY.split(',').includes(`${f}-${r}`));
  await Promise.all(jobs.map(j => run(...j).catch(e => console.log(j.join(' '), 'FAILED', String(e).slice(0, 300)))));
  await browser.close();
})();
