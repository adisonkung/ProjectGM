import { windCape } from './wind-cape';

export interface TitleArt {
  sky: HTMLImageElement;
  veil: HTMLImageElement;
  aren: HTMLImageElement;
  title: HTMLImageElement;
}

/** what a tap does now, under the name of the game: into the game, or to the sign-in first */
export const PROMPTS = {
  play: ['แตะเพื่อเข้าสู่เกม', 'TAP TO START'],
  login: ['แตะเพื่อเข้าสู่ระบบ', 'TAP TO SIGN IN'],
} as const;
export type Prompt = keyof typeof PROMPTS;
/** the name of the game stands from here on */
export const LANDED = 3.55;

type Surface = HTMLCanvasElement;
type Point = [number, number];
const T = Math.PI * 2,
  W = 1920;
const { cos, sin, pow, min, max, sqrt, abs, PI, exp } = Math;
const clamp = (x: number, a = 0, b = 1) => max(a, min(b, x)),
  mix = (a: number, b: number, u: number) => a + (b - a) * u;
const smooth = (a: number, b: number, x: number) => {
  const u = clamp((x - a) / (b - a));
  return u * u * (3 - 2 * u);
};
const wrap = (x: number) => x - Math.floor(x);

/** One camera in artwork coordinates. Screen size only changes the visible height and raster resolution. */
export function createTitleScene(canvas: Surface, assets: TitleArt, reduce: boolean) {
  const ctx = canvas.getContext('2d', { alpha: false })!;
  if (!ctx) throw new Error('Canvas unavailable');
  let H = 1080,
    scale = 1,
    promptScale = 1;
  let seed = 1734;
  const rand = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;

  /** `sharp` 0-1: less when the device cannot keep up */
  function resize(w: number, h: number, sharp = 1) {
    const dpr = clamp(devicePixelRatio, 1, 2);
    H = (W * h) / w;
    // Cap phone GPU work independently of 3x or 4x device pixels.
    scale = min(w < 1000 ? 0.78 : 1, (w * dpr) / W, 1500 / H) * sharp;
    promptScale = clamp(850 / w, 1, 1.32);
    canvas.width = Math.round(W * scale);
    canvas.height = Math.round(H * scale);
    ctx.setTransform(scale, 0, 0, scale, 0, 0);
    ctx.imageSmoothingQuality = 'medium';
  }
  function surface(w: number, h: number) {
    let c = document.createElement('canvas');
    c.width = w;
    c.height = h;
    return c;
  }
  const gold = '255,218,133',
    white = '255,255,245';
  function glow(x: number, y: number, r: number, c = gold, strength = 0.8, flats = 1) {
    if (strength <= 0) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(1, flats);
    const g = ctx.createRadialGradient(0, 0, 0, 0, 0, r);
    g.addColorStop(0, 'rgba(' + c + ',' + strength + ')');
    g.addColorStop(0.38, 'rgba(' + c + ',' + strength * 0.48 + ')');
    g.addColorStop(1, 'rgba(' + c + ',0)');
    ctx.fillStyle = g;
    ctx.fillRect(-r, -r, 2 * r, 2 * r);
    ctx.restore();
  }
  function star(x: number, y: number, r: number, c = '#fffbe3', stretch = 1) {
    if (r <= 0) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(stretch, 1);
    ctx.fillStyle = c;
    ctx.beginPath();
    ctx.moveTo(0, -r);
    for (let j = 0; j < 4; j++) {
      ctx.quadraticCurveTo(0.054 * r, -0.054 * r, r, 0);
      ctx.rotate(PI / 2);
    }
    ctx.fill();
    ctx.restore();
  }
  function line(x: number, y: number, x2: number, y2: number, c: string, w = 1) {
    ctx.beginPath();
    ctx.moveTo(x, y);
    ctx.lineTo(x2, y2);
    ctx.strokeStyle = c;
    ctx.lineWidth = w;
    ctx.stroke();
  }
  function oval(x: number, y: number, rx: number, ry: number, c: string, w = 1, start = 0, end = T) {
    ctx.strokeStyle = c;
    ctx.lineWidth = w;
    ctx.beginPath();
    ctx.ellipse(x, y, rx, ry, 0, start, end);
    ctx.stroke();
  }
  function overlay(color: string, opacity: number) {
    if (opacity <= 0) return;
    ctx.save();
    ctx.globalAlpha *= clamp(opacity);
    ctx.fillStyle = color;
    ctx.fillRect(-5, -5, W + 10, H + 10);
    ctx.restore();
  }
  const particles = Array.from({ length: 137 }, () => [rand(), rand(), rand(), rand(), rand()]);
  function sun(t: number, gain: number) {
    ctx.save();
    ctx.globalCompositeOperation = 'screen';
    ctx.globalAlpha *= gain;
    const x = -85,
      y = -60;
    glow(x, y, 1030, '255,211,129', 0.47);
    glow(x, y, 420, white, 1);
    ctx.translate(x, y);
    for (let i = 0; i < 8; i++) {
      ctx.save();
      ctx.rotate(0.22 + i * 0.145 + 0.026 * sin(t * 0.32 + i * 2.33));
      const l = 1170 + 190 * cos(i * 6),
        a = 0.09 + 0.052 * cos(2 * i + t * 0.55);
      const b = 58 + 156 * (1 + Math.cos(i * 2.7));
      ctx.globalAlpha *= a * 2.05;
      ctx.drawImage(shaft, 0, -b / 2, l * 1.31, b);
      ctx.restore();
    }
    ctx.restore();
  }
  // Track the painted aqueducts in the native 1672 x 941 sky coordinate system.
  const falls = [
    [1186, 469, 1170, 505, 26],
    [1151, 508, 1138, 571, 38],
    [1095, 607, 1088, 775, 41],
    [988, 480, 973, 536, 14],
    [944, 550, 923, 611, 18],
    [918, 625, 913, 752, 18],
    [825, 674, 821, 742, 6],
    [1401, 553, 1394, 704, 9],
    [1515, 523, 1504, 714, 8],
    [1454, 584, 1449, 722, 6],
    [575, 595, 571, 689, 4],
    [709, 660, 705, 717, 3],
  ];
  const orbit = [
    [1007, 192],
    [1048, 151],
    [1126, 119],
    [1228, 90],
    [1340, 69],
    [1476, 58],
    [1577, 69],
    [1615, 90],
    [1580, 126],
    [1490, 163],
    [1382, 192],
    [1238, 218],
    [1121, 227],
    [1034, 219],
  ];
  function onArc(p: number) {
    const n = orbit.length,
      u = wrap(p) * n,
      i = Math.floor(u),
      f = u - i;
    return [0, 1].map((k) => {
      const a = orbit[(i + n - 1) % n][k],
        b = orbit[i][k],
        c = orbit[(i + 1) % n][k],
        d = orbit[(i + 2) % n][k];
      return b + 0.5 * f * (c - a + f * (2 * a - 5 * b + 4 * c - d + f * (3 * b - 3 * c + d - a)));
    });
  }
  function city(x0: number, y0: number, w: number, h: number, t: number) {
    ctx.save();
    ctx.translate(x0, y0);
    ctx.scale(w / 1672, h / 941);
    ctx.globalCompositeOperation = 'screen';
    ctx.lineCap = 'round';
    for (const [j, [x, y, ex, ey, width]] of falls.entries()) {
      const len = ey - y;
      for (let i = 0; i < Math.ceil(width * 0.72) + 5; i++) {
        const [u, v, k] = particles[(i + 7 * j) % particles.length];
        const p = wrap(v + t * (0.73 + 0.25 * k) * sqrt(120 / len) + j);
        const m = p * (0.38 + 0.62 * p),
          b = min(1, m + 0.06 + k * 0.085);
        const side = (u - 0.5) * width;
        const col = (a: number) => mix(x, ex, 1 - (1 - a) ** 3) + side * (1 + 0.19 * a) + 0.75 * sin(a * 9 + i);
        ctx.globalAlpha = (0.25 + 0.38 * k) * sin(p * PI);
        line(col(m), y + len * m, col(b), y + len * b, '#c1ffff', 0.6 + u * 1.65);
      }
      ctx.globalAlpha = 1;
      for (let i = 0; i < 3; i++) {
        const p = wrap(t * 0.48 + i / 3 + j * 0.24);
        glow(ex + (p * 1.6 - 0.8) * width, ey - p * width * 0.72, 7 + width * (0.56 + p), white, 0.26 * sin(p * PI), 0.68);
      }
    }
    // A moving point traces the arc behind the spire, disappearing as it crosses the roof.
    for (let j = 0; j < 3; j++) {
      for (let i = 0; i < 24; i++) {
        const [x, y] = onArc(0.043 * t + j / 3 - 0.00155 * i);
        if (y > 124 && x > 1224 && x < 1392) continue;
        const a = (1 - i / 24) ** 2;
        glow(x, y, 5.4, gold, 0.4 * a);
        if (i === 0) {
          star(x, y, 10, '#fffcd9');
          glow(x, y, 23, gold, 0.48);
        }
      }
    }
    for (const [j, [x, y, r]] of [
      [1305, 39, 28],
      [1008, 194, 16],
      [1476, 59, 18],
      [1613, 90, 14],
      [1126, 119, 12],
      [1168, 296, 14],
      [1305, 82, 20],
      [1075, 263, 11],
      [948, 311, 10],
      [751, 484, 8],
      [576, 540, 7],
      [1229, 793, 14],
    ].entries()) {
      const f = 0.16 + 0.84 * pow(max(0, cos(t * 1.29 + j * 2.39)), 12);
      glow(x, y, 2.6 * r, gold, 0.6 * f);
      star(x, y, f * r, '#fffbe3', 0.83);
    }
    // Flecks of power beneath the island fall away into the mist.
    for (let i = 0; i < 22; i++) {
      const [u, v, k] = particles[5 + i],
        f = wrap(t * 0.29 + u);
      const x = 1226 + (v - 0.5) * (110 + 110 * f),
        y = 771 + 117 * f - abs(v - 0.5) * 115;
      ctx.globalAlpha = sin(f * PI) * 0.68;
      star(x, y, 1.4 + k * 3, '#ffe9a9', 0.54);
    }
    ctx.restore();
  }
  // Each cloud bank is on a separate depth plane. A long return path keeps the loop outside the frustum.
  function cloud(cx: number, cy: number, w: number, flip = 1, a = 1) {
    ctx.save();
    ctx.globalAlpha *= clamp(a);
    ctx.translate(cx, cy);
    ctx.scale(flip, 1);
    ctx.drawImage(assets.veil, -w * 0.5, 0, w, w * 0.4);
    ctx.restore();
  }
  // Build the banks once. Each plane has a soft base, so its silhouette can pass in front of
  // the next without a seam. Only clouds are translated; the city and the moon share no wind.
  let cloudMass: Surface, cumulus: Surface, wisp: Surface;
  function prepareAir() {
    const veil = assets.veil;
    function cut(x: number, y: number, w: number, h: number, foot: number) {
      const image = surface(w, h),
        g = image.getContext('2d')!;
      g.drawImage(veil, x, y, w, h, 0, 0, w, h);
      g.globalCompositeOperation = 'destination-in';
      const fade = g.createLinearGradient(0, h * foot, 0, h);
      fade.addColorStop(0, '#fff');
      fade.addColorStop(1, '#fff0');
      g.fillStyle = fade;
      g.fillRect(0, 0, w, h);
      const rim = g.createLinearGradient(0, 0, w, 0);
      rim.addColorStop(0, '#fff0');
      rim.addColorStop(0.1, '#fff');
      rim.addColorStop(0.9, '#fff');
      rim.addColorStop(1, '#fff0');
      g.fillStyle = rim;
      g.fillRect(0, 0, w, h);
      return image;
    }
    cloudMass = cut(0, 0, 1983, 793, 0.77);
    wisp = cut(1678, 91, 197, 70, 0.92);
    cumulus = cut(0, 0, 1983, 793, 0.73);
    const edge = cumulus.getContext('2d')!,
      r = edge.createLinearGradient(530, 470, 1280, 470);
    r.addColorStop(0, '#fff0');
    r.addColorStop(0.34, '#fff3');
    r.addColorStop(1, '#fff');
    edge.globalCompositeOperation = 'destination-in';
    edge.fillStyle = r;
    edge.fillRect(0, 0, 1983, 793);
  }
  // Cut a soft opening in the environment at the horizon, leaving the illuminated moon above it.
  function skyWindow(g: CanvasRenderingContext2D) {
    const strip = surface(488, 941),
      a = strip.getContext('2d')!;
    const blue = a.createLinearGradient(0, 0, 0, 941);
    for (const [pos, col] of [
      [0, '#002879'],
      [146, '#135ccc'],
      [287, '#126ade'],
      [400, '#187deb'],
      [460, '#2194f7'],
      [528, '#42b1fd'],
      [590, '#74d1fd'],
      [692, '#ffecd5'],
      [800, '#90a8ea'],
      [941, '#98abe6'],
    ] as const)
      blue.addColorStop(pos / 941, col);
    a.fillStyle = blue;
    a.fillRect(0, 0, 488, 941);
    a.globalCompositeOperation = 'destination-in';
    const side = a.createLinearGradient(220, 420, 416, 352);
    side.addColorStop(0, '#fff');
    side.addColorStop(1, '#fff0');
    a.fillStyle = side;
    a.fillRect(0, 0, 488, 941);
    const top = a.createLinearGradient(0, 0, 0, 941);
    top.addColorStop(0.146, '#fff0');
    top.addColorStop(0.186, '#fff');
    top.addColorStop(0.614, '#fff');
    top.addColorStop(0.76, '#fff0');
    a.fillStyle = top;
    a.fillRect(0, 0, 488, 941);
    g.drawImage(strip, 0, 0);
  }
  function bank(peak: number, y: number, w: number, h: number, alpha: number, flip = 1, sprite = cloudMass) {
    if (alpha < 0.005) return;
    ctx.save();
    ctx.globalAlpha *= clamp(alpha);
    ctx.translate(peak, y);
    ctx.scale(flip, 1);
    ctx.drawImage(sprite, -0.787 * w, -0.047 * h, w, h);
    ctx.restore();
  }
  // Wind runs from right to left, parallel to the cape. Each bank rises into the sunlight,
  // then drifts out of frame, with a second bank already forming underneath.
  function highClouds(t: number, dx: number, dy: number) {
    ctx.save();
    ctx.translate(dx, dy);
    for (let j = 0; j < 7; j++) {
      const [u, v, k] = particles[j + 24],
        q = wrap(u - t * (0.004 + 0.002 * k));
      const x = q * 1680 - 350,
        y = 150 + 375 * v - 52 * q + 9 * sin(0.29 * t + j);
      const a = 0.38 * sin(PI * q) * smooth(1250, 770, x);
      if (a <= 0) continue;
      ctx.globalAlpha = a;
      ctx.drawImage(wisp, x, y, 117 + 161 * k, 14 + 22 * k);
    }
    ctx.globalAlpha = 1;
    for (let j = 0; j < 3; j++) {
      const f = wrap(t / 31 + j / 3 - 0.037);
      const y = 506 - 325 * sin(PI * f) + 8 * sin(0.64 * t + j * 2);
      bank(365 - 795 * f, y, 1050 + 71 * j, 536 + 29 * j, 0.96 * smooth(0.04, 0.35, f) * (1 - smooth(0.66, 0.94, f)), -1, cumulus);
    }
    for (let j = 0; j < 3; j++) {
      const f = wrap(t / 18 + j / 3 - 0.159);
      const y = 635 - 228 * sin(PI * f) + 10 * cos(0.89 * t + j);
      bank(452 - 929 * f, y, 795 + 85 * j, 400 + 36 * j, 0.95 * smooth(0.1, 0.38, f) * (1 - smooth(0.72, 0.97, f)), -1, cumulus);
    }
    ctx.restore();
  }
  function clouds(t: number, dx: number, dy: number) {
    const extra = clamp((H - 1150) / 360);
    // Low trailing banks travel faster than the distant horizon.
    for (let j = 0; j < 5; j++) {
      const f = wrap(j / 5 + t / 48);
      const x = 2640 - 3540 * f;
      const h =
        H * (0.722 - 0.09 * extra) + dy * 0.54 + H * (0.027 * cos(j * 3.13 + t * 0.41) + 0.099 * exp(-(((x - 1410) / 320) ** 2)));
      bank(
        x + dx * 0.76,
        h,
        1250 + (j % 3) * 130,
        510 + 55 * (j % 3),
        0.87 * smooth(0, 0.11, f) * (1 - smooth(0.86, 1, f)),
        j % 2 ? 1 : -1,
      );
    }
    for (let j = 0; j < 4; j++) {
      const f = wrap(j / 4 + t / 29);
      const x = 2880 - 3790 * f;
      const h = H * (0.852 - 0.032 * extra) + dy + H * (0.05 * cos(0.43 * t + j * 2.4) + 0.061 * exp(-(((x - 1400) / 340) ** 2)));
      bank(x + dx * 1.38, h, 1580 + 110 * (j % 3), 670, 0.98 * smooth(0, 0.12, f) * (1 - smooth(0.87, 1, f)), j % 2 ? 1 : -1);
    }
  }
  function gradient(y0: number, y1: number, colors: [number, string][]) {
    const g = ctx.createLinearGradient(0, y0, 0, y1);
    colors.forEach(([v, c]) => g.addColorStop(v, c));
    ctx.fillStyle = g;
    ctx.fillRect(-10, y0, W + 20, y1 - y0 + 1);
  }
  // Wings articulate at shoulder and wrist. The local 3-D bird banks along a curved flight path.
  function bird(x: number, y: number, s: number, phase: number, roll: number, pitch: number, light: boolean, alpha: number) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(s, s);
    ctx.rotate(roll);
    ctx.globalAlpha *= alpha;
    const fl = 0.98 * sin(phase) + 0.23,
      tip = 0.68 * sin(phase - 0.84) + 0.16;
    function project(x: number, y: number, z: number): Point {
      return [x + z * 0.16, y * cos(pitch) + z * sin(pitch)];
    }
    function fill(poly: Point[], color: string) {
      ctx.beginPath();
      for (const p of poly) ctx.lineTo(...p);
      ctx.closePath();
      ctx.fillStyle = color;
      ctx.fill();
    }
    for (let d of [-1, 1]) {
      const at = (f: number, n: number) => {
        const k = min(f, 0.52),
          b = max(0, f - k);
        return project(d * (k * cos(fl) + b * cos(tip)), -k * sin(fl) - b * sin(tip), n);
      };
      const edge = [at(0.025, -0.08), at(0.29, -0.14), at(0.51, -0.15), at(0.76, -0.07), at(1.03, 0.14)];
      for (let j = 0; j < 5; j++) {
        let f = 0.98 - 0.074 * j;
        edge.push(at(f, 0.225), at(f - 0.06, 0.146));
      }
      edge.push(at(0.52, 0.134), at(0.29, 0.205), at(0.06, 0.155));
      fill(edge, light ? (d === 1 ? '#fefbea' : '#dfecff') : '#243b65');
      if (light) {
        fill([at(0.22, 0.13), at(0.47, 0.036), at(0.75, 0.045), at(0.97, 0.18), at(0.56, 0.1), at(0.3, 0.185)], '#aabedc');
      }
    }
    fill(
      [
        [-0.075, -0.045],
        [-0.04, -0.145],
        [0.01, -0.17],
        [0.073, -0.063],
        [0.035, 0.135],
        [0.135, 0.29],
        [0.012, 0.25],
        [-0.126, 0.29],
        [-0.048, 0.14],
      ],
      light ? '#fff6dd' : '#172d53',
    );
    ctx.restore();
  }
  function flock(t: number) {
    for (let i = 0; i < 15; i++) {
      const k = particles[i],
        p = wrap(t * 0.031 + k[1] * 0.46 + 0.33);
      const x = 2060 - 2180 * p,
        y = (0.5 + 0.082 * sin(p * 5.9 + 0.7) + 0.096 * k[0]) * H + 18 * sin(t * 0.63 + i);
      bird(x, y, 4 + 7 * k[3], t * (3.6 + k[4]) + i * 4, 0.13 + 0.18 * cos(t * 0.64 + i * 2), 0.68, 0.12 + k[3] > 0.53, 0.76);
    }
    for (let j = 0; j < 5; j++) {
      const u = (t - 0.91 - 0.136 * j) / 3.35;
      if (u < 0 || u > 1) continue;
      bird(
        1710 - 1520 * u + 238 * sin(u * 3.2 + j),
        H * (1.08 - 0.99 * pow(u, 0.68) + 0.034 * j),
        7 + 205 * pow(1 - u, 4),
        3.7 * t + j * 1.17,
        -0.39 + 0.24 * cos(u * 6 + j),
        0.78,
        true,
        1 - smooth(0.72, 1, u),
      );
    }
  }
  function petals(t: number, front: boolean) {
    for (let i = 0; i < particles.length; i++) {
      const [x, y, z, k, q] = particles[i];
      if (z > 0.59 !== front) continue;
      const phase = i * 3 + t * (1.4 + 2 * k);
      const u = wrap(x - t * (0.026 + 0.093 * z * z));

      const px = 968 + ((u - 0.5) * 2350 + sin(phase * 0.78) * 23 * z);
      const py = H * 0.42 + ((wrap(y - t * (0.025 + z * 0.026)) - 0.32) * H * 1.48 + sin(phase) * z * 32);
      if (px < -100 || px > W + 100 || py < -100 || py > H + 100) continue;
      const s = 1 + 18 * pow(z, 4) + k * 2;
      ctx.save();
      ctx.translate(px, py);
      ctx.globalAlpha *= clamp((0.58 + 0.3 * cos(phase)) * (1 - 0.86 * exp(-pow((px - 960) / 460, 2) - pow((py - H * 0.5) / 185, 2))));
      if (q < 0.44) {
        if (q < 0.23) {
          glow(0, 0, s * 2.2, gold, 0.68);
          star(0, 0, s * 1.17);
        } else {
          ctx.fillStyle = '#fffadd';
          ctx.beginPath();
          ctx.arc(0, 0, s * 0.38, 0, T);
          ctx.fill();
        }
      } else {
        ctx.rotate(phase * 0.63);
        ctx.scale(s, s * (0.1 + 0.6 * sin(phase * 0.8)));
        ctx.fillStyle = q > 0.78 ? '#ffdb8b' : '#fffef7';
        ctx.beginPath();
        ctx.moveTo(-1.4, 0);
        ctx.bezierCurveTo(-0.3, -0.25, 0.63, -1.16, 1.2, -0.2);
        ctx.bezierCurveTo(0.73, 0.73, -0.37, 0.56, -1.4, 0);
        ctx.fill();
      }
      ctx.restore();
    }
  }
  let crest: Surface, shine: Surface, shaft: Surface, sky: Surface;
  const plates: Partial<Record<Prompt, { art: Surface; wide: number }>> = {};
  let prompt: Prompt | null = null,
    now = 0,
    since = 0;
  function makeArt() {
    // Let the horizon dissolve behind the closer, moving banks of cloud.
    sky = surface(1672, 941);
    const aSky = sky.getContext('2d')!;
    aSky.drawImage(assets.sky, 0, 0);
    prepareAir();
    skyWindow(aSky);
    const edge = aSky.createLinearGradient(0, 821, 0, 941);
    edge.addColorStop(0, '#ffff');
    edge.addColorStop(0.38, '#fffb');
    edge.addColorStop(1, '#fff0');
    aSky.globalCompositeOperation = 'destination-in';
    aSky.fillStyle = edge;
    aSky.fillRect(0, 0, 1672, 941);
    shaft = surface(960, 166);
    const beam = shaft.getContext('2d')!;
    for (let i = 0; i < 960; i++) {
      let spread = 2 + (80 * i) / 960;
      const ramp = beam.createLinearGradient(0, 83 - spread, 0, 83 + spread);
      for (let j = 0; j <= 8; j++)
        ramp.addColorStop(j / 8, 'rgba(255,242,198,' + (1 - i / 960) ** 1.5 * Math.sin((j * PI) / 8) ** 2 + ')');
      beam.fillStyle = ramp;
      beam.fillRect(i, 0, 1, 166);
    }
    crest = surface(800, 800);
    const g = crest.getContext('2d')!;
    g.translate(400, 400);
    g.strokeStyle = '#fff0bb';
    g.fillStyle = '#fff9d2';
    function ray(x: number, y: number, r: number) {
      g.beginPath();
      g.moveTo(x, y - r);
      g.lineTo(x + r * 0.4, y);
      g.lineTo(x, y + r);
      g.lineTo(x - r * 0.4, y);
      g.closePath();
      g.fill();
    }
    function rim(r: number, a: number, b: number, w: number) {
      g.lineWidth = w;
      g.beginPath();
      g.arc(0, 0, r, a, b);
      g.stroke();
    }
    for (let j = 0; j < 4; j++) {
      g.save();
      g.rotate((PI / 2) * j);
      rim(279, 0.016, 1.553, 1.3);
      rim(289, 0.072, 1.493, 2.5);
      rim(297, 0.14, 0.57, 0.94);
      rim(297, 1.001, 1.43, 0.94);
      rim(266, 0.29, 1.28, 0.9);
      for (let k = 0; k < 42; k++) {
        g.save();
        g.rotate((k * PI) / 84);
        if (k % 7) rim(273, k % 3 ? 0.0001 : -0.002, 0.003, 3);
        else if (k) ray(273, 0, 6);
        if (k % 14 === 7) ray(289, 0, 10);
        g.restore();
      }
      g.beginPath();
      g.moveTo(0, -367);
      g.quadraticCurveTo(5, -295, 40, -292);
      g.quadraticCurveTo(5, -289, 0, -236);
      g.quadraticCurveTo(-5, -289, -40, -292);
      g.quadraticCurveTo(-5, -295, 0, -367);
      g.stroke();
      ray(0, -292, 17);
      ray(0, -348, 8);
      ray(0, -222, 5);
      g.rotate(PI / 4);
      ray(0, -288, 15);
      rim(253, -1.8, -1.34, 1.4);
      g.restore();
    }
    shine = surface(1520, 345);
  }
  /** the words with their two diamonds; `wide` = how far longer words push those out */
  function plate(of: Prompt) {
    const art = surface(1000, 200);
    const a = art.getContext('2d')!;
    a.translate(500, 100);
    const f = a.createLinearGradient(-445, 0, 445, 0);
    [
      ['0', '#0d275300'],
      ['0.24', '#081946a0'],
      ['0.5', '#091839b2'],
      ['0.76', '#081942a0'],
      ['1', '#0d275300'],
    ].forEach(([v, c]) => f.addColorStop(+v, c));
    const veil = a.createLinearGradient(0, -70, 0, 70);
    veil.addColorStop(0, '#fff0');
    veil.addColorStop(0.5, '#ffff');
    veil.addColorStop(1, '#fff0');
    a.fillStyle = f;
    a.fillRect(-450, -70, 900, 140);
    a.globalCompositeOperation = 'destination-in';
    a.fillStyle = veil;
    a.fillRect(-450, -70, 900, 140);
    a.globalCompositeOperation = 'source-over';
    a.font = "600 40px 'Eldervane Summon Serif', serif";
    a.textAlign = 'center';
    a.textBaseline = 'middle';
    a.shadowBlur = 6;
    a.shadowColor = '#081326';
    a.shadowOffsetY = 3;
    a.fillStyle = '#fff7d8';
    a.fillText(PROMPTS[of][0], 0, -7);
    const wide = max(0, a.measureText(PROMPTS[of][0]).width / 2 - 144);
    a.font = 'bold 15px Georgia, serif';
    a.fillStyle = '#ffe6af';
    a.letterSpacing = '6px';
    a.fillText(PROMPTS[of][1], 3, 42);
    a.shadowBlur = 3;
    a.shadowOffsetY = 1;
    for (let d of [-1, 1]) {
      a.save();
      a.scale(d, 1);
      a.translate(wide, -9);
      a.beginPath();
      a.moveTo(196, 0);
      a.lineTo(377, -0.6);
      a.lineTo(196, -3);
      a.lineTo(178, -1);
      a.fill();
      a.strokeStyle = '#ffe299';
      a.lineWidth = 1.8;
      a.beginPath();
      a.moveTo(162, 0);
      a.lineTo(188, -12);
      a.lineTo(205, 0);
      a.lineTo(188, 12);
      a.closePath();
      a.stroke();
      a.translate(223, -1);
      a.rotate(PI / 4);
      a.fillRect(-3, -3, 6, 6);
      a.restore();
    }
    return { art, wide };
  }
  function word(t: number, r: number) {
    const w = 854,
      h = w * 0.2254;
    const g = shine.getContext('2d')!;
    g.clearRect(0, 0, 1520, 345);
    g.globalCompositeOperation = 'source-over';
    g.drawImage(assets.title, 0, 0, 1520, 345);
    const shineAt = wrap((t - 3.04) / 6.7) * 5.16 - 0.33;
    if (shineAt < 1.45 && t > 2.76) {
      const grad = g.createLinearGradient(1520 * shineAt - 215, 0, 1520 * shineAt + 143, 117);
      grad.addColorStop(0, '#fff4c300');
      grad.addColorStop(0.38, '#ffe99766');
      grad.addColorStop(0.56, '#fffffff7');
      grad.addColorStop(0.8, '#ffecaa4d');
      grad.addColorStop(1, '#fff5ce00');
      g.globalCompositeOperation = 'source-atop';
      g.fillStyle = grad;
      g.fillRect(0, 0, 1520, 345);
    }
    ctx.save();
    ctx.scale(0.887, 0.887);
    ctx.globalAlpha *= smooth(0.13, 0.86, r);
    const k = 0.87 + 0.13 * (1 - pow(1 - r, 3));
    ctx.scale(k, k);
    ctx.save();
    ctx.shadowColor = '#081336ee';
    ctx.shadowBlur = 13 * scale;
    ctx.shadowOffsetY = 10 * scale;
    ctx.drawImage(assets.title, -w / 2, -h / 2, w, h);
    ctx.restore();
    ctx.drawImage(shine, -w / 2, -h / 2, w, h);
    const flash = smooth(0.22, 0.6, r) * (1 - smooth(0.63, 1, r));
    ctx.globalCompositeOperation = 'lighter';
    glow(0, 0, 708, gold, flash * 0.74, 0.15);
    for (const [x, y, z, p] of [
      [-405, -71, 0.59, 0.55],
      [31, -62, 0.51, 1.33],
      [120, -73, 0.35, 2.28],
      [396, -73, 0.68, 3.3],
      [120, 18, 0.51, 4.22],
      [-172, -59, 0.32, 5.33],
    ]) {
      let v = pow(max(0, cos((t - 3.6 - p) * 1.07)), 34);
      glow(x, y, 67, gold, v * z);
      star(x, y, 54 * v * z, '#fffef1', 1.6);
    }
    const b = 0.31 + 0.13 * cos(2 * t);
    glow(118, 20, 77, '76,213,255', b);
    star(118, 20, 28 + 6 * cos(t * 2), '#eaffff', 0.8);
    ctx.restore();
  }
  function sigil(t: number, x: number, y: number, r: number, alpha: number) {
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(r, r);
    ctx.globalAlpha *= clamp(alpha);
    ctx.save();
    ctx.rotate(t * 0.041 - 0.16);
    ctx.globalAlpha *= 0.56;
    ctx.drawImage(crest, -380, -380, 760, 760);
    ctx.restore();
    ctx.save();
    ctx.rotate(-0.15);
    ctx.globalCompositeOperation = 'screen';
    for (let i = 0; i < 2; i++) {
      const a = t * 0.59 + PI * i;
      for (let j = 0; j < 36; j++) {
        let u = a - 0.035 * j;
        oval(0, 0, 417, 138, 'rgba(255,238,172,' + 0.61 * (1 - j / 36) + ')', 2.2 - j * 0.048, u - 0.036, u);
      }
      const sx = 417 * cos(a),
        sy = 138 * sin(a);
      glow(sx, sy, 36, gold, 0.63);
      star(sx, sy, 14, '#ffffe0', 0.7);
    }
    ctx.restore();
    ctx.restore();
  }
  function title(t: number) {
    const x = W * 0.5,
      y = H * 0.5;
    const r = smooth(2.28, 3.96, t),
      m = smooth(1.92, 3.9, t);
    if (m <= 0) return;
    ctx.save();
    ctx.translate(x, y);
    ctx.globalAlpha *= smooth(1.95, 2.45, t);
    ctx.scale(0.943, 0.943);
    glow(0, 0, 680, '3,38,104', 0.62 * m, 0.53);
    glow(0, 0, 540, '5,26,76', 0.58 * m, 0.29);
    sigil(t, 0, 0, min(0.945, H / 1090) * (0.74 + 0.26 * m), m);
    word(t, r);
    const f = (t - 2.04) / 1.28;
    if (f >= 0 && f < 1.3) {
      ctx.save();
      ctx.globalCompositeOperation = 'lighter';
      for (let j = 100; j >= 0; j--) {
        const u = f - j * 0.0035;
        if (u < 0 || u > 1) continue;
        const a = u * PI * 2.29 - PI * 0.32,
          px = cos(a) * (1 - u) * 800 + 102 * u,
          py = sin(a) * (1 - u) * 400 + 7 * u;
        const k = 1 - j * 0.01;
        glow(px, py, 8 + 46 * k, gold, k * 0.105);
        star(px, py, 3 + 4 * k);
        if (j === 0) star(px, py, 81, '#fffbe4', 0.8);
      }
      ctx.restore();
    }
    ctx.restore();
    now = t;
    const from = max(LANDED, since),
      show = reduce ? 1 : smooth(from, from + 0.77, t);
    if (prompt && show > 0) {
      const { art, wide } = (plates[prompt] ??= plate(prompt));
      const ay = H * (H < 960 ? 0.805 : 0.847) + 12 * (1 - show),
        s = promptScale * (1.04 + 0.015 * sin(t * 2.04));
      ctx.save();
      ctx.translate(W * 0.5, ay);
      ctx.scale(s, s);
      ctx.globalAlpha = show * (0.933 + 0.067 * sin(t * 2.04));
      glow(0, 3, 475, '1,17,54', 0.8, 0.27);
      ctx.drawImage(art, -500, -100);
      ctx.globalCompositeOperation = 'lighter';
      for (let d of [-1, 1]) {
        star(d * (187 + wide), -10, 12 + 3 * cos(t * 2));
        glow(d * (187 + wide), -10, 28, gold, 0.43 + 0.19 * cos(t * 2));
      }
      ctx.restore();
    }
  }

  makeArt();
  const cape = reduce ? null : windCape(assets.aren);
  function draw(t: number, pose: number, pointerX: number, pointerY: number) {
    const windTime = t * 0.52;
    const enter = 1 - pow(1 - clamp(pose / 3.78), 3.35),
      open = smooth(0.4, 2.94, t);
    const px = pointerX + sin(pose * 0.39) * 0.31,
      py = pointerY + sin(pose * 0.62) * 0.29;
    const w = W * (1.029 + 0.245 * (1 - enter) + 0.007 * sin(pose * 0.45));
    const h = clamp((w * 941) / 1672, H * 0.855, max(H * 1.048, w * 0.485)) * (1 + 0.142 * (1 - enter));
    const x = (W - w) * 0.46 - 100 * (1 - enter) - px * 11,
      y = -3 - 12 * (1 - enter) - 1.9 * py;

    ctx.globalAlpha = 1;
    gradient(0, H, [
      [0, '#8bacea'],
      [0.68, '#c6d6ff'],
      [0.88, '#7292cc'],
      [1, '#4d65a7'],
    ]);
    ctx.save();

    ctx.drawImage(sky, x, y, w, h);
    ctx.save();
    ctx.translate(x, y);
    ctx.scale(w / 1672, h / 941);
    highClouds(windTime, -px * 8 - (1 - enter) * 90, -py * 5 - (1 - enter) * 65);
    ctx.restore();
    city(x, y, w, h, t);
    clouds(windTime, -px * 32 - 180 * (1 - enter), -py * 14 - (1 - enter) * H * 0.18);
    flock(t);
    petals(t, false);
    // Place Aren well below the skyline. Measure from his boots rather than the edge of the plate.
    const sh = min(H * 0.459, 672),
      sw = (sh * 1182) / 1330;
    const arrive = 1 - smooth(0.27, 3.2, pose);
    const ax = min(-17, W * 0.132 - sw * 0.56) - px * 11 - arrive * sw * 0.58;
    const ay = H * 0.873 - sh * 0.697 - py * 6 + arrive * H * 0.245;
    {
      ctx.save();
      ctx.translate(ax, ay);
      ctx.drawImage(cape?.frame(t) ?? assets.aren, 0, 0, sw, sh);
      const gl = pow(max(0, cos(t * 1.51 - 1)), 21);
      ctx.globalCompositeOperation = 'lighter';
      glow(sw * 0.598, sh * 0.149, sw * 0.064, gold, 0.39 * gl);
      star(sw * 0.598, sh * 0.149, sw * 0.032 * gl);
      const sx = wrap(t / 5.1 - 0.1) * 4;
      if (sx < 1) {
        const ox = sw * (0.76 + 0.2 * sx),
          oy = sh * (0.42 + 0.16 * sx);
        glow(ox, oy, sw * 0.055, white, 0.49 * sin(PI * sx));
        star(ox, oy, sw * 0.022 * sin(PI * sx));
      }
      ctx.restore();
    }
    ctx.restore();
    sun(t, 0.77);
    // Near birds pass the lens on the climb. The slower flight crosses the lower edge between title glints.
    const sweep = wrap((t + 6.1) / 14) * 14;
    for (let n = 0; n < 3; n++) {
      const f = (sweep - n * 0.42) / 3.62;
      if (f > 0 && f < 1) {
        const ff = 1 - (1 - f) ** 2;
        bird(
          2150 - 1680 * ff + 138 * n,
          H * (0.91 - 0.54 * f + 0.095 * sin(f * T) + 0.04 * n),
          (102 - 16 * n) * (1 - f) ** 2 + 12,
          3.5 * t + 1.6 * n,
          -0.17 - 0.34 * cos(t * 1.18 + n),
          0.85,
          true,
          1 - smooth(0.67, 1, f),
        );
      }
    }
    // Front cloud banks slide past the camera before the title appears.
    if (open < 1) {
      const k = 1 - open * 0.58;
      ctx.save();
      ctx.globalAlpha = 1 - smooth(0.15, 0.96, open);
      cloud(-750 + 2620 * k, H * (0.79 - 1.04 * k), 3570, -1);
      cloud(2960 - 2900 * k, H * (0.88 - 0.94 * k), 3540, 1);
      cloud(650, H * (1.1 - 0.94 * k), 3800, -1);
      ctx.restore();
      glow(W * 0.47, H * 0.39, 1400, white, 0.75 * (1 - open));
    }
    gradient(H * 0.59, H, [
      [0, '#0a295000'],
      [0.45, '#0b245624'],
      [0.76, '#07164082'],
      [1, '#040c28cf'],
    ]);
    gradient(0, H * 0.15, [
      [0, '#041d4f45'],
      [1, '#091e5000'],
    ]);
    title(t);
    petals(t, true);
    overlay('#fff9e8', 1 - smooth(0, 0.91, t));
  }
  /** null = no words: nobody knows yet who plays, or a window asks */
  function say(words: Prompt | null) {
    if (words === prompt) return;
    prompt = words;
    since = now;
  }
  return { resize, draw, say, dispose: () => cape?.dispose() };
}
