// Run with @napi-rs/canvas 1.2.1 from the repo root, then npm run sprites:optimize.
const { createCanvas } = require('@napi-rs/canvas'),
  fs = require('node:fs');
const { PI, cos, sin } = Math;
for (const [name, color, light] of [
  ['thunder-eye', '#2563ff', '#bdfcff'],
  ['night-fang', '#8934f2', '#f5c7ff'],
  ['jade-heart', '#04b48d', '#baff95'],
  ['crimson-thorn', '#ef073f', '#ffad91'],
  ['jade-lotus', '#ff538f', '#fffca8'],
  ['dawn-bell', '#ef9912', '#fff7bf'],
  ['soul-lantern', '#078cfc', '#7affff'],
  ['fate-hourglass', '#992eff', '#ffdc87'],
  ['star-core', '#5743ff', '#70ffff'],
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
    function trace(points, width, fade = 1) {
      c.save();
      c.lineCap = 'round';
      c.lineJoin = 'round';
      c.beginPath();
      for (const [x, y] of points) c.lineTo(x, y);
      for (const [size, col, opacity] of [
        [4, color, 0.14],
        [2, color, 0.44],
        [1, light, 0.96],
      ]) {
        c.strokeStyle = col;
        c.lineWidth = size * width;
        c.globalAlpha = fade * opacity;
        c.stroke();
      }
      c.restore();
    }
    const path = (f, n = 48) => Array.from({ length: n + 1 }, (_, j) => f(j / n));
    const ring = (x, y, r, h, fade) =>
      trace(
        path((t) => [x + r * cos(t * 2 * PI), y + h * sin(t * 2 * PI)]),
        1.6,
        fade,
      );
    const burst = 1 - (1 - p) ** 3;
    if (name === 'thunder-eye') {
      const bolt = [
        [24, -94],
        [9, -68],
        [18, -55],
        [-12, -29],
        [7, -32],
        [-8, 2],
        [2, 0],
        [0, 38],
      ];
      trace(bolt.slice(0, Math.min(8, i * 2 + 2)), 3, Math.min(1, (1 - p) ** 3 * 2.5));
      trace(
        [
          [9, -68],
          [-20, -54],
          [-23, -40],
          [-47, -23],
        ],
        1.3,
        a * (1 - p),
      );
      if (i >= 3) {
        ring(0, 38, 80 * burst, 22 * burst, a);
        glow(0, 34, 88, 26, (1 - p) ** 2, light);
        glow(0, 9, 42, 74, a, color);
      }
    } else if (name === 'night-fang') {
      for (let j = -1; j <= 1; j++) {
        const k = p * 1.6 - Math.abs(j) * 0.14;
        if (k < 0) continue;
        trace(
          path((t) => {
            const f = Math.min(1, Math.max(0, k - t * 0.6));
            return [62 - 110 * f + j * 12 - 24 * sin(f * PI), -70 + 135 * f + j * 5];
          }),
          3,
          a,
        );
      }
      glow(0, 0, 69, 66, a * 0.48, color);
    } else if (name === 'jade-heart') {
      ring(0, 49, 77, 20, a);
      for (let j = 0; j < 6; j++) {
        const b = (j * PI) / 3 + p * 0.75,
          x = 64 * cos(b),
          y = 33 + 20 * sin(b) - 54 * burst,
          r = 9 * a;
        trace(
          [
            [x, y - 33 * a],
            [x + r, y],
            [x, y + 19 * a],
            [x - r, y],
            [x, y - 33 * a],
          ],
          1.8,
          a,
        );
        glow(x, y, 18, 48, a * 0.85, color);
      }
    } else if (name === 'crimson-thorn' || name === 'jade-lotus') {
      const rose = name === 'crimson-thorn';
      for (let j = 0; j < 8; j++) {
        const b = rose ? (j * PI) / 4 + p * 1.8 : (j - 3.5) * 0.48;
        trace(
          path((t) => {
            const r = sin(t * PI) * (rose ? 69 : 81) * burst,
              d = b + 0.38 * sin(t * PI * 2);
            return [r * sin(d), (rose ? 0 : 43) - r * cos(d)];
          }),
          1.8,
          a,
        );
      }
      if (!rose) ring(0, 43, 80 * burst, 18 * burst, a);
      glow(0, rose ? 0 : 32, 65, 54, a, color);
      glow(0, rose ? 0 : 32, 37, 15, a, light);
    } else if (name === 'dawn-bell') {
      for (let j = 0; j < 3; j++) {
        const f = p - j * 0.15;
        if (f > 0) ring(0, 46 - f * 112, 76 * sin(PI * f) ** 0.6, 19 * sin(PI * f), sin(PI * f));
      }
      glow(0, 0, 84, 90, a * 0.7, color);
      glow(0, -4, 5, 72, a, light);
    } else if (name === 'soul-lantern') {
      for (let j = 0; j < 7; j++) {
        const b = (j * 2 * PI) / 7 + p * 2.5,
          y = 75 - 140 * p + 13 * sin(3 * b);
        const x = 58 * sin(b);
        glow(x, y, 15, 29, a, color);
        glow(x, y + 4, 6, 14, a, light);
      }
      ring(0, 60 - 120 * p, 65, 15, a);
    } else if (name === 'fate-hourglass') {
      for (let j = 0; j < 2; j++) {
        const y = j ? 1 : -1;
        ring(0, y * 54, 38, 10, a);
        trace(
          [
            [-38, y * 54],
            [0, 0],
            [38, y * 54],
          ],
          1.7,
          a,
        );
        trace(
          path((t) => [71 * sin(t * PI + 4 * p) * y, 71 * cos(t * PI + 4 * p) * y]),
          1.5,
          a,
        );
      }
      glow(0, 0, 12, 64, a, light);
    } else if (name === 'star-core') {
      for (let j = 0; j < 8; j++) {
        const b = (j * PI) / 4 + 0.6 * (1 - burst),
          r = (j % 2 ? 42 : 83) * burst;
        trace(
          [
            [0, 0],
            [r * cos(b), r * sin(b)],
          ],
          2.6,
          a,
        );
        glow(r * cos(b), r * sin(b), 11, 11, a, light);
      }
      glow(0, 0, 67, 67, a, color);
      glow(0, 0, 34, 34, a, light);
    } else if (name === 'dragon-pearl') {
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
    if (!['dragon-pearl', 'moon-chalice', 'eternal-aegis'].includes(name)) {
      for (let j = 0; j < 22; j++) {
        const r = (28 + ((j * 31) % 52)) * burst,
          b = j * 2.4 + 0.4 * p;
        glow(r * cos(b), r * sin(b) - 9 * p, 2 + (j % 3), 3 + (j % 4), a * 0.78, light);
      }
    }
    c.restore();
  }
  fs.writeFileSync('public/sprites/fx-relic-' + name + '.png', sheet.toBuffer('image/png'));
}
