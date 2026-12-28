// The hero sounds in real tower fights: records what leaves the game's mixer (WAV) and lists levels, voices, sounds per action, page errors
// and failed requests. Usage: VFX_URL=http://127.0.0.1:4302 node tools/dev/hero-sounds-battle.cjs <out dir>
// ONLY=a,b   SPEED=1|2|4   SECS=30   FLOOR=6   RENDER=pixi|dom   SIZE=844x390
const { chromium } = require('playwright');
const fs = require('node:fs');
const out = process.argv[2], base = process.env.VFX_URL || 'http://127.0.0.1:4302';
const [W, H] = (process.env.SIZE || '844x390').split('x').map(Number), speed = +(process.env.SPEED || 1), secs = +(process.env.SECS || 30), render = process.env.RENDER || 'pixi';
const TEAMS = { a: ['garrick', 'kael', 'aren', 'sylas', 'lysa'], b: ['bailong', 'moye', 'raven', 'fei', 'linxue'], c: ['yuezheng', 'draeven', 'vaelric', 'mordrienne', 'lucien'], d: ['garrick', 'raven', 'tangxun', 'nyra', 'elira'], e: ['han', 'kael', 'mirelle', 'sylvara', 'linxue'] };
// everything on its way to the speaker is also written down
const TAP = () => {
  window.__rec = []; window.__starts = 0;
  const connect = AudioNode.prototype.connect, start = AudioBufferSourceNode.prototype.start;
  AudioNode.prototype.connect = function (to, ...r) {
    if (to instanceof AudioDestinationNode && !this.__tap) {
      const p = this.context.createScriptProcessor(4096, 2, 2); p.__tap = true; window.__rate = this.context.sampleRate;
      p.onaudioprocess = e => { const l = e.inputBuffer.getChannelData(0), r = e.inputBuffer.getChannelData(1), a = new Float32Array(l.length * 2); l.forEach((v, i) => { a[2 * i] = v; a[2 * i + 1] = r[i]; }); window.__rec.push(a); };
      connect.call(this, p); connect.call(p, to);
    }
    return connect.call(this, to, ...r);
  };
  AudioBufferSourceNode.prototype.start = function (...a) { window.__starts++; return start.apply(this, a); };
};
(async () => {
  fs.mkdirSync(out, { recursive: true });
  const browser = await chromium.launch({ args: ['--enable-unsafe-swiftshader'] });
  const run = async key => {
    const ids = TEAMS[key], page = await browser.newPage({ viewport: { width: W, height: H } }), errors = [], lost = [], loaded = new Set();
    page.on('pageerror', e => errors.push(e.message));
    page.on('response', r => { if (r.status() >= 400) lost.push(r.url()); if (r.url().includes('/hero-sfx/')) loaded.add(r.url()); });
    await page.addInitScript(TAP);
    await page.goto(`${base}/welcome`);
    await page.locator('#isle-name').fill('SoundReview');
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
    await page.goto(`${base}/battle?floor=${process.env.FLOOR || 6}&mode=tower&go=1&render=${render}`);
    await page.mouse.click(W / 2, 4); // browsers keep a page silent until it is touched
    await page.waitForFunction(() => { const e = document.querySelector('app-battle'); return e && ng.getComponent(e).running?.(); }, null, { timeout: 60000 });
    await page.evaluate(speed => {
      const c = ng.getComponent(document.querySelector('app-battle')), f = c.fightSound, log = window.__log = { play: [], acts: {}, most: 0, frames: 0, t0: performance.now(), heard: {} };
      c.speed.set(speed); c.autoUlt.set(true); c.engine.autoUlt = true; window.__rec.length = 0; window.__starts = 0;
      const play = f.play.bind(f), hear = f.hear.bind(f), begin = f.actions.begin.bind(f.actions);
      f.play = v => { const r = play(v); log.play.push([performance.now() - log.t0, v.file, +v.gain.toFixed(2), +v.delay.toFixed(3), !!r]); log.most = Math.max(log.most, f.actions.voices() + 1); return r; };
      f.hear = (e, ...r) => { if (e.type === 'attack' || e.type === 'cast') { const u = c.engine.units.find(u => u.id === e.src); if (u?.heroId) { const k = u.heroId + '-' + (e.type === 'attack' ? 'attack' : e.kind); log.acts[k] = (log.acts[k] ?? 0) + 1; const n = f.actions.acts.length; hear(e, ...r); if (f.actions.acts.length > n) log.heard[k] = (log.heard[k] ?? 0) + 1; return; } } hear(e, ...r); };
      const beat = () => { log.frames++; requestAnimationFrame(beat); }; beat();
    }, speed);
    const end = Date.now() + secs * 1000;
    while (Date.now() < end && !(await page.evaluate(() => { const c = ng.getComponent(document.querySelector('app-battle')); for (const u of c.engine.units) if (u.heroId && u.alive) u.hp = Math.max(u.hp, u.maxHp * .6); return !!c.result(); }))) await page.waitForTimeout(250);
    const r = await page.evaluate(() => {
      const n = window.__rec.reduce((n, a) => n + a.length, 0), all = new Int16Array(n); let i = 0, peak = 0;
      for (const a of window.__rec) for (const v of a) { peak = Math.max(peak, Math.abs(v)); all[i++] = Math.max(-1, Math.min(1, v)) * 32767; }
      const b = new Uint8Array(all.buffer), parts = []; for (let k = 0; k < b.length; k += 32768) parts.push(String.fromCharCode(...b.subarray(k, k + 32768)));
      const log = window.__log, secs = (performance.now() - log.t0) / 1000;
      return { pcm: btoa(parts.join('')), rate: window.__rate, peak, starts: window.__starts, most: log.most, refused: log.play.filter(p => !p[4]).map(p => p[1]), acts: log.acts, heard: log.heard, fps: log.frames / secs, secs, play: log.play };
    });
    const pcm = Buffer.from(r.pcm, 'base64'), h = Buffer.alloc(44);
    h.write('RIFF'); h.writeUInt32LE(36 + pcm.length, 4); h.write('WAVEfmt ', 8); h.writeUInt32LE(16, 16); h.writeUInt16LE(1, 20); h.writeUInt16LE(2, 22); h.writeUInt32LE(r.rate, 24); h.writeUInt32LE(r.rate * 4, 28); h.writeUInt16LE(4, 32); h.writeUInt16LE(16, 34); h.write('data', 36); h.writeUInt32LE(pcm.length, 40);
    fs.writeFileSync(`${out}/${key}-x${speed}.wav`, Buffer.concat([h, pcm]));
    fs.writeFileSync(`${out}/${key}-x${speed}.json`, JSON.stringify(r.play));
    const silent = Object.keys(r.acts).filter(k => !r.heard[k]);
    console.log(key, 'x' + speed, render, JSON.stringify({ secs: +r.secs.toFixed(1), fps: Math.round(r.fps), files: loaded.size, sounds: r.starts, mostAtOnce: r.most, peak: +r.peak.toFixed(2), refused: [...new Set(r.refused)], neverHeard: silent, errors, lost }));
    console.log('   ', Object.entries(r.acts).map(([k, n]) => `${k} ${r.heard[k] ?? 0}/${n}`).join('  '));
    await page.close();
  };
  const keys = Object.keys(TEAMS).filter(k => !process.env.ONLY || process.env.ONLY.split(',').includes(k));
  for (let i = 0; i < keys.length; i += 2) await Promise.all(keys.slice(i, i + 2).map(k => run(k).catch(e => console.log(k, 'FAILED', String(e).slice(0, 300)))));
  await browser.close();
})();
