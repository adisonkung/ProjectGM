// Bake with Node + @napi-rs/canvas, then run npm run sprites:optimize.
// Original drawings. Timing references: patch-gg/pixelfx (meteor, lightning strike,
// claw swipe, heal and time stop). No runtime simulation or external assets.
const { createCanvas, Path2D } = require('@napi-rs/canvas');
const { writeFileSync } = require('node:fs');
const { sin, cos, PI } = Math;
const TAU = PI * 2,
  size = 200,
  frames = 24;
const frame = createCanvas(size, size),
  c = frame.getContext('2d');
const white = '#fffee7',
  gold = '#ffba37',
  ice = '#b8ffff';
const clamp = (x) => Math.max(0, Math.min(x, 1));
const phase = (t, a, b) => clamp((t - a) / (b - a));
const out = (t) => 1 - (1 - clamp(t)) ** 3;
const pulse = (t) => sin(PI * clamp(t));
const noise = (n) => {
  const v = sin(47.72 * n + 17.34) * 43758.54;
  return v - Math.floor(v);
};

// Author around the unit centre, with transparent space for overshoot and glow.
function place(x, y, angle, sx, sy, opacity, draw) {
  if (opacity <= 0 || !sx || !sy) return;
  c.save();
  c.translate(x, y);
  c.rotate(angle);
  c.scale(sx, sy);
  c.globalAlpha *= clamp(opacity);
  draw();
  c.restore();
}
function ramp(top, bottom, ...colors) {
  const g = c.createLinearGradient(0, top, 0, bottom);
  colors.forEach((color, i) => g.addColorStop(i / (colors.length - 1), color));
  return g;
}
function shape(path, fill, edge, width = 1.6) {
  const d = typeof path === 'string' ? new Path2D(path) : path;
  if (edge) {
    c.strokeStyle = edge;
    c.lineWidth = width;
    c.lineJoin = 'round';
    c.stroke(d);
  }
  if (fill) {
    c.fillStyle = fill;
    c.fill(d);
  }
}
function glow(x, y, w, h, col, alpha) {
  place(x, y, 0, w, h, alpha, () => {
    const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, col);
    g.addColorStop(0.45, col + '80');
    g.addColorStop(1, col + '00');
    c.fillStyle = g;
    c.fillRect(-1, -1, 2, 2);
  });
}
function flash(x, y, w, h, tint, a = 1, angle = 0) {
  place(x, y, angle, w, h, a, () => {
    glow(0, 0, 1.15, 1.15, tint, 0.75);
    shape('M0 -1 Q.07 -.09 1 0 Q.07 .09 0 1 Q-.07 .09 -1 0 Q-.07 -.09 0 -1', white);
  });
}
// Paired, tapered arcs with a bright leading edge. Change the aspect for floor wakes.
function sweep(x, y, w, h, angle, arc, weight, col, alpha) {
  place(x, y, 0, w, h, alpha, () => {
    for (let pass = 0; pass < 2; pass++) {
      const path = new Path2D();
      for (let j = 0; j <= 36; j++) {
        const f = j / 36,
          b = angle - arc * f,
          r = 1 - weight * sin(f * PI) ** 0.7 * (pass ? 0.28 : 1);
        if (!j) path.moveTo(cos(b), sin(b));
        else path.lineTo(r * cos(b), r * sin(b));
      }
      path.arc(0, 0, 1, angle - arc, angle);
      path.closePath();
      shape(path, pass ? white : col);
    }
  });
}
function wake(y, w, h, t, col, a) {
  for (const i of [0, 1]) sweep(0, y, w, h, PI * i + t, 2.95, 0.22, col, a);
}
function flecks(t, count, tint, spread, lift = 0) {
  for (let j = 0; j < count; j++) {
    const u = phase(t, noise(j) * 0.16, 0.64 + noise(j + 19) * 0.36),
      a = pulse(u) ** 0.65;
    const b = j * 2.4 + 0.26 * u,
      r = spread * (0.42 + noise(j + 11) * 0.58) * (0.28 + 0.72 * out(u));
    const x = r * cos(b),
      y = 0.83 * r * sin(b) - lift * u;
    if (j % 3 === 0) flash(x, y, 5, 9, tint, a, b * 0.15);
    else place(x, y, b + u * 3, 1, 1, a, () => shape('M-4 0 L0 -2 L5 0 L0 2 Z', white, tint, 2));
  }
}
function facet(x, y, w, h, b, colors, a = 1) {
  place(x, y, b, w, h, a, () => {
    shape('M0 -1 L.95 0 L0 1 L-.95 0 Z', colors[0]);
    shape('M0 -.9 L.8 0 L0 .75 L-.72 0 Z', colors[1]);
    shape('M0 -.9 L0 .54 L-.72 0 Z', colors[2]);
    shape('M0 -.9 L.8 0 L0 -.18 Z', white);
  });
}
function pearl(t) {
  const drop = phase(t, 0, 0.17),
    u = phase(t, 0.16, 1);
  const x = 48 * (1 - drop ** 1.45),
    y = -64 + 90 * drop ** 1.45;
  place(x, y, 0.46, 0.48 + 0.52 * drop, 0.46 + 0.54 * drop, 1 - phase(t, 0.17, 0.27), () => {
    for (let i = 0; i < 4; i++) {
      const k = (i % 2 ? 1 : -1) * (8 + i);
      shape(
        `M-14 0 Q${k - 14} -28 ${k} -63 Q${k + 1} -31 14 0 Q1 23 -14 0`,
        ramp(-63, 9, '#ee221900', '#fb3519', '#ffbe19'),
      );
    }
    glow(0, 0, 25, 26, gold, 1);
    glow(0, 0, 15, 17, white, 1);
    flash(0, -3, 15, 22, white);
  });
  if (!u) return;
  const spread = out(u * 2);
  glow(0, 27, 94, 44, '#ff3512', 1 - u);
  wake(28, 90 * spread, 22 * spread, -2 * u, '#ff8113', 1 - u);
  for (let j = 0; j < 18; j++) {
    const v = phase(u, 0, 0.55 + 0.45 * noise(j)),
      radius = (36 + 38 * noise(j + 11)) * out(v);
    const a = 1 - v,
      b = j * 2.4,
      sz = (0.6 + noise(j + 7)) * (0.5 + a) * 0.74;
    const px = cos(b) * radius,
      py = 27 + sin(b) * radius * 0.24 - (36 + 58 * noise(j)) * 4 * v * (1 - v);
    place(px, py, cos(b) * 0.45, sz, sz, a ** 0.45, () => {
      glow(0, 0, 22, 27, '#ff4d00', 0.85);
      shape(
        'M-8 3 Q-11 -4 -3 -24 Q-4 -12 4 -10 L7 -15 Q17 7 1 10 Q-7 9 -8 3',
        ramp(-21, 10, '#c51c1a', '#ff5000', '#ffdb29'),
        '#db360c',
      );
      shape('M-4 0 L0 -9 Q10 4 0 8 Q-5 6 -4 0', white);
    });
  }
  flash(0, 24, 86, 44, gold, 1 - u * 3);
  flecks(u, 16, '#ff6313', 81, 16);
}
function strike(t) {
  // A brief eye opens above the target, then two discharges share the contact point.
  const u = phase(t, 0.08, 1),
    eye = 1 - phase(t, 0.18, 0.54);
  place(0, -66, 0, eye, eye, eye, () => {
    glow(0, 0, 50, 24, '#1962ff', 1);
    shape('M-38 0 Q0 -32 38 0 Q0 26 -38 0', '#10115d', gold, 4);
    facet(0, 0, 10, 14, 0, ['#2c4dff', '#51d7ff', ice]);
    flash(-2, 0, 9, 16, ice);
  });
  for (const [j, delay] of [0.054, 0.247].entries()) {
    const v = phase(t, delay, delay + 0.32),
      a = 1 - v * v;
    if (!v || !a) continue;
    place(0, 0, 0, j ? -0.72 : 1, 1, a, () => {
      const path = 'M7 -66 L-22 -19 L-6 -22 L-21 1 L-9 -2 L0 30 L-1 -10 L-8 -7 L13 -33 L-6 -30 Z';
      glow(0, -16, 29, 63, '#3143ff', 0.9);
      for (const [color, w] of [
        ['#3622b7', 10],
        ['#1f84ff', 6],
        [ice, 2],
      ])
        shape(path, white, color, w * (1 - v));
      shape(
        'M-14 -22 L-41 -15 L-36 -9 L-57 5 L-30 -7 L-34 -14 L-9 -18 M-4 -1 L24 -12 L19 0 L42 12 L14 2 L17 -6 Z',
        ice,
        '#326bfc',
        2,
      );
    });
  }
  if (!u) return;
  glow(0, 25, 76, 36, '#2361fc', 1 - u);
  wake(26, 78 * out(u * 1.6), 18 * out(u * 1.6), u * 3, '#53eaff', 1 - u);
  flash(0, 24, 58, 26, '#18dfff', 1 - u * 1.5);
  flecks(u, 17, '#417eff', 69);
}
function fang(t) {
  glow(0, 0, 65, 60, '#4521ad', pulse(t) * 0.75);
  for (let j = -1; j <= 1; j++) {
    const u = phase(t, 0.045 * (1 + j), 0.86 + 0.07 * (1 + j));
    if (!u || u >= 1) continue;
    const extent = out(u * 2.2),
      tail = phase(u, 0.34, 1) ** 1.5;
    place(14 * j, 2 * j, 0.57, 1, 1, 1 - u ** 3, () => {
      const x = (f) => 18 - 34 * sin(PI * f),
        y = (f) => 132 * f - 66;
      for (let i = 0; i < 3; i++) {
        const d = new Path2D();
        for (let m = 0; m <= 48; m++) {
          const k = m / 48,
            f = tail + (extent - tail) * k;
          const width = [15, 10, 4][i] * sin(k * PI) ** 0.7;
          if (!m) d.moveTo(x(f), y(f));
          else d.lineTo(x(f) + width, y(f));
        }
        for (let m = 48; m >= 0; m--) {
          const f = tail + ((extent - tail) * m) / 48;
          d.lineTo(x(f), y(f));
        }
        shape(d, ['#4f117b', '#d451ff', '#fff1fc'][i]);
      }
      flash(x(extent), y(extent), 12, 21, '#e051ff', 1 - u * 1.7, -0.54);
    });
  }
  flecks(t, 13, '#be30ff', 73);
}
function thorn(t) {
  const u = out(t * 3),
    a = 1 - phase(t, 0.32, 0.87);
  glow(0, 0, 70, 64, '#88083b', a * 0.75);
  for (let j = 0; j < 5; j++) {
    const b = (TAU * j) / 5 - 0.9 * u - 0.35 * t;
    place(0, 0, b, u, u, a, () => {
      shape(
        'M-12 -12 Q-39 -46 -3 -76 Q-17 -57 -14 -50 L-2 -62 L-12 -41 Q-2 -31 9 -22 Z',
        ramp(-76, -15, '#ffca85', '#da0847', '#5e0338'),
        '#6e0630',
        3,
      );
      shape('M-21 -33 Q-25 -56 -3 -76 Q-34 -52 -21 -33', '#ffdb8a');
    });
  }
  // An unfurling rose, with a smaller staggered whorl inside the outer petals.
  for (let j = 0; j < 10; j++) {
    const k = j < 5 ? 1 : 0.61,
      f = phase(t, j < 5 ? 0.02 : 0.13, 1),
      b = j * 2.513 + out(f * 2) + (j < 5 ? 0 : 0.6);
    // Release the petals in sequence to reveal the target on the follow-through.
    const drift = out(phase(t, 0.25 + 0.18 * noise(j), 1));
    const s = k * out(f * 3.5) * (0.89 - 0.58 * drift);
    const r = drift * (42 + 22 * noise(j + 4));
    place(sin(b) * r, -cos(b) * r, b + drift * 1.7, s, s, a * 0.87, () => {
      shape(
        'M0 0 C-25 -9 -46 -41 -16 -41 Q5 -53 24 -34 Q38 -12 0 0',
        ramp(-44, 0, '#ff5470', '#cc0534', '#54012e'),
        '#640327',
        3,
      );
      shape('M-30 -31 Q-23 -49 5 -44 Q-14 -42 -30 -31', '#ffc48a');
    });
  }
  flash(0, 0, 20, 26, '#ff7114', pulse(phase(t, 0, 0.47)), 0.4);
  flecks(t, 12, '#f81443', 76, 6);
}
function aegis(t) {
  const u = out(t * 3.8),
    a = 1 - phase(t, 0.48, 1);
  const path = 'M0 -67 Q19 -46 57 -47 C54 8 46 34 0 65 C-46 34 -54 8 -57 -47 Q-19 -46 0 -67 Z';
  place(0, 0, 0, u, u, a, () => {
    glow(0, 0, 90, 88, '#005dfd', 0.64);
    shape(path, ramp(-60, 64, '#5deaff80', '#217bfa28', '#2369f098'), '#233ca9', 11);
    shape(path, null, '#48ddff', 7);
    shape(path, null, white, 3.5);
    for (const sign of [-1, 1]) {
      place(0, 0, 0, sign, 1, 1, () => {
        shape('M5 54 Q41 23 48 -35 L27 -18 L41 -21 Q33 23 5 54', ramp(-34, 54, white, '#2aa6fe', '#97ffff'));
        shape(
          'M39 -20 L80 -42 L69 -21 L52 -16 L69 -16 L53 -4 L34 0 Z',
          ramp(-36, 0, white, '#58f5ff', '#4378de'),
          '#2952ab',
          2,
        );
      });
    }
    facet(0, 0, 12, 26, 0, ['#ff9b13', gold, white]);
    flash(0, 0, 41, 34, ice, 1 - phase(t, 0.2, 0.62)); // Travel up the rim as the shield locks in.
    const glint = phase(t, 0.14, 0.72);
    flash(57 * sin(glint * PI * 0.5), 57 - 104 * glint, 12, 20, ice, pulse(glint));
  });
  flecks(t, 12, '#357aff', 76, 12);
}
function heart(t) {
  const a = 1 - phase(t, 0.5, 1),
    u = out(t * 2.3);
  glow(0, 43, 83, 27, '#089778', a);
  wake(40, 76 * u, 21 * u, t * 2, '#56f697', a);
  for (const j of [4, 5, 3, 0, 2, 1]) {
    const b = (j * TAU) / 6 + t * 1.8,
      s = out((t - noise(j) * 0.1) * 3.8) * (0.84 + 0.15 * sin(b));
    const x = 60 * cos(b),
      y = 40 - 54 * u + 23 * sin(b) - t * t * 17;
    glow(x, y, 20, 42, '#09f5c7', a * 0.62);
    facet(x, y, 14 * s, 31 * s, -0.32 * cos(b), ['#015544', '#07b483', '#8bffc0'], a * (0.84 + 0.16 * sin(b)));
    flash(x - 2, y - 12, 6, 10, '#f8ed61', s * a);
  }
  flecks(t, 17, '#00c586', 75, 13);
}
function lotus(t) {
  const a = 1 - phase(t, 0.55, 1),
    u = out(t * 2.8);
  glow(0, 35, 92, 47, '#fa5185', a * 0.74);
  wake(40, u * 83, u * 18, t * 2, '#00e0b5', a);
  for (let j = 0; j < 2; j++) {
    for (const n of [0, -1, 1, -2, 2]) {
      const f = phase(t, 0.03 * (Math.abs(n) + j * 2), 1),
        k = out(f * 3.4) * (j ? 0.69 : 1);
      const angle = n * (0.66 + j * 0.13) * out(f * 2.6) + 0.03 * sin(n + t * TAU);
      place(0, 38 - 12 * t, angle, k, k, a * (j ? 0.94 : 0.77), () => {
        shape(
          'M0 0 C-24 -15 -18 -39 0 -68 C18 -39 24 -15 0 0',
          ramp(-67, 0, '#fff7be', '#ff9ac4', '#fb3667', '#ffc755'),
          '#ac1554',
          2,
        );
        shape('M0 -68 Q-19 -34 -5 -17 Q-12 -41 0 -68', white);
      });
    }
  }
  flash(0, 31, 40, 26, gold, a);
  for (let j = 0; j < 13; j++) {
    const f = phase(t, noise(j) * 0.24, 1),
      x = (noise(j + 7) - 0.5) * 135 + 8 * sin(f * 5 + j);
    flash(x, 27 - 106 * f, 5, 9, j % 2 ? gold : '#ff4087', pulse(f));
  }
}
function bell(t) {
  const a = 1 - phase(t, 0.38, 0.88),
    u = out(t * 3.8);
  // Sound travels down in two waves. Each rim thins as the next arrives.
  for (const delay of [0.02, 0.25]) {
    const f = phase(t, delay, 1),
      r = 82 * out(f * 1.4);
    wake(-34 + 86 * out(f), r, r * 0.26, -2 * f, gold, pulse(f) ** 0.6);
    glow(0, -34 + 86 * out(f), r, 17, '#ffb51c', pulse(f) * 0.58);
  }
  place(0, -27 - 14 * u, sin(t * 14) * 0.4 * a, u, u, a, () => {
    glow(0, 0, 62, 55, '#ffa514', 0.84);
    for (const sign of [-1, 1]) {
      place(0, 0, 0, sign, 1, 1, () => {
        shape(
          'M9 7 Q49 -5 60 -28 Q66 -16 49 -3 L58 -5 Q48 10 32 9 L41 13 Q30 20 15 15 Z',
          ramp(-23, 14, white, '#fff7b5', '#f3a633'),
          '#b76013',
          2,
        );
      });
    }
    facet(0, -26, 6, 10, 0, ['#9c440a', gold, white]);
    shape(
      'M-28 19 Q-18 11 -18 -3 C-18 -31 18 -31 18 -3 Q18 11 28 19 Q0 28 -28 19',
      ramp(-20, 20, '#fff5ab', '#ffc737', '#eb730c', '#ffec70'),
      '#9a4519',
      3,
    );
    shape('M-23 18 Q0 12 23 18 Q0 25 -23 18', '#a0431a', white, 2);
    facet(0, 21, 6, 8, 0, ['#c07419', gold, white]);
    flash(-11, -8, 9, 15, white);
  });
  flecks(t, 17, gold, 76, 6);
}
function lantern(t) {
  const u = out(t * 3),
    a = 1 - phase(t, 0.5, 1);
  glow(0, -16, 57, 77, '#08b9ff', a * 0.6);
  for (let j = 0; j < 7; j++) {
    const f = phase(t, noise(j) * 0.22, 1),
      b = (j * TAU) / 7 + f * 3.6;
    const x = 64 * cos(b),
      y = 50 - f * 113 + sin(b) * 14,
      scale = pulse(f) ** 0.7;
    place(x, y, -0.9 * sin(b), scale, scale, scale, () => {
      glow(0, 2, 19, 23, '#00edff', 0.94);
      shape(
        'M0 -26 Q-1 -13 7 -6 C20 12 -14 19 -9 -1 L-7 -8 L-4 -5 Z',
        ramp(-26, 11, '#2130fe00', '#0ca8fd', ice),
        '#2463cd',
        1,
      );
      flash(0, 2, 7, 12, ice);
    });
  }
  place(0, 11 - 51 * u, 0, u, u, a, () => {
    shape('M-19 -18 L18 -18 L14 13 L0 21 L-14 13 Z', ramp(-18, 16, '#2041ce', '#16deff', '#0081e8'), '#14259d', 4);
    shape(
      'M-26 -16 Q-5 -18 0 -33 Q7 -18 26 -16 L18 -12 L0 -16 L-19 -12 Z M-19 13 L0 17 L19 13 L0 25 Z',
      ramp(-29, 22, white, gold, '#ffec93'),
      '#86532e',
    );
    facet(0, 28, 4, 8, 0, ['#3083ff', '#42edff', white]);
    flash(0, 0, 16, 23, ice);
  });
  flecks(t, 11, '#28baff', 67, 14);
}
function hourglass(t) {
  const a = 1 - phase(t, 0.54, 1),
    u = out(t * 3.3),
    turn = -3.3 * out(t * 1.14);
  glow(0, -5, 81, 79, '#8a16ec', a * 0.76);
  for (const sign of [-1, 1]) {
    const b = turn + (sign > 0 ? PI : 0);
    sweep(0, 0, 75 * u, 75 * u, b + 2.6, 2.6, 0.14, '#d776ff', a);
    place(74 * u * cos(b), 74 * u * sin(b), b, u, u, a, () => shape('M-9 4 L0 -13 L8 4 L0 0 Z', gold, white));
  }
  for (let j = 0; j < 12; j++) {
    const b = (TAU * j) / 12;
    facet(cos(b) * 57 * u, sin(b) * 57 * u, 2.6, j % 3 ? 4 : 8, b - PI / 2, ['#7427b2', gold, white], a);
  }
  place(0, 0, 0.38 * (1 - u), u, u, a, () => {
    const sand = phase(t, 0.08, 0.63);
    for (const sign of [-1, 1]) {
      place(0, 0, 0, 1, sign, 1, () => {
        shape('M-25 38 Q-24 16 0 0 Q24 16 25 38 Z', ramp(0, 38, '#ff89e4a0', '#4d1888bd'), '#eb9fff', 3);
        place(0, 36, 0, 1, sign < 0 ? sand : 1 - sand, 1, () => {
          shape('M-20 0 Q-14 -6 0 -19 Q13 -7 20 0 Z', ramp(-19, 0, white, gold));
        });
        shape('M-32 35 Q0 42 32 35 L27 45 L-27 45 Z', ramp(35, 45, white, gold), '#873978', 2);
      });
    }
    for (let j = 0; j < 9; j++) {
      const y = 26 - ((t * 2.3 + j / 9) % 1) * 52;
      facet(sin(j * 8) * y * 0.14, y, 2, 3, 0, [gold, white, white]);
    }
    flash(0, 0, 18, 12, '#ea6afa', pulse(sand));
  });
  flecks(t, 14, '#e75afa', 78);
}
function star(t) {
  const power = out(phase(t, 0.18, 0.52)),
    a = 1 - phase(t, 0.36, 0.83);
  glow(0, -8, 78, 78, '#3531f1', a * 0.7);
  for (let j = 0; j < 8; j++) {
    const b = (j * PI) / 4 + (1 - power) * 0.64,
      r = 75 * (1 - out(t * 4)) + 54 * power;
    const u = phase(t, 0.18, 1),
      rad = r * (j % 2 ? 0.83 : 1) + 19 * u;
    facet(cos(b) * rad, sin(b) * rad, 7, 12, b - PI / 2 + u * 2, ['#1b15ad', '#0a93ff', ice], 1 - u * u);
  }
  place(0, 0, (1 - power) * 0.64, 1, 1, a, () => {
    const k = out(t * 4) * (0.36 + 0.59 * power) * (1 - 0.85 * phase(t, 0.35, 0.81));
    for (let j = 0; j < 8; j++) {
      const r = (j % 2 ? 0.58 : 1) * k;
      place(0, 0, (j * PI) / 4, r, r, 1, () => {
        shape('M0 -82 L16 -8 L0 0 L-16 -8 Z', ramp(-82, 0, '#c3feff', '#1167ff', '#241291'), '#4631cf', 3);
        shape('M0 -82 L0 0 L-11 -10 Z', ramp(-58, -8, white, '#46eaff'));
      });
    }
    glow(0, 0, 41, 41, '#2beaff', 0.85);
    flash(0, 0, 32, 32, ice, k);
  });
  flecks(t, 21, '#637bff', 83);
}
function chalice(t) {
  const a = 1 - phase(t, 0.53, 1),
    u = out(t * 3);
  const base = 31 - 31 * u;
  glow(0, base, 70, 72, '#a1074b', 0.63 * a);
  for (let j = 0; j < 7; j++) {
    const f = phase(t, 0.02 * j, 0.61 + 0.04 * j),
      b = j * 2.4 + f * 2.2;
    const x = 65 * cos(b) * (1 - f ** 2),
      y = 36 * sin(b) * (1 - f) + 26 - 40 * f;
    place(x, y, PI * 0.7 + b, 1, 1, pulse(f) ** 0.6, () => {
      glow(0, 0, 18, 24, '#e30047', 0.74);
      shape('M0 -19 C23 21 -23 21 0 -19', ramp(-17, 8, '#8e0139', '#ff2854'), '#8b133e', 2);
      flash(-2, 0, 4, 6, '#ff92c6');
    });
  }
  place(0, base, 0, u, u, a, () => {
    shape(
      'M-29 -20 Q-27 8 -5 11 L-3 31 L-19 38 L19 38 L3 31 L5 11 Q27 8 29 -20 Z',
      ramp(-20, 38, '#ff3c53', '#8d033f', '#ffbd54', '#841534'),
      gold,
      3,
    );
    shape('M-29 -20 Q0 -31 29 -20 Q0 -8 -29 -20', '#a30034', '#ffcf72', 3);
    shape('M-19 -45 A22 22 0 0 0 19 -45 A20 20 0 1 1 -19 -45', '#ffbf64', white, 2);
    flash(0, -13, 20, 23, '#ff235d', pulse(phase(t, 0.19, 0.89)));
    facet(0, 6, 6, 9, 0, ['#ffb641', '#ee0948', '#ff88a1']);
  });
  flecks(t, 13, '#ff1263', 69, 16);
}
const effects = {
  'dragon-pearl': pearl,
  'thunder-eye': strike,
  'night-fang': fang,
  'crimson-thorn': thorn,
  'eternal-aegis': aegis,
  'jade-heart': heart,
  'jade-lotus': lotus,
  'dawn-bell': bell,
  'soul-lantern': lantern,
  'fate-hourglass': hourglass,
  'star-core': star,
  'moon-chalice': chalice,
};
for (const [name, draw] of Object.entries(effects)) {
  const sheet = createCanvas(size * frames, size),
    strip = sheet.getContext('2d');
  for (let i = 0; i < frames; i++) {
    const t = (i + 0.5) / frames;
    c.clearRect(0, 0, size, size);
    place(size / 2, size / 2, 0, 1, 1, 1, () => draw(t));
    strip.globalAlpha = 1 - phase(t, 0.8, 1);
    strip.drawImage(frame, i * size, 0);
  }
  writeFileSync('public/sprites/fx-relic-' + name + '.png', sheet.toBuffer('image/png'));
}
