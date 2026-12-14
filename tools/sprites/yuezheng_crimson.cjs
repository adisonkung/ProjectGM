// Run from repo root with @napi-rs/canvas 1.2.1 available, then npm run sprites:optimize.
// Bake the approved ImageGen eight-frame blast and procedural motion into normal-alpha Pixi strips.
const { createCanvas, loadImage } = require('@napi-rs/canvas'),
  fs = require('fs');
const A = {},
  tau = 2 * Math.PI,
  { sin, cos } = Math;
let c;
const clamp = (x) => Math.max(0, Math.min(1, x)),
  S = (a, b, t) => {
    let u = clamp((t - a) / (b - a));
    return u * u * (3 - 2 * u);
  },
  gate = (t, a, b, d, e) => S(a, b, t) * (1 - S(d, e, t)),
  rnd = (i) => (((sin(i * 83.247 + 32) * 43000) % 1) + 1) % 1;
const gold = '#ffcd69',
  red = '#ff280a',
  amber = '#ff9436',
  white = '#fff6ca';
function at(x, y, r, s, h, f) {
  c.save();
  c.translate(x, y);
  c.rotate(r);
  c.scale(s, h);
  f();
  c.restore();
}
function glow(x, y, w, h, col, a) {
  if (a <= 0) return;
  at(x, y, 0, w, h, () => {
    let g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
    g.addColorStop(0, col);
    g.addColorStop(0.42, col + '68');
    g.addColorStop(1, col + '00');
    c.fillStyle = g;
    c.globalAlpha = clamp(a);
    c.fillRect(-1, -1, 2, 2);
  });
}
function dot(x, y, r, col, a) {
  if (a <= 0) return;
  c.fillStyle = col;
  c.globalAlpha = clamp(a);
  c.beginPath();
  c.arc(x, y, r, 0, tau);
  c.fill();
}
function flash(x, y, k) {
  glow(x, y, 128, 120, red, k * 0.76);
  glow(x, y, 67, 55, white, k);
  glow(x, y, 210, 5, gold, k);
  glow(x, y, 5, 87, amber, k);
}
function strip(id, t, n, x, y, w, h, a = 1, anchor = 0.5, loop = false) {
  if (t < 0 || (!loop && t >= n) || a <= 0) return;
  let img = A[id],
    sw = img.width / n;
  for (let j = 0; j < 2; j++) {
    let f = Math.floor(t) + j;
    c.globalAlpha = clamp(a * (j ? t % 1 : 1 - (t % 1)));
    if (f < n || loop) c.drawImage(img, (f % n) * sw, 0, sw, img.height, x - w / 2, y - h * anchor, w, h);
  }
}
function blast(t, x, y, w, h, a = 1) {
  if (t < 0 || t >= 1) return;
  let q = t * 7;
  for (let i = Math.floor(q); i <= Math.ceil(q); i++) {
    c.globalAlpha = a * (1 - Math.abs(q - i)) * gate(t, 0, 0.13, 0.68, 1);
    c.drawImage(
      A.blast,
      (i % 4) * 443.5 + 1,
      Math.floor(i / 4) * 443.5 + 1,
      441,
      441,
      x - w / 2,
      y - h * 0.93,
      w,
      h,
    );
  }
}
function spray(x, y, t, n, v, dir = 0) {
  if (t < 0) return;
  for (let i = 0; i < n; i++) {
    let d = t - rnd(i) * 0.145,
      l = 0.26 + rnd(i + 9) * 0.68,
      u = d / l;
    if (u < 0 || u > 1) continue;
    let vx = (rnd(i + 11) * 2 - 1 + dir) * v,
      vy = -(0.19 + rnd(i + 15) * 0.93) * v,
      px = x + vx * d,
      py = y + vy * d + 430 * d * d;
    let col = i % 3 ? amber : gold,
      a = (1 - u) ** 1.5,
      r = 0.9 + rnd(i + 8) * 2;
    if (i % 4 === 0) glow(px, py, 10, 10, col, a * 0.67);
    at(px, py, Math.atan2(vy + 860 * d, vx), 1 + 4 * a, 1, () => dot(0, 0, r, col, a));
  }
}

function draw(part, i) {
  const X = 0,
    Y = 0;
  c.globalCompositeOperation = 'lighter';
  if (part === 'focus') {
    const t = 0.4 + (i + 0.5) * 0.03,
      ch = gate(t, 0.38, 0.91, 1.39, 1.46);
    let lift = S(1.29, 1.45, t),
      cx = X + lift * 58,
      cy = Y - 206 + lift * 202;
    glow(X, Y, 205, 51, '#ff1a00', ch * 0.76);
    glow(X, Y - 96, 151, 180, '#ce0811', ch * 0.64);
    strip('charge', clamp((t - 0.4) / 1.05) * 26, 26, X, Y, 246, 325, ch * 0.9, 0.84);
    for (let i = 0; i < 135; i++) {
      let q = (rnd(i) + t * 1.22) % 1,
        b = i * 2.4 + q * 2.7 + 2 * t;
      let x = cx + (1 - q) * cos(b) * 177,
        y = cy + (1 - q) * (175 + sin(b) * 78);
      dot(x, y, 1 + 2 * rnd(i + 2), i % 4 ? amber : gold, sin(q * 3.14) * ch);
      glow(x, y, 7, 11, red, ch * 0.6 * sin(q * 3.14));
    }
    flash(cx, cy, ch * (0.85 + 0.14 * sin(t * 28)));

    return;
  }
  if (part === 'eruption' || part === 'embers') {
    const u = (i + 0.5) * 0.03,
      hit = Math.exp(-u * 14),
      f = S(0.19, 0.63, u);
    if (part === 'eruption') {
      let v = u < 0.31 ? u * 1.52 : 0.471 + (u - 0.31) * 0.54;
      blast(v, X, Y, 692, 396, 0.95);
      for (let j of [-1, 1]) {
        blast((u - 0.105) / 0.87, X + j * 235, Y, 297, 242, 0.8);
        for (let i = 0; i < 3; i++)
          blast((u - 0.32 - 0.11 * i) / 1.11, X + j * (222 - 26 * i), Y + 8, 155, 188 - i * 26, 0.42 * f);
      }
    } else {
      spray(X, Y, u, 280, 887);
      flash(X + 42, Y - 17, hit * 1.6);
      for (let j of [-1, 1]) spray(X + j * 215, Y, u - 0.17, 76, 449, j * 0.54);
    }
    return;
  }
  // Exactly two plate spacings per cycle. Both layers use the same clock.
  const phase = i / 48,
    t = phase * tau,
    power = 0.86 + 0.14 * cos(t);
  const front = part === 'armor-front';
  if (!front) {
    glow(X, Y, 365, 119, '#d30912', power * 0.9);
    for (let j = 0; j < 24; j++) {
      let b = (tau * j) / 24,
        r = 365 * (0.51 + 0.49 * rnd(j));
      for (let i = 1; i <= 45; i++) {
        let z = i / 45,
          d = b + 0.045 * sin(i * 0.66 + j),
          x = X + z * r * cos(d),
          y = Y + z * r * 0.26 * sin(d);
        dot(x, y, (1 - z) * 2 + 0.6, i % 5 ? red : amber, power * (1 - z) * 0.87);
      }
    }

    strip('back', phase * 10, 10, X, Y, 465, 706, 0.72, 0.82, true);
  } else strip('front', phase * 10, 10, X, Y, 465, 706, 0.43, 0.82, true);
  for (let j = 0; j < 12; j++) {
    let b = (j * tau) / 12 + (phase * tau) / 6 + 0.02,
      depth = sin(b);
    if ((depth > 0) !== front) continue;
    let x = X + 210 * cos(b),
      y = Y + depth * 52,
      ht = 1.22 * (83 + 18 * cos(j * Math.PI) + 7 * sin(t * 2 + (j * tau) / 2)),
      a = front ? 0.63 : 1;
    if (!a) continue;
    glow(x, y - ht * 0.45, 58, ht, '#ec1502', a * 0.64);
    at(x, y - 6, 0, 1.16 * (0.2 + 0.8 * Math.abs(depth)), ht / 100, () => {
      c.globalCompositeOperation = 'source-over';
      c.globalAlpha = a * 0.85;
      let g = c.createLinearGradient(0, -100, 0, 2);
      g.addColorStop(0, '#ff6c20');
      g.addColorStop(0.15, '#651019');
      g.addColorStop(0.6, '#270919');
      g.addColorStop(1, '#ff330000');
      c.fillStyle = g;
      c.beginPath();
      c.moveTo(0, -100);
      c.lineTo(28, -80);
      c.lineTo(25, -24);
      c.lineTo(0, 0);
      c.lineTo(-25, -24);
      c.lineTo(-28, -80);
      c.closePath();
      c.fill();
      c.globalCompositeOperation = 'lighter';
      c.strokeStyle = '#fa6723';
      c.lineWidth = 1.2;
      c.stroke();
      for (let s of [-1, 1]) {
        c.beginPath();
        c.moveTo(0, -80);
        c.lineTo(14 * s, -63);
        c.lineTo(0, -28);
        c.lineTo(s * 6, -62);
        c.fillStyle = gold;
        c.fill();
      }
      glow(0, -63, 14, 32, amber, a * 0.8);
    });
  }

  if (front) return;
  for (let i = 0; i < 215; i++) {
    let q = (rnd(i) + phase * (1 + (i % 2))) % 1;
    let b = i * 2.4 + sin(t) * 0.28,
      x = X + (222 + q * 44) * cos(b) + 13 * sin(q * 8 + i),
      y = Y + 53 * sin(b) - q * 1.17 * (167 + 154 * rnd(i + 6));
    let a = power * sin(q * Math.PI);
    glow(x, y, 8, 12, red, a * 0.83);
    dot(x, y, 0.8 + 1.65 * rnd(i + 1), i % 4 ? amber : gold, a);
  }
}
function bake(part, frames, w, h, feet, scale) {
  const strip = createCanvas(w * frames, h),
    out = strip.getContext('2d');
  const frame = createCanvas(w, h);
  c = frame.getContext('2d');
  for (let i = 0; i < frames; i++) {
    c.clearRect(0, 0, w, h);
    c.save();
    c.translate(w / 2, feet);
    c.scale(scale, scale);
    draw(part, i);
    c.restore();
    const im = c.getImageData(0, 0, w, h),
      d = im.data;
    // Convert luminous black backgrounds to straight alpha, feather frame boundaries.
    for (let y = 0; y < h; y++)
      for (let x = 0; x < w; x++) {
        const n = (y * w + x) * 4,
          a = d[n + 3],
          v = Math.max(d[n], d[n + 1], d[n + 2]);
        if (!a) continue;
        const alpha = part.startsWith('armor') ? Math.max(v, 150) : v;
        if (alpha) for (let j = 0; j < 3; j++) d[n + j] = Math.min(255, (d[n + j] * 255) / alpha);
        d[n + 3] = ((a * alpha) / 255) * S(0, 10, Math.min(x, y, w - 1 - x, h - 1 - y));
      }
    out.putImageData(im, i * w, 0);
  }
  fs.writeFileSync('public/sprites/fx-yuezheng-ult-' + part + '.png', strip.toBuffer('image/png'));
}
(async () => {
  A.blast = await loadImage(__dirname + '/yuezheng/crimson.png');
  for (const [key, file] of Object.entries({ charge: 'charge', front: 'field-front', back: 'field-back' }))
    A[key] = await loadImage('public/sprites/fx-yuezheng-ult-' + file + '.png');
  {
    let im = A.blast,
      can = createCanvas(im.width, im.height),
      ctx = can.getContext('2d');
    ctx.drawImage(im, 0, 0);
    let z = ctx.getImageData(0, 0, im.width, im.height),
      d = z.data;
    for (let y = 0; y < im.height; y++)
      for (let x = 0; x < im.width; x++) {
        let v = x % 443.5,
          w = y % 443.5;
        d[(y * im.width + x) * 4 + 3] *= S(1, 46, Math.min(v, 443.5 - v, w)) * S(1, 15, 443.5 - w);
      }
    ctx.putImageData(z, 0, 0);
    A.blast = can;
  }
  for (let id of ['back', 'front', 'charge']) {
    let im = A[id],
      can = createCanvas(im.width, im.height),
      ctx = can.getContext('2d');
    ctx.drawImage(im, 0, 0);
    let z = ctx.getImageData(0, 0, im.width, im.height),
      d = z.data;
    for (let i = 0; i < d.length; i += 4) {
      let v = Math.max(d[i], d[i + 1], d[i + 2]);
      d[i] = v;
      d[i + 1] = v * (0.12 + 0.36 * (v / 255) ** 5);
      d[i + 2] = v * 0.082;
    }
    ctx.putImageData(z, 0, 0);
    A[id] = can;
  }

  bake('focus', 35, 288, 220, 182, 0.54);
  bake('eruption', 42, 480, 296, 246, 0.59);
  bake('embers', 36, 448, 264, 212, 0.51);
  for (const side of ['back', 'front']) bake('armor-' + side, 48, 304, 208, 162, 0.52);
})();
