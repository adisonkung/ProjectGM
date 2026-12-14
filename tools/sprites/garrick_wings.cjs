// Run from repo root with @napi-rs/canvas 1.2.1, then npm run sprites:optimize.
// The four feather textures are independent ImageGen assets. The animation is sampled in game seconds.
const { createCanvas, loadImage } = require('@napi-rs/canvas'),
  fs = require('node:fs');
const { sin, cos, PI, exp, abs } = Math,
  tau = PI * 2;
const blue = '#165eff',
  sky = '#46caff',
  gold = '#ffbf4d',
  white = '#fff9e4';
const rand = (i) => (((sin(i * 871.35 + 12) * 31003) % 1) + 1) % 1;
function ease(a, b, t) {
  const p = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return p * p * (3 - 2 * p);
}
let c;
const feathers = [];
async function paintFeathers() {
  const art = await loadImage(__dirname + '/garrick/feathers.png');
  for (const y of [10, 313, 616, 920]) {
    const tex = createCanvas(600, 150),
      ctx = tex.getContext('2d');
    ctx.drawImage(art, 25, y, 1200, 300, 0, 0, 600, 150);
    const pixels = ctx.getImageData(0, 0, 600, 150),
      d = pixels.data;
    for (let n = 0; n < d.length; n += 4) {
      const alpha = Math.max(d[n], d[n + 1], d[n + 2]);
      d[n + 3] =
        255 * ease(5, 138, alpha) * ease(0, 7, Math.min(Math.floor(n / 2400), 149 - Math.floor(n / 2400)));
    }
    ctx.putImageData(pixels, 0, 0);
    feathers.push(tex);
  }
}
function feather(type, x, y, angle, len, width, a) {
  if (a <= 0 || len <= 0) return;
  c.save();
  c.translate(x, y);
  c.rotate(angle);
  c.globalAlpha = a;
  c.drawImage(feathers[type], 0, -width * 0.68, len, width);
  c.restore();
}
function glow(x, y, w, h, col, a) {
  if (a <= 0) return;
  c.save();
  c.translate(x, y);
  c.scale(w, h);
  c.globalCompositeOperation = 'lighter';
  const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
  g.addColorStop(0, col);
  g.addColorStop(0.37, col + '73');
  g.addColorStop(1, col + '00');
  c.fillStyle = g;
  c.globalAlpha = Math.min(1, a);
  c.fillRect(-1, -1, 2, 2);
  c.restore();
}
function spark(x, y, r, col, a) {
  glow(x, y, r * 3.2, r * 3.2, col, a * 0.53);
  c.fillStyle = col;
  c.globalAlpha = a;
  c.beginPath();
  c.arc(x, y, r, 0, tau);
  c.fill();
}
function star(x, y, r, a) {
  glow(x, y, r, r, sky, a * 0.82);
  glow(x, y, r * 0.62, r * 0.62, gold, a);
  glow(x, y, r * 1.48, r * 0.065, white, a);
  glow(x, y, r * 0.055, r * 1.38, white, a);
  glow(x, y, r * 0.23, r * 0.22, white, a);
}
// Each layer fans out from a rising shoulder, with delayed tips on the downstroke.
function wing(t, side) {
  c.save();
  c.scale(side, 1);
  const charge = ease(0, 0.39, t),
    open = ease(0.39, 0.71, t);
  const fade = 1 - ease(0.94, 1.47, t);
  glow(55 + open * 43, -91, 104, 104, blue, charge * fade * 0.85);
  for (let row = 0; row < 3; row++) {
    for (let j = 10; j >= 0; j--) {
      const v = j / 10,
        clock = t - 0.085 * v - row * 0.03;
      const span = ease(0.39, 0.72, clock),
        release = ease(0.89, 1.47, clock);
      const bend = 0.16 * sin(10 * (clock - 0.64)) * span;
      const angle = -1.39 + 0.67 * v + span * (0.86 + 0.44 * v) + bend - 0.21 * release;
      const x = 6 + (38 - 26 * v) * span + release * (14 + v * 15);
      const y = -41 - charge * (60 - 43 * v) + span * (2 + 17 * v) - release * (15 + 21 * rand(j));
      const length = (132 - 56 * v) * (1 - row * 0.24) * (0.31 + 0.39 * charge + 0.42 * span);
      const a = charge * (1 - ease(1.03 - 0.14 * v, 1.48 - 0.07 * v, t));
      const type = row === 0 ? 1 : row === 1 ? 2 : j === 0 || j === 10 ? 3 : 0;
      feather(type, x, y + row * 4, angle - 0.095 * row, length, length * (0.33 + 0.04 * row), a);
    }
  }
  for (let i = 0; i < 8; i++) {
    const b = i / 7;
    feather(i === 0 ? 3 : 2, 5, -51 + b * 11, -1.12 + 1.14 * b + sin(t * 8) * 0.12, 87 - b * 41, 22, open * fade);
  }
  for (let i = 0; i < 30; i++) {
    const q = (t - 0.56 - 0.27 * rand(i)) / 0.67;
    if (q < 0 || q > 1) continue;
    const x = 44 + 120 * rand(i + 4) + q * 36;
    const y = -69 - 69 * rand(i + 6) - 60 * q + 101 * q * q;
    feather(i % 4, x, y, 4 * q + i, 10 + 13 * rand(i + 7), 6 * abs(sin(7 * q + i)) + 1, sin(PI * q) * 0.94);
  }
  c.restore();
}
function main(t) {
  const charge = ease(0.01, 0.32, t) * (1 - ease(0.52, 0.88, t));
  const pulse = exp(-(((t - 0.54) / 0.105) ** 2));
  const fade = ease(0, 0.3, t) * (1 - ease(0.98, 1.47, t));
  glow(0, -86, 130, 147, blue, 0.62 * fade);
  const corona = ease(0.3, 0.68, t) * (1 - ease(0.86, 1.34, t));
  for (let i = 0; i < 52; i++) {
    const b = (i * tau) / 52 + 0.17 * t,
      r = 67 + sin(7 * t + i) * 11 + rand(i) * 14;
    spark(cos(b) * r, -84 + sin(b) * r, .7 + rand(i) * 1.7, gold, corona);
  }
  wing(t, 1);
  wing(t, -1);
  const x = -16,
    y = -57 - 21 * ease(0.01, 0.29, t);
  for (let i = 0; i < 104; i++) {
    const q = (rand(i) + t * 1.83) % 1,
      b = i * 2.4 + q * 1.8;
    spark(
      x + cos(b) * 99 * (1 - q),
      y + sin(b) * 78 * (1 - q),
      0.5 + rand(i + 4),
      i % 3 ? sky : gold,
      sin(q * PI) * charge,
    );
  }
  glow(0, -118, 53, 148, sky, pulse);
  star(x, y, 46 + 48 * pulse, charge);
  star(0, -122, 36 + 13 * sin(t * 9), ease(0.51, 0.76, t) * (1 - ease(0.95, 1.38, t)));
}
function burst(t) {
  const u = 1 - exp(-4.7 * t),
    fade = 1 - ease(0.19, 1, t);
  glow(0, -7, 56 + u * 174, 37, blue, fade);
  glow(0, -4, 38 + u * 158, 10, white, fade * 0.92);
  for (let i = 0; i < 188; i++) {
    const q = t / (0.45 + 0.55 * rand(i)),
      a = i * 2.4;
    if (q >= 1) continue;
    const r = (1 - (1 - q) ** 3) * (74 + 151 * rand(i + 17));
    const x = r * cos(a),
      y = sin(a) * r * 0.18 - 4 - (0.13 + rand(i + 5) ** 3) * 72 * sin(q * PI);
    spark(x, y, 0.55 + rand(i + 32) * 1.34, i % 3 ? white : sky, (1 - q) ** 0.72);
  }
  for (let side of [-1, 1]) {
    c.save();
    c.scale(side, 1);
    for (let j = 0; j < 20; j++) {
      const q = (t - rand(j) * 0.14) / 0.84;
      if (q < 0 || q >= 1) continue;
      const r = (1 - (1 - q) ** 2) * (65 + rand(j + 10) * 140);
      feather(
        j % 4,
        r,
        -5 - sin(q * PI) * (21 + 56 * rand(j + 3)),
        q * 3 - 1,
        13 + 16 * rand(j),
        7,
        sin(q * PI) ** 0.7,
      );
    }
    c.restore();
  }
}
function ward(phase, ally) {
  const a = phase * tau,
    lift = sin(a) * 4;
  glow(0, 0, 77, 17, blue, 0.94);
  glow(0, -3, 60, 7, sky, 0.76);
  glow(0, -34, 52, 58, blue, 0.38);
  for (let side of [-1, 1]) {
    c.save();
    c.scale(side, 1);
    for (let i = 0; i < 8; i++) {
      const q = i / 7;
      const r = ally ? 41 : 62;
      feather(
        i === 0 ? 3 : i % 2 ? 2 : 1,
        7 + q * 9,
        -14 + q * 12,
        -1.06 + 0.89 * q + 0.14 * sin(a - q * 2),
        r * (1 - q * 0.49) + lift,
        17 - q * 6,
        0.88,
      );
    }
    for (let j = 0; j < 31; j++) {
      const q = (rand(j) + phase * (1 + (j % 2))) % 1;
      spark(
        17 + rand(j + 5) * 43 + 6 * sin(a + j),
        -q * (44 + rand(j + 2) * 58),
        0.6 + rand(j + 10),
        j % 3 ? sky : gold,
        sin(PI * q) * 0.92,
      );
    }
    c.restore();
  }
}
function bake(key, n, w, h, feet, draw) {
  const canvas = createCanvas(w * n, h);
  c = canvas.getContext('2d');
  for (let i = 0; i < n; i++) {
    c.save();
    c.translate(i * w, 0);
    c.beginPath();
    c.rect(0, 0, w, h);
    c.clip();
    c.translate(w / 2, feet);
    draw(i);
    c.restore();
  }
  fs.writeFileSync('public/sprites/fx-garrick-ult-' + key + '.png', canvas.toBuffer('image/png'));
}
(async () => {
  await paintFeathers();
  bake('wings', 54, 448, 326, 284, (i) => main((i + 0.5) * 0.028));
  bake('plumes', 36, 480, 202, 145, (i) => burst((i + 0.5) * 0.028));
  bake('mantle', 40, 168, 146, 118, (i) => ward(i / 40, false));
  bake('pinions', 40, 160, 132, 108, (i) => ward(i / 40, true));
})();
