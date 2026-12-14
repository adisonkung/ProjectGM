// Run with @napi-rs/canvas 1.2.1 from the repo root, then npm run sprites:optimize.
const { createCanvas } = require('@napi-rs/canvas'),
  fs = require('node:fs');
const { PI, cos, sin } = Math;
for (const [name, color, light] of [
  ['dragon-pearl', '#f43b09', '#ffcd47'],
  ['eternal-aegis', '#327aff', '#79faff'],
  ['moon-chalice', '#cd083d', '#ff7790'],
]) {
  const sheet = createCanvas(4800, 200),
    c = sheet.getContext('2d');
  function glow(x, y, r, h, alpha, col) {
    c.save();
    c.translate(x, y);
    c.scale(r, h);
    const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, col);
    g.addColorStop(1, col + '00');
    c.globalAlpha = alpha;
    c.fillStyle = g;
    c.fillRect(-1, -1, 2, 2);
    c.restore();
  }
  for (let i = 0; i < 24; i++) {
    c.save();
    c.translate(i * 200 + 100, 100);
    c.beginPath();
    c.rect(-100, -100, 200, 200);
    c.clip();
    c.globalCompositeOperation = 'lighter';
    const p = (i + 0.5) / 24,
      a = sin(PI * p),
      u = Math.max(0, (i - 5) / 19);
    if (name === 'dragon-pearl') {
      for (let k = 12; k >= 0; k--) {
        const f = (i - k * 0.27) / 5;
        if (f < 0 || f > 1) continue;
        glow((1 - f) * 60, 119 * f - 91, 24 - k, 25 - k, 0.78, color);
        glow((1 - f) * 60, 119 * f - 91, 12 - k * 0.8, 13 - k * 0.8, 0.95, light);
      }
      if (i >= 5) {
        glow(0, 28, 99, 51, (1 - u) ** 2, color);
        glow(0, 28, 88, 19, (1 - u) ** 3, light);
        for (let j = 0; j < 32; j++) {
          const v = j * 2.4,
            x = sin(v) * 82 * (1 - (1 - u) ** 3),
            y = 28 + cos(v) * u * 30 - (18 + (j % 7) * 9) * sin(PI * u);
          glow(x, y, 10 - 7 * u, 18 - 15 * u, 1 - u, color);
          glow(x, y, 4, 6, 1 - u, light);
        }
      }
    } else if (name === 'eternal-aegis') {
      const r = 57 + 18 * Math.min(1, p * 4);
      glow(0, 0, 93, 93, 0.48 * a, color);
      for (let k = 0; k < 6; k++) {
        const b = (k * PI) / 3 - PI / 2;
        c.beginPath();
        c.moveTo(0, 0);
        c.lineTo(r * cos(b), r * sin(b));
        c.lineTo(r * cos(b + PI / 3), r * sin(b + PI / 3));
        c.closePath();
        c.fillStyle = color;
        c.globalAlpha = a * (0.15 + 0.12 * cos(b + 6 * p));
        c.fill();
        c.strokeStyle = light;
        c.globalAlpha = a * 0.66;
        c.lineWidth = 1.4;
        c.stroke();
        glow(r * cos(b), r * sin(b), 17, 17, a, light);
      }
      glow(0, 65 - 130 * p, 77, 10, a, light);
    } else {
      for (let j = 0; j < 6; j++)
        for (let k = 0; k < 15; k++) {
          const f = p - k * 0.012,
            b = (j * PI) / 3 + f * 4,
            r = 79 * (1 - f);
          if (f < 0) continue;
          const x = r * cos(b),
            y = r * sin(b) * 0.65 + 36 * (1 - f);
          glow(x, y, 13 - k * 0.5, 14 - k * 0.6, a * 0.46, color);
          glow(x, y, 4, 4, a * (1 - k / 15), light);
        }
      glow(0, 0, 65, 43, p * a, color);
      glow(0, 0, 46, 4, p * a, light);
    }
    c.restore();
  }
  fs.writeFileSync('public/sprites/fx-relic-' + name + '.png', sheet.toBuffer('image/png'));
}
