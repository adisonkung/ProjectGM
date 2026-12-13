// Desktop actual-engine, frozen-clock captures. Run against `ng serve`.
const { chromium } = require('playwright');
const assert = require('node:assert/strict');
const fs = require('node:fs');
const before = process.env.BASTION_BEFORE === '1';
const onlyGuard = process.env.BASTION_ONLY_GUARD === '1';
const guardians = process.env.BASTION_GUARDIANS === '1';
const threeStar = guardians || process.env.BASTION_THREE_STAR === '1';
const base = process.env.BASTION_URL || 'http://localhost:4200';
const out = guardians ? 'docs/reviews/bastion-vfx/guardians' : threeStar ? 'docs/reviews/bastion-vfx/three-star' : 'docs/reviews/bastion-vfx';

(async () => {
  const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', headless: true,
    args: ['--no-sandbox', '--enable-unsafe-swiftshader'] });
  try {
    const report = [];
    const errors = [];
    fs.mkdirSync(out, { recursive: true });
    const heroes = process.env.BASTION_HERO ? [process.env.BASTION_HERO] : ['garrick', 'yuezheng'];
    for (const hero of heroes) {
      const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 2 });
      page.on('pageerror', error => errors.push(error.message));
      await page.goto(base);
      await page.waitForURL('**/welcome');
      await page.waitForTimeout(1500); // wait for the dev server's initial reload
      await page.locator('#isle-name').fill('BastionVFX');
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
      async function capture(label, time) {
        const state = await snapshot();
        const stage = await page.locator('.stage').boundingBox();
        const scroll = await page.evaluate(() => ({ x: scrollX, y: scrollY }));
        // 16 columns, 9 stage aspect rows. Crop the same battlefield region in both revisions.
        const cell = stage.width / 16;
        const left = threeStar ? 3.6 : 2.65;
        const top = guardians ? 4.24 : threeStar ? 3.7 : 3.18;
        const x = stage.x + scroll.x + (state.actor.c + .5 - left) * cell;
        const y = stage.y + scroll.y + (state.actor.r + 5.4 - top) * cell;
        await page.screenshot({ fullPage: true, clip: { x, y, width: (threeStar ? 7.2 : 5.5) * cell, height: (guardians ? 5.79 : threeStar ? 5.25 : 4.35) * cell },
          path: `${out}/${hero}-${label}-${before ? 'before' : 'after'}.jpg`, type: 'jpeg', quality: 92 });
        report.push({ hero, label, time, ...state });
        return state;
      }
      const prefix = hero === 'garrick' ? 'gr' : 'yz';
      await play('skill');
      const guardTime = hero === 'garrick' ? 670 : guardians ? 510 : 385;
      await page.clock.runFor(guardTime);
      const buff = await capture('s1', guardTime / 1000);
      assert(!buff.visible.some(name => name.startsWith(`${prefix}-ult-`)), JSON.stringify(buff));
      if (!before) assert(buff.visible.includes(`${prefix}-s1-aura`), JSON.stringify(buff));
      if (guardians) {
        assert(buff.visible.includes(`${prefix}-s1-main`), JSON.stringify(buff));
        await page.clock.runFor(1050);
        const active = await capture('buff', (guardTime + 1050) / 1000);
        assert(active.visible.includes(`${prefix}-s1-aura`) && !active.visible.includes(`${prefix}-s1-main`));
      }
      await page.clock.runFor(guardians ? 2550 : 3600);
      if (!before) assert(!(await snapshot()).fx.includes(`${prefix}-s1-aura`), 'guard must expire');
      if (onlyGuard) { await page.close(); continue; }
      await play('ult');
      const peak = hero === 'garrick' ? (threeStar ? 1120 : 960) : (threeStar ? 1770 : 1620);
      const chargeTime = hero === 'garrick' ? 640 : 1000;
      if (!before) {
        await page.clock.runFor(chargeTime);
        const charge = await capture('charge', chargeTime / 1000);
        assert(charge.visible.includes(hero === 'garrick' ? 'gr-ult-main' : 'yz-ult-charge'), JSON.stringify(charge));
      }
      await page.clock.runFor(before ? peak : peak - chargeTime);
      const ultimate = await capture('ult', peak / 1000);
      if (!before) assert(ultimate.visible.includes(hero === 'garrick' ? 'gr-ult-main' : 'yz-ult-impact'), JSON.stringify(ultimate));
      if (threeStar && !before) assert(ultimate.visible.includes(`${prefix}-ult-wave`), JSON.stringify(ultimate));
      await page.clock.runFor(2400 - peak);
      const linger = await capture('linger', 2.4);
      if (!before) assert(linger.visible.includes(hero === 'garrick' ? 'gr-ult-aura' : 'yz-ult-field-back'), JSON.stringify(linger));
      await page.clock.runFor(5200);
      if (!before) {
        const expired = await snapshot();
        assert(!expired.fx.some(name => name.startsWith(`${prefix}-ult-`)), 'ultimate visuals must expire');
        assert.equal(expired.actor.shieldPct, 0, 'shield bar must clear once the shield expires');
      }
      await page.close();
    }
    assert.deepEqual(errors, []);
    const reportPath = `${out}/${before ? 'before' : 'after'}.json`;
    const finalReport = onlyGuard ? JSON.parse(fs.readFileSync(reportPath, 'utf8')).report.map(previous =>
      report.find(capture => capture.hero === previous.hero && capture.label === previous.label) ?? previous) : report;
    fs.writeFileSync(reportPath, JSON.stringify({ viewport: '1440x1000 DPR2', report: finalReport, errors }, null, 2) + '\n');
  } finally {
    await browser.close();
  }
})().catch(error => { console.error(error); process.exitCode = 1; });
