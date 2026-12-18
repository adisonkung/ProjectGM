import type { LaneBarrage } from '../../battle/engine/battle-engine';
import { burst, clamp, Context, ease, glow, mix, Point, portal, star, tau, weapon } from './regulus-fx';

const CELL = 104.5;

/** The warning spans exactly the row the engine locked. Its leading edge follows each impact. */
function lane(g: Context, y: number, age: number, time: number, interval: number, opacity: number) {
  const front = 1672 - Math.max(0, time / interval + .5) * CELL;
  g.save();
  g.globalAlpha = opacity;
  const grad = g.createLinearGradient(0, y - 48, 0, y + 48);
  grad.addColorStop(0, '#ff43559f');
  grad.addColorStop(.18, '#bc001f8c');
  grad.addColorStop(.5, '#63001dba');
  grad.addColorStop(.82, '#bc001f8c');
  grad.addColorStop(1, '#ff43559f');
  g.fillStyle = grad;
  g.fillRect(0, y - 48, 1672, 96);
  g.globalCompositeOperation = 'lighter';
  for (let j = 0; j < 16; j++) {
    const x = CELL * (j + .5);
    g.globalAlpha = opacity * (x < front ? .82 : .27);
    glow(g, x, y, 65, '#ff2044', .68);
    g.fillStyle = '#ffbe71';
    for (const side of [-1, 1]) {
      star(g, x, y + 42 * side, 57, 2);
      star(g, x, y + 42 * side, 6, 4);
    }
    g.save();
    g.translate(x - 11 * Math.sin(age * 9 + j), y);
    g.beginPath();
    g.moveTo(-20, 0);
    g.lineTo(10, -14);
    g.lineTo(0, 0);
    g.lineTo(10, 14);
    g.fill();
    g.restore();
  }
  g.restore();
}

function impale(g: Context, arms: HTMLImageElement, k: number, from: Point, p: Point, age: number) {
  if (age < -.58 || age > .87) return;
  const dx = p.x - from.x, dy = p.y - from.y;
  const travel = clamp(1 + age / .58);
  const q = travel ** 1.5;
  // A quadratic arc leaves the shared gate. The final tangent always drives the tip down-left.
  const bend = dy * (.42 + .06 * k);
  const point = (f: number) => ({
    x: from.x + dx * f * (2 - f) + 2 * bend * (1 - f) * f,
    y: from.y + dy * f * f,
  });
  const tip = point(q);
  const fade = 1 - ease((age - .48) / .39);
  const color = k % 2 ? '#ff3655' : '#ff9b27';
  g.save();
  g.globalAlpha = fade * ease(travel * 6);
  if (age < .14) {
    const tail = point(Math.max(0, q - .33));
    const grad = g.createLinearGradient(tail.x, tail.y, tip.x, tip.y);
    grad.addColorStop(0, color + '00');
    grad.addColorStop(.75, color + 'ae');
    grad.addColorStop(1, '#fff1be');
    g.save();
    g.globalCompositeOperation = 'lighter';
    g.globalAlpha *= 1 - ease(age / .14);
    g.strokeStyle = grad;
    g.beginPath();
    for (let n = 0; n <= 14; n++) {
      const v = point(Math.max(0, q - .33 * (1 - n / 14)));
      g.lineTo(v.x, v.y);
    }
    g.lineWidth = 19;
    g.stroke();
    g.lineWidth = 4;
    g.stroke();
    g.restore();
  }
  const recoil = age > 0 ? Math.sin(age * 39) * Math.exp(-age * 11) * 16 : 0;
  const length = (k === 1 ? 193 : 154) * ease(travel * 2.4) + recoil;
  weapon(g, arms, k, tip, dx * (1 - q) + bend * (1 - 2 * q), dy * q, length, age < 0 ? 1 : fade * .42);
  if (age >= 0) {
    burst(g, p.x, p.y, age / .38, 98, color);
    g.translate(p.x, p.y);
    g.globalCompositeOperation = 'lighter';
    g.scale(1, .26);
    glow(g, 0, 0, 85, color);
    g.fillStyle = '#fff6c7';
    star(g, 0, 0, 70, 10);
  }
  g.restore();
}

export function skyBarrage(
  g: Context, fg: Context, eclipse: HTMLImageElement, gate: HTMLImageElement, arms: HTMLImageElement,
  gates: number[][], pattern: LaneBarrage, age: number, duration: number, t: number, height: number, sky: number, phase: boolean,
) {
  const { interval, weapons } = pattern;
  const time = age - duration;
  const last = (weapons.length - 1) * interval;
  const center = { x: 986, y: (sky + .53) * CELL };
  const floor = (sky + 2.91 + pattern.lane) * CELL;
  const merge = ease(age / .85) * (1 - ease((time - last - .12) / .82));
  const open = ease((age - .48) / .69) * (1 - ease((time - last) / .65));
  g.save();
  g.globalAlpha = merge * .36;
  g.fillStyle = '#180521';
  g.fillRect(0, 0, 1672, height);
  g.restore();
  lane(g, floor, age, time, interval, ease(age / .36) * (1 - ease((time - last) / .5)));
  if (merge < 1) {
    gates.forEach(([x, level, k], i) => {
      const s = 1 - merge;
      const px = mix(x, center.x, merge), py = mix(height * level, center.y, merge) - 64 * Math.sin(Math.PI * merge);
      portal(g, gate, px, py, 53 * s, t * (i % 2 ? -1 : 1) + i, merge, phase);
      weapon(g, arms, k, { x: px - s * 30, y: py + s * 53 }, -.58, 1, 107 * s, merge);
    });
  }
  if (open > 0) {
    g.save();
    g.translate(center.x, center.y);
    const pulse = time >= -.58 && time <= last ? (1 + Math.cos(tau * (time + .58) / interval)) / 2 : 0;
    const r = (187 + 6 * Math.sin(t * 5) + 4 * pulse) * open;
    glow(g, 0, 0, r * 1.35, '#fa202e', .65);
    g.rotate(age * .41);
    g.drawImage(eclipse, -r, -r, 2 * r, 2 * r);
    g.globalCompositeOperation = 'lighter';
    glow(g, 0, 0, r * (.3 + .39 * pulse), '#ff9234');
    g.fillStyle = '#ffdc84';
    for (let i = 0; i < 54; i++) {
      const f = (age * .84 + i * .618) % 1;
      const a = i * 2.4 - f * 2;
      const d = r * (1.32 - f * .68);
      g.globalAlpha = Math.sin(f * Math.PI) * open;
      star(g, d * Math.cos(a), d * Math.sin(a), i % 3 ? 2 : 7, 3);
    }
    g.restore();
    burst(g, center.x, center.y, (age - .79) / .68, 270, '#ff9141');
  }
  weapons.forEach((k, i) => impale(fg, arms, k, center, { x: (weapons.length - i - .5) * CELL, y: floor }, time - i * interval));
}
