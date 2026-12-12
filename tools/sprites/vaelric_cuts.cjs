// Bake the A2 canvas animation into one target strip. Requires Playwright and Chromium.
const { chromium } = require('playwright');
const fs = require('node:fs');
const path = require('node:path');

function render() {
  const size = 240, frames = 128, fps = 60;
  const strip = document.createElement('canvas');
  strip.width = size * frames;
  strip.height = size;
  const ctx = strip.getContext('2d');
  const ruby = '#ff032d', pearl = '#ffe1cd';
  // Seconds after the first phantom at 1.92 s, angle in radians, held half-length.
  const strokes = [
    [0, -.60, 102], [.18, -2.36, 98], [.36, 1.70, 106],
    [.58, -.12, 110], [.82, -.88, 122], [1.05, 3.74, 128],
  ];
  const clamp = x => Math.max(0, Math.min(x, 1));
  const ease = x => { const t = clamp(x); return t*t*(3-2*t); };
  const pulse = (u, rise = .15, hold = .43) => ease(u/rise) * ease((1-u)/(1-hold));
  const rand = seed => { const n = Math.sin(seed*195.641+8.4312)*2169.073; return n-Math.floor(n); };

  function glow(x, y, width, height, alpha, color = ruby) {
    if (alpha < .002 || width <= 0) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(width, height);
    ctx.globalCompositeOperation = 'lighter';
    ctx.globalAlpha = clamp(alpha);
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, color);
    g.addColorStop(.28, color+'a6');
    g.addColorStop(.65, color+'2d');
    g.addColorStop(1, color+'00');
    ctx.fillStyle = g;
    ctx.fillRect(-1, -1, 2, 2);
    ctx.restore();
  }

  function spark(x, radius, alpha) {
    glow(x, 0, radius*.86, radius*.86, alpha*.74);
    glow(x, 0, radius, radius*.052, alpha, pearl);
    glow(x, 0, radius*.041, radius*.57, alpha*.85, '#fff7ec');
    glow(x, 0, radius*.24, radius*.24, alpha, '#ffe1bc');
  }

  // All facets share the same axis. The tip leads, then the tail catches up.
  function edge(start, end, radius, alpha) {
    if (end-start < 1 || alpha < .003) return;
    const mid = start+(end-start)*.55;
    glow(mid, 0, (end-start)*.64, radius*2.6, alpha*.58, '#c80025');
    ctx.save();
    ctx.globalAlpha = alpha;
    for (const [scale, color] of [[1.48,'#21000d64'], [1.15,'#13000cf5'], [.9,'#670012'],
      [.67,'#d10028'], [.47,'#ff0531'], [.28,'#ff6171'], [.14,'#fff6e9']]) {
      if (scale === .14) { ctx.shadowColor = '#ff052a'; ctx.shadowBlur = 5; }
      ctx.fillStyle = color;
      ctx.beginPath();
      ctx.moveTo(start, 0);
      ctx.lineTo(mid, -radius*scale);
      ctx.lineTo(end, 0);
      ctx.lineTo(mid, radius*scale);
      ctx.closePath();
      ctx.fill();
    }
    ctx.restore();
  }

  function strike(age, index) {
    const reach = index === 5 ? 214 : 185;
    const head = reach*(1-2*(1-clamp(age/.166))**3);
    const tail = reach*(2*ease((age-.086)/.372)-1);
    const alpha = pulse(age/.46, .085, .34);
    edge(tail, head, (index === 5 ? 17 : 13)*(1-.62*clamp(age/.4)), alpha);
    for (let j = 0; j < 12; j++) {
      const s = rand(13*index+j+27), u = (age-.008-j*.002)/.24;
      if (u <= 0 || u >= 1) continue;
      const x = reach*(1.52*(1-(1-u)**2)-.92+.3*s);
      const y = (j%2 ? 1 : -1)*(7+s*18)*(1.18-u*.9);
      glow(x, y, 16+s*29, 1+s, pulse(u)*.86, '#ff304f');
    }
    spark(head, 39, alpha*(1-ease(age/.215)));
    glow((tail+head)/2, 0, (head-tail)*.64, 4, alpha*.84, '#ff735a');
    const flash = pulse(age/.218, .16, .26);
    glow(0, 0, 108, 64, flash*.65);
    spark(0, 72, flash);
    for (let j = 0; j < 23; j++) {
      const seed = (index+2)*261+j*9, u = (age-.037*rand(seed))/.41;
      if (u <= 0 || u >= 1) continue;
      const angle = 1.4*(rand(seed+1)-.5)+Math.PI*(j%2);
      const d = 169*(.17+.82*rand(seed+2))*(1-(1-u)**2.6);
      ctx.save();
      ctx.rotate(angle);
      const a = pulse(u, .05, .29);
      glow(d, 0, 13, 5, a*.6);
      glow(d, 0, 17-11*u, 1.5+rand(seed+3)*2.7, a, j%2 ? pearl : '#ff2f46');
      ctx.restore();
    }
  }

  for (let i = 0; i < frames; i++) {
    const t = (i+.5)/fps, focus = ease((t-1.66)/.35);
    ctx.save();
    ctx.translate((i+.5)*size, size/2);
    ctx.beginPath();
    ctx.rect(-size/2, -size/2, size, size);
    ctx.clip();
    ctx.scale(.48, .48);
    strokes.forEach(([beat, angle, length], index) => {
      const age = t-beat;
      if (age < 0) return;
      ctx.save();
      ctx.rotate(angle);
      // Keep every scar. Only the travelling flash expires per stroke.
      // The sequence track fades the entire stack together after execution.
      const lock = ease(age/.14)*(.82+.18*focus);
      const mark = length*(1-.19*focus);
      edge(-mark, mark, index < 4 ? 5.6 : 6.3, lock);
      const u = (age*1.7+.42*index)%1;
      glow((2*u-1)*mark, 0, 30, 5, pulse(u)*lock);
      if (age < .46) strike(age, index);
      ctx.restore();
    });
    ctx.rotate(-.88);
    spark(0, 42+focus*60, pulse((t-1.06)/1.03, .4, .94));
    ctx.restore();
  }
  return strip.toDataURL().split(',')[1];
}

async function bake() {
  const browser = await chromium.launch({ executablePath: process.env.CHROME_BIN || '/usr/bin/chromium' });
  try {
    const page = await browser.newPage();
    const png = await page.evaluate(render);
    fs.writeFileSync(path.join(__dirname, '../../public/sprites/fx-vaelric-ult-cuts.png'), Buffer.from(png, 'base64'));
  } finally {
    await browser.close();
  }
}
bake().catch(error => { console.error(error); process.exitCode = 1; });
