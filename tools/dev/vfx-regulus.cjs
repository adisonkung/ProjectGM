// The attacks of Regulus, frame by frame on the real battle page: the fight is stopped and his clock and volley are set by hand,
// so two versions of the scene can be laid side by side.
// VFX_URL=http://127.0.0.1:4302 [ONLY=blade,lance,rain,barrage,wake] [FPS=24] node tools/dev/vfx-regulus.cjs <out dir>
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4302', FPS = +(process.env.FPS || 24);
let START = 50;
// name: seconds before the volley, seconds after it began, phase two, the volley
const TAKES = {
  blade: { from: -.2, to: 1.7, v: { kind: 'blade', duration: .85 }, one: 1 },
  lance: { from: -.2, to: 3, v: { kind: 'lance', duration: 1.8 }, one: 3 },
  rain: { from: -.2, to: 4.2, two: true, v: { kind: 'rain', duration: 3 } },
  barrage: { from: -.2, to: 6, two: true, v: { kind: 'barrage', duration: 2.4, barrage: { lane: 1, interval: .15, weapons: [1, 0, 3, 2, 1, 3, 0, 2, 1, 0, 2, 3, 0, 1, 3, 2] } } },
  wake: { from: 1.2, to: 4.2, wake: true },
};
(async () => {
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const page = await browser.newPage({ viewport: { width: 1440, height: 860 } });
  page.on('pageerror', e => console.log('page error', e.message));
  await page.goto(`${base}/welcome`);
  await page.locator('#isle-name').fill('VfxReview');
  await page.waitForTimeout(500);
  await page.locator('button[type=submit]').click();
  await page.waitForURL('**/home');
  await page.goto(`${base}/battle?raid=normal&go=1&render=pixi`);
  await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 90000 });
  await page.waitForFunction(() => ng.getComponent(document.querySelector('app-battle')).engine.fightTime > 1.2, null, { timeout: 60000 });
  await page.evaluate(() => {
    const c = ng.getComponent(document.querySelector('app-battle'));
    c.stopLoop(); c.volley.set(null); c.floats.set([]);
  });
  const view = await page.locator('.screen').first().boundingBox();
  for (const name of (process.env.ONLY || Object.keys(TAKES).join()).split(',')) {
    const take = TAKES[name], dir = `${out}/${name}`;
    fs.rmSync(dir, { recursive: true, force: true }); fs.mkdirSync(dir, { recursive: true });
    for (let i = 0; i < Math.round((take.to - take.from) * FPS); i++) {
      await page.evaluate(([take, start, t]) => {
        const c = ng.getComponent(document.querySelector('app-battle'));
        const heroes = c.views().filter(u => u.side !== 'enemy' && u.alive).map(u => u.id);
        c.phaseAt.set(take.wake ? start : take.two ? start - 20 : -100);
        if (take.v && !(c.volley()?.start === start && c.volley()?.kind === take.v.kind)) {
          const hits = take.one != null ? [heroes[take.one % heroes.length]] : heroes;
          c.volley.set({ ...take.v, start, target: hits[0], hits });
        }
        if (!take.v) c.volley.set(null);
        const b = ng.getComponent(document.querySelector('app-board'));
        c.time.set(start + t + b.gameStep() * b.speed() * (1 - (b.alpha()?.() ?? 1)));
        ng.applyChanges(c);
        return new Promise(r => requestAnimationFrame(() => requestAnimationFrame(r)));
      }, [take, START, take.from + i / FPS]);
      await page.screenshot({ path: `${dir}/${String(i).padStart(4, '0')}.jpg`, type: 'jpeg', quality: 90, ...(view ? { clip: view } : {}) });
    }
    START += 30;                                                      // his clock only runs forward
    console.log(name, fs.readdirSync(dir).length, 'frames');
  }
  await browser.close();
})().catch(e => { console.error(e); process.exit(1); });
