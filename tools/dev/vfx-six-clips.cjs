// Before / after clips of the six effects from the real sprite lab, stepped on a frozen page clock (30 fps, exact times).
// node tools/dev/vfx-six-clips.cjs <before url> <after url> <out dir>   (two dev servers: the base commit and this branch)
const { chromium } = require('playwright');
const { spawn } = require('node:child_process');
const fs = require('node:fs');
const [before, after, out] = process.argv.slice(2);
const CASES = [
  ['tangxun-s1', 'tangxun', 'skill', 3, 'forest-1', 1.9, 'ถังซวิ่น · S1 เขี้ยวทะลวง'], ['tangxun-s2', 'tangxun', 'skill2', 3, 'misty-1', 2.1, 'ถังซวิ่น · S2 โซ่ตัดเงา'],
  ['raven-ult', 'raven', 'ult', 1, 'forest-1', 3.1, 'เรเวน · อัลติ ขวานพิฆาตทมิฬ'], ['yuezheng-s2', 'yuezheng', 'skill2', 1, 'forest-1', 1.4, 'เยว่เจิ้ง · S2 โล่พยัคฆ์ทลายประตู'],
  ['kael-s1', 'kael', 'skill', 1, 'forest-1', 1.6, 'เคล · S1 คมดาบแยกเกราะ'], ['kael-s2', 'kael', 'skill2', 1, 'misty-1', 1.9, 'เคล · S2 กากบาทไม่หยุดยั้ง'],
];
const FONT = process.env.VFX_FONT || '/usr/share/fonts/opentype/tlwg/Loma-Bold.otf';
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const shoot = async (base, side, [name, hero, kind, distance, bg, secs]) => {
    const ctx = await browser.newContext({ viewport: { width: 1280, height: 900 }, deviceScaleFactor: 1.75 });
    const page = await ctx.newPage();
    await page.clock.install();                   // from the start: swapping clocks later sends the board's motion filter backwards
    await page.goto(base);
    await page.waitForURL('**/welcome');
    await page.locator('#isle-name').fill('VfxReview');
    await page.waitForTimeout(400);
    await page.locator('button[type=submit]').click();
    await page.waitForURL('**/home');
    await page.goto(`${base}/sprite-lab?render=pixi&combat=1&hero=${hero}&distance=${distance}&enemy=alpha_wolf&bg=${bg}`);
    await page.locator('app-sprite-lab').waitFor();
    await page.waitForTimeout(1500);
    const play = () => page.evaluate(a => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.speed.set(1); c.loop.set(false); c.play(a); }, kind);
    await play();
    await page.waitForTimeout(4200);
    // a knockback in the warm-up leaves the target a cell further: back to the starting cells
    await page.evaluate(d => { const c = ng.getComponent(document.querySelector('app-sprite-lab')); c.reset(); const [me, a] = c.units(); c.place(a.id, { r: me.r, c: me.c + d }); }, distance);
    await page.clock.pauseAt(await page.evaluate(() => Date.now() + 3000));
    const box = await page.locator('.stage').boundingBox();
    const clip = { x: box.x + 215, y: box.y + 170, width: 360, height: 260 };
    const dir = fs.mkdtempSync('/tmp/vfx-six-');
    const n = Math.round(secs * 30);
    for (let i = 0; i < n; i++) {
      if (i === 6) await play();
      await page.clock.runFor(i % 3 ? 33 : 34);
      await page.screenshot({ path: `${dir}/${String(i).padStart(3, '0')}.jpg`, type: 'jpeg', quality: 92, clip });
    }
    await ctx.close();
    return dir;
  };
  const one = async c => {
    const [a, b] = await Promise.all([shoot(before, 'a', c), shoot(after, 'b', c)]);
    const label = (t, color) => `drawtext=fontfile=${FONT}:text='${t}':x=14:y=12:fontsize=22:fontcolor=${color}`;
    const pad = 'scale=630:454:flags=lanczos,pad=634:500:2:46:color=0x0f0c0e';
    const f = `[0:v]${pad},${label(c[6] + '   |   เดิม', '0xbeb6b0')}[x];[1:v]${pad},${label('ใหม่', '0xffd68c')}[y];[x][y]hstack`;
    const ff = spawn('ffmpeg', ['-v', 'error', '-y', '-framerate', '30', '-i', `${a}/%03d.jpg`, '-framerate', '30', '-i', `${b}/%03d.jpg`, '-filter_complex', f,
      '-c:v', 'libx264', '-crf', '19', '-pix_fmt', 'yuv420p', '-movflags', '+faststart', `${out}/${c[0]}.mp4`], { stdio: 'inherit' });
    await new Promise(r => ff.on('exit', r));
    for (const d of [a, b]) fs.rmSync(d, { recursive: true });
    console.log(c[0]);
  };
  const todo = CASES.filter(c => !process.env.ONLY || process.env.ONLY.split(',').includes(c[0]));
  await Promise.all([0, 1].map(async k => { for (let i = k; i < todo.length; i += 2) await one(todo[i]).catch(e => console.log(todo[i][0], 'FAILED', String(e).slice(0, 300))); }));
  await browser.close();
})();
