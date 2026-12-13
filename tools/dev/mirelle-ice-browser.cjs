// Isolated Desktop lab capture: real renderer and authoritative field lifecycle.
const { chromium } = require('playwright');
const fs = require('node:fs');
const assert = require('node:assert/strict');
const out = 'docs/reviews/mirelle-ice-vfx';
(async () => {
  const browser = await chromium.launch({ executablePath: '/usr/bin/chromium', headless: true,
    args: ['--no-sandbox', '--disable-dev-shm-usage', '--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 1000 }, deviceScaleFactor: 2 });
  await page.clock.install();
  const errors = [];
  page.on('pageerror', e => errors.push(e.message));
  const base = process.env.MIRELLE_TEST_URL || 'http://127.0.0.1:4200';
  const report = [];
  async function open(hero, render = 'pixi') {
    await page.goto(`${base}/sprite-lab?hero=${hero}&render=${render}&formation=field`);
    if (await page.locator('#isle-name').count()) {
      await page.locator('#isle-name').fill('Ice VFX review');
      await page.locator('button[type=submit]').click();
      await page.waitForURL('**/home');
      await page.goto(`${base}/sprite-lab?hero=${hero}&render=${render}&formation=field`);
    }
    await page.locator('app-sprite-lab').waitFor();
    await page.waitForTimeout(1500);
  }
  async function play(action, speed = 0.5) {
    await page.evaluate(({a, speed}) => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.loop.set(false); c.speed.set(speed); c.play(a); }, {a: action, speed});
  }
  async function state() {
    return page.evaluate(() => {
      const c = ng.getComponent(document.querySelector('app-sprite-lab'));
      const b = ng.getComponent(document.querySelector('app-board'));
      return { fx: c.fx().map(f => f.name), pixi: b.pixiLive(),
        snow: b.pixi?.emitters.filter(e => e.duration === Infinity).map(e => e.particles.length) ?? [] };
    });
  }
  async function capture(name) {
    await page.clock.pauseAt(await page.evaluate(() => Date.now() + 100));
    report.push({ name, ...await state() });
    const box = await page.locator('.stage').boundingBox();
    const scroll = await page.evaluate(() => ({x: scrollX, y: scrollY}));
    await page.screenshot({ fullPage: true, clip: {...box, x: box.x + scroll.x, y: box.y + scroll.y}, path: `${out}/${name}.jpg`, type: 'jpeg', quality: 90 });
    await page.clock.resume();
  }
  try {
    await page.goto(base);
    await page.waitForURL('**/welcome');
    await page.locator('#isle-name').fill('Ice VFX review');
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/home');
    await open('mordrienne');
    await play('ult'); await page.waitForTimeout(6000); await capture('reference-mordrienne');
    await open('mirelle');
    await play('skill2', 0.25); await page.waitForTimeout(5500); await capture('s2-erupt');
    await play('skill2', 0.25); await page.waitForTimeout(7300); await capture('s2-shatter');
    await play('ult'); await page.waitForTimeout(5000); await capture('ult-held');
    assert((await state()).fx.includes('mf-ult-field'));
    assert(report.at(-1).snow.some(n => n > 0));
    await page.waitForTimeout(2200); await capture('ult-late');
    assert(report.at(-1).snow.some(n => n > 0));
    await page.waitForFunction(() => ng.getComponent(document.querySelector('app-sprite-lab')).fx().some(f => f.name === 'mf-ult-shatter'), { timeout: 15000 });
    await page.waitForTimeout(180); await capture('ult-collapse');
    await page.waitForTimeout(2500);
    assert.equal((await state()).snow.length, 0);
    assert(!(await state()).fx.some(n => n.startsWith('mf-ult-')));
    await play('ult'); await page.waitForTimeout(5000);
    await play('idle'); await page.waitForTimeout(150);
    assert.equal((await state()).snow.length, 0);
    await open('mirelle', 'dom'); await play('ult');
    await page.waitForTimeout(5000); await capture('ult-dom');
    assert((await state()).fx.includes('mf-ult-field'));
    assert.deepEqual(errors, []);
    fs.writeFileSync(`${out}/browser-report.json`, JSON.stringify({ viewport: '1440x1000 DPR2', errors, checks: 'held snow, late snow, natural expiry, cancellation, DOM fallback', captures: report }, null, 2));
  } finally { await browser.close(); }
})().catch(e => { console.error(e); process.exitCode = 1; });
