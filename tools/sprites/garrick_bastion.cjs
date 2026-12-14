// Run from repo root with @napi-rs/canvas 1.2.1, then npm run sprites:optimize.
const { createCanvas, loadImage } = require('@napi-rs/canvas'),
  fs = require('node:fs');
const { sin, cos, PI, exp, abs } = Math,
  tau = PI * 2;
const blue = '#165eff',
  sky = '#46caff',
  frost = '#b5ecff',
  white = '#ffffff';
const rand = (i) => (((sin(i * 871.35 + 12) * 31003) % 1) + 1) % 1;
function ease(a, b, t) {
  const p = Math.max(0, Math.min(1, (t - a) / (b - a)));
  return p * p * (3 - 2 * p);
}
let c;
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
  glow(x, y, r * 0.62, r * 0.62, frost, a);
  glow(x, y, r * 1.48, r * 0.065, white, a);
  glow(x, y, r * 0.055, r * 1.38, white, a);
  glow(x, y, r * 0.23, r * 0.22, white, a);
}
let art;
function shield(x, y, w, h, a, light) {
  glow(x, y, w * 0.86, h * 0.78, blue, a * 0.94);
  c.globalAlpha = a;
  c.drawImage(art, 1180, 237, 350, 525, x - w / 2, y - h / 2, w, h);
  star(x, y - h * 0.032, w * 0.54, light * a);
}
function main(t) {
  const fade = 1 - ease(1, 1.46, t),
    rise = 1 - (1 - ease(0, 0.49, t)) ** 2;
  const y = -153 * rise,
    flash = exp(-(((t - 0.52) / 0.085) ** 2));
  glow(0, -4, 222, 29, blue, fade * rise);
  glow(0, y + 20, 214, 90, sky, fade * rise * 0.65);
  c.save();
  c.beginPath();
  c.rect(-217, -275, 434, 275);
  c.clip();
  c.globalAlpha = fade * ease(0, 0.17, t) * 0.96;
  c.drawImage(art, 0, 310, 1148, 403, -202, y, 404, 155);
  c.restore();
  glow(0, -5, 207, 19, sky, fade * rise);
  glow(0, y + 99, 42, 70, sky, fade * rise);
  for (const x of [-167, -84, 84, 167]) star(x, y + 52, 19, fade * rise * (0.5 + 0.4 * cos(t * 12 + x)));
  for (const x of [-146, -49, 49, 146]) {
    const outer = abs(x) > 100;
    const u = ease(0.471, 0.635, t),
      settle = ease(0.635, 0.757, t),
      a = fade * ease(0.47, 0.56, t);
    const h = 92 * u + 10 * (u - settle),
      cy = -67 - (outer ? 106 : 139) * u - 8 * (u - settle) - 2 * sin(9 * t + x);
    glow(x, -94, 50, 100, sky, flash);
    glow(x, -108, 27, 78, white, flash * 0.9);
    if (a > 0) shield(x, cy, 74 * u + 8 * (u - settle), h, a, 0.3 + exp(-(((t - 0.64) / 0.085) ** 2)));
    star(x, -114, 46, flash);
  }
  for (let i = 0; i < 112; i++) {
    const p = (t * 0.97 + rand(i)) % 1,
      x = (rand(i + 140) - 0.5) * 394;
    spark(
      x + sin(i + p * 6) * 8,
      -p * (85 + rand(i + 340) * 176),
      0.55 + rand(i + 50) * 1.35,
      i % 3 ? sky : white,
      sin(p * PI) * ease(0, 0.22, t) * (1 - ease(1.14, 1.5, t)),
    );
  }
}
function burst(t) {
  const r = 1 - (1 - Math.min(1, t / 0.76)) ** 3;
  glow(0, -8, 219, 41, blue, 1 - t);
  glow(0, -9, 210, 16, white, exp(-t * 7));
  for (const s of [-1, 1]) star(198 * r * s, -8, 47 * (1 - r) + 25, 1 - t);
  for (let i = 0; i < 114; i++) {
    const p = ease(0, 0.58 + 0.44 * rand(i), t),
      x = (rand(i + 80) - 0.5) * 451;
    spark(
      x * (0.28 + 0.72 * p),
      -6 - (36 + rand(i + 40) * 94) * 4 * p * (1 - p),
      0.8 + 1.8 * rand(i + 180),
      i % 2 ? white : sky,
      1 - p,
    );
  }
}
// The stance is behind the hero, the shared ward sits over the feet.
function ward(t, front) {
  const beat = sin(t * tau),
    a = 0.79 + 0.1 * beat;
  if (!front) {
    glow(0, -1, 82, 26, blue, 0.96);
    glow(0, -2, 74, 17, sky, a);
    for (let i = 0; i < 42; i++) {
      const angle = (i * tau) / 42 + t * tau,
        x = 61 * cos(angle),
        y = 15 * sin(angle) - 4;
      glow(x, y, 13, 4, sky, 0.38 + 0.25 * sin(3 * angle - t * tau));
      const p = (2 * t + rand(i)) % 1;
      glow(x + 4 * sin(p * 6 + i), y - 24 * p, 6 * (1 - p) + 1, 17, blue, 0.85 * sin(PI * p));
      glow(x, y - 17 * p, 3, 11, white, 0.5 * sin(PI * p));
    }
    // Offset the rear shield so the shoulder and status icons leave the gem visible.
    shield(-30, -78 + beat * 2, 46, 59, a, 0.64);
    for (const s of [-1, 1]) shield(56 * s, -27 + 2 * beat, 37, 56, a + 0.1, 0.68);
  } else shield(0, -8 + beat * 2, 45, 56, a, 0.58);
  for (let i = 0; i < (front ? 18 : 60); i++) {
    const p = (t + rand(i)) % 1,
      x = (front ? 52 : 66) * cos(i * 2.4);
    spark(
      x + 7 * sin(p * 6 + i),
      10 - (front ? 49 : 87) * p,
      0.66 + rand(i + 80) * 1.24,
      i % 3 ? sky : white,
      sin(PI * p) * 0.94,
    );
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
  art = await loadImage(__dirname + '/garrick/iron.png');
  bake('fortress', 54, 448, 326, 284, (i) => main((i + 0.5) * 0.028));
  bake('shock', 36, 480, 202, 145, (i) => burst((i + 0.5) * 0.028));
  bake('bastion', 40, 168, 146, 118, (i) => ward(i / 40, false));
  bake('guardians', 40, 160, 132, 108, (i) => ward(i / 40, true));
})();
