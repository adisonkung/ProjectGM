// Desktop actual-engine, frozen-clock captures. Run against `ng serve`.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const movie = process.env.MOVIE === '1';
const ultOnly = movie && process.env.ULT_ONLY === '1';
const before = process.env.BEFORE === '1';
const base = process.env.LAB_URL || 'http://127.0.0.1:4200';
const out = 'docs/reviews/phantom-dominion';
const timings = {
  vaelric: [[435, 715], [475, 738, 995], [255, 1270, 2460, 3150, 3950]],
  draeven: [[390, 1230], [595, 1080], [875, 1260, 2200]],
};
(async () => {
  const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', headless: true,
    args: ['--no-sandbox', '--enable-unsafe-swiftshader'] });
  try {
    const report = [];
    const errors = [];
    fs.mkdirSync(out, { recursive: true });
    const heroes = process.env.HERO ? [process.env.HERO] : Object.keys(timings);
    const interval = ultOnly ? 1000 / 60 : 25;
    for (const hero of heroes) {
      const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: movie ? 1 : 2 });
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(base);
      await page.waitForURL('**/welcome');
      await page.waitForTimeout(1500); // wait for the dev server's initial reload
      await page.locator('#isle-name').fill('Phantom');
      await page.locator('button[type=submit]').click();
      await page.waitForURL('**/home');
      await page.goto(`${base}/sprite-lab?hero=${hero}&render=pixi&combat=1&distance=1`);
      await page.locator('app-sprite-lab').waitFor();
      await page.waitForFunction(() => ng.getComponent(document.querySelector('app-board')).pixiLive());
      const play = action => page.evaluate(a => {
        const lab = ng.getComponent(document.querySelector('app-sprite-lab'));
        lab.showGrid.set(false); lab.speed.set(1); lab.loop.set(false); lab.play(a);
      }, action);
      // Pixi preloads the sheet's effects when the hero appears. Wait for assets without spawning
      // a warm-up cast: legacy one-shots can outlive a lab reset while their animation finishes.
      await page.waitForLoadState('networkidle');
      // During frame-by-frame capture Web Animations can run ahead of the paused game clock
      // between an effect being mounted and Pixi taking over. Record only the Pixi effects.
      if (movie) await page.addStyleTag({ content: 'app-fx-sprite { visibility: hidden !important }' });
      await page.clock.install();
      await page.clock.pauseAt(await page.evaluate(() => Date.now() + 5000));
      const snapshot = () => page.evaluate(() => {
        const lab = ng.getComponent(document.querySelector('app-sprite-lab'));
        const board = ng.getComponent(document.querySelector('app-board'));
        const actor = lab.units()[0];
        return { actor: { r: actor.r, c: actor.c, shieldPct: actor.shieldPct }, log: lab.log().map(event => event.text),
          fx: lab.fx().map(effect => effect.name), visible: [...board.pixi.fxs.values()]
            .filter(effect => effect.sprite.visible).map(effect => effect.name) };
      });

      const { actor } = await snapshot();
      await page.evaluate(() => document.querySelector('.stage').scrollIntoView({ block: 'center', behavior: 'instant' }));
      const stage = await page.locator('.stage').boundingBox();
      const cell = stage.width / 16;
      const x = Math.round(stage.x + (actor.c + 1.44) * cell - 374);
      const y = Math.round(stage.y + (actor.r + 2.32) * cell);
      const clip = { x, y, width: 748, height: 490 };
      let frame = 0;
      const frameDir = '/tmp/phantom-dominion/' + (before ? 'before-' : '') + hero + (ultOnly ? '-ult' : '');
      if (movie) fs.mkdirSync(frameDir, { recursive: true });
      for (const [index, action] of ['skill', 'skill2', 'ult'].entries()) {
        if (ultOnly && action !== 'ult') continue;
        await play(action);
        const end = (hero === 'vaelric' ? [1250, 1500, 4600] : [2250, 1900, 3200])[index];
        const times = movie ? Array.from({ length: Math.round(end / interval) }, (_, i) => Math.round((i+1)*interval)) : timings[hero][index];
        let previous = 0;
        for (const time of times) {
          await page.clock.runFor(time - previous);
          previous = time;
          const path = movie ? frameDir + '/' + String(frame++).padStart(3, '0') + '.jpg'
            : out + '/' + hero + '-' + action + '-' + time + (before ? '-before' : '-after') + '.jpg';
          await page.screenshot({ clip: action === 'ult' ? { ...clip, x: Math.round(x + (hero === 'vaelric' ? -.25 : -.07)*cell) } : clip, type: 'jpeg', quality: movie ? 95 : 88, path });
          if (!movie) {
            const state = await snapshot();
            const prefix = hero === 'vaelric' ? 'vn' : 'dr';
            const slot = ['s1', 's2', 'ult'][index];
            assert(state.visible.some(name => name.startsWith(prefix + '-' + slot + '-')), path);

            process.stdout.write(hero + ' ' + action + ' ' + time + ' ' + state.visible.join(',') + '\n');
            report.push({hero, action, time, ...state});
          }
        }
        if (!movie) {
          const expiry = hero === 'draeven' && action !== 'skill2' ? 7500 : end + 350;
          await page.clock.runFor(expiry - previous);
        }
        if (!movie) assert.equal((await snapshot()).visible.length, 0, hero + ' ' + action + ' effects must finish');
      }
      await page.close();
    }
    assert.deepEqual(errors, []);
    if (!movie) {
      const path = out + (before ? '/before.json' : '/after.json');
      const other = fs.existsSync(path) ? JSON.parse(fs.readFileSync(path, 'utf8')).filter(x => !heroes.includes(x.hero)) : [];
      fs.writeFileSync(path, JSON.stringify([...report, ...other], null, 2) + '\n');
    }
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
