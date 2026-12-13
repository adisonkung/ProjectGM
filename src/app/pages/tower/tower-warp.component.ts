import { afterNextRender, Component, DestroyRef, ElementRef, inject, input, NgZone, viewChild } from '@angular/core';
import { CLIMB_ART } from './tower-climb-art';

export const WARP_MS = 1850;
type Palette = 'normal' | 'boss' | 'nightmare';
export interface TowerWarp {
  floor: number;
  palette: Palette;
  started: number;
  base: HTMLImageElement;
  vortex: HTMLImageElement;
  panel: DOMRect;
  button: DOMRect;
  origin: { x: number; y: number };
}

export function warpPalette(nightmare: boolean, boss: boolean): Palette {
  return nightmare ? 'nightmare' : boss ? 'boss' : 'normal';
}

// Centre of the painted swirl in climb-base.webp, independent of the viewport.
const eye = { x: 446, y: 1363 };
export function warpOrigin(base: DOMRect, panel: DOMRect, plate: DOMRect | undefined, height: number) {
  const k = base.width / CLIMB_ART.width;
  const gate = { x: base.left + eye.x*k, y: base.top + eye.y*k };
  const visible = (y: number) => y >= Math.max(0, panel.top) && y <= Math.min(height, panel.bottom);
  if (visible(gate.y)) return gate;
  // Higher floors scroll the entrance away. Open the same gate over the selected balcony.
  const y = plate && plate.top + plate.height/2;
  if (y != null && visible(y)) return { x: gate.x, y };
  return { x: panel.left + panel.width/2, y: height/2 };
}

const tau = Math.PI*2;
const mix = (a: number, b: number, t: number) => a + (b-a)*t;
function smooth(a: number, b: number, t: number) {
  const x = Math.max(0, Math.min(1, (t-a)/(b-a)));
  return x*x*(3-2*x);
}

@Component({
  selector: 'app-tower-warp',
  template: `
    <canvas #scene aria-hidden="true" [class]="warp().palette"></canvas>
    <span role="status">กำลังวาร์ปสู่ชั้น {{ warp().floor }}</span>
  `,
  styles: `
    :host { position: fixed; inset: 0; z-index: 1000; overflow: hidden; touch-action: none; }
    span { position: absolute; width: 1px; height: 1px; overflow: hidden; clip-path: inset(50%); }
    canvas { display: block; width: 100%; height: 100%; }
    .boss { filter: sepia(.94) saturate(3.2) contrast(1.16) brightness(1.04); }
    .nightmare { filter: grayscale(1) sepia(.95) hue-rotate(-42deg) saturate(6) brightness(.68) contrast(1.5); }
  `,
})
export class TowerWarpComponent {
  readonly warp = input.required<TowerWarp>();
  private readonly scene = viewChild.required<ElementRef<HTMLCanvasElement>>('scene');

  constructor() {
    const destroy = inject(DestroyRef), zone = inject(NgZone);
    let raf = 0;
    afterNextRender(() => zone.runOutsideAngular(() => {
      const canvas = this.scene().nativeElement;
      const c = canvas.getContext('2d');
      if (!c) return;
      const w = window.innerWidth, h = window.innerHeight;
      const k = Math.min(1, 1600/w, 1000/h);
      canvas.width = Math.round(w*k);
      canvas.height = Math.round(h*k);
      c.scale(k,k);
      const warp = this.warp();
      const draw = portalPainter(c, w, h, warp);
      const frame = (now: number) => {
        const elapsed = Math.max(0, now-warp.started);
        draw(elapsed/1000);
        if (elapsed < WARP_MS) raf = requestAnimationFrame(frame);
      };
      frame(performance.now());
    }));
    destroy.onDestroy(() => cancelAnimationFrame(raf));
  }
}

// One clock for the zoom, animated vortex, orbiting seal and outward star trails.
function portalPainter(c: CanvasRenderingContext2D, w: number, h: number, warp: TowerWarp) {
  const { base, vortex, origin, panel, button, palette } = warp;
  const { sin, cos } = Math;
  const scale0 = panel.width / CLIMB_ART.width;
  const framing = Math.max(w/1280, h/800);
  // Keep depth independent of the golden-angle spacing, so trails fill the aperture.
  const stars = Array.from({length: palette === 'boss' ? 520 : 400}, (_,i) => ({
    angle: i*2.39996, depth: (i*Math.SQRT2)%1, size: .78+3*((i*.317)%1)**4,
  }));

  // Feather the side edges once, so the original narrow tower column can expand over the UI.
  const art = document.createElement('canvas');
  art.width = CLIMB_ART.width;
  art.height = CLIMB_ART.baseHeight;
  const ctx = art.getContext('2d')!;
  function prepareArt() {
    if (!base.naturalWidth) return;
    ctx.drawImage(base,0,0);
    ctx.globalCompositeOperation = 'destination-in';
    for (const gradient of [ctx.createLinearGradient(0,0,art.width,0), ctx.createLinearGradient(0,0,0,art.height)]) {
      gradient.addColorStop(0,'transparent');
      gradient.addColorStop(.075,'black');
      gradient.addColorStop(.925,'black');
      gradient.addColorStop(1,'transparent');
      ctx.fillStyle = gradient;
      ctx.fillRect(0,0,art.width,art.height);
    }
  }
  prepareArt();

  function glow(x: number, y: number, radius: number, color: string) {
    const light = c.createRadialGradient(x,y,0,x,y,radius);
    light.addColorStop(0,color);
    light.addColorStop(1,color+'00');
    c.fillStyle = light;
    c.fillRect(x-radius,y-radius,radius*2,radius*2);
  }

  function glint(x: number, y: number, r: number) {
    c.fillStyle = '#fff3c7';
    c.beginPath();
    for (let i=0; i<8; i++) {
      const d = i%2 ? r*.145 : r, a = i*tau/8;
      c.lineTo(x+d*cos(a),y+1.23*d*sin(a));
    }
    c.closePath();
    c.fill();
  }

  function seal(r: number, t: number) {
    c.save();
    c.rotate(-.56*t);
    c.scale(r/260,r/260);
    c.strokeStyle = '#ffda93';
    c.lineWidth = 1.35;
    for (const radius of [239,260]) {
      c.beginPath();
      c.arc(0,0,radius,0,tau);
      c.stroke();
    }
    for (let i=0; i<12; i++) {
      c.rotate(tau/12);
      c.beginPath();
      c.arc(0,0,254,.045,tau/12-.045);
      c.stroke();
      glint(258,0,i%3 ? 11 : 20);
      for (let j=1; j<=6; j++) {
        const a = j*tau/84;
        c.fillRect(246*cos(a)-1,246*sin(a)-1,2,2);
      }
    }
    c.restore();
  }

  return (t: number) => {
    c.clearRect(0,0,w,h);
    const move = smooth(.15,.83,t), dive = smooth(.855,1.63,t);
    const x = mix(origin.x,w/2,move), y = mix(origin.y,h/2,move)+32*sin(Math.PI*move);
    const scale = scale0 * Math.pow(2.07*framing/scale0,smooth(.15,.89,t)) * Math.exp(2.28*dive);
    const radius = (104+14*dive)*scale;
    c.save();
    c.globalAlpha = smooth(.10,.56,t);
    c.fillStyle = '#0b0820';
    c.fillRect(0,0,w,h);
    glow(x,y,Math.max(w,h)*.9,'#39266c');

    c.save();
    c.globalAlpha = smooth(.048,.307,t);
    c.beginPath();
    c.rect(panel.left*(1-move),panel.top*(1-move),mix(panel.width,w,move),mix(panel.height,h,move));
    c.clip();
    c.translate(x,y);
    c.rotate(-.031*sin(Math.PI*move)+.16*dive);
    c.scale(scale,scale);
    c.drawImage(art,-eye.x,-eye.y);
    c.restore();

    if (t<.35) {
      c.globalAlpha = smooth(0,.05,t)*(1-smooth(.06,.35,t));
      c.globalCompositeOperation = 'lighter';
      const bx = button.left+button.width*.77, by = button.top+button.height/2;
      glow(bx,by,52,'#ffac56');
      glint(bx,by,22);
      c.globalCompositeOperation = 'source-over';
    }
    c.translate(x,y);
    c.globalAlpha = smooth(.08,.57,t);
    if (vortex.naturalWidth) {
      const frame = Math.min(63,Math.max(0,Math.floor(48*t)-4));
      const size = vortex.naturalWidth/8;
      c.drawImage(vortex,frame%8*size,Math.floor(frame/8)*size,size,size,-radius,-radius,2*radius,2*radius);
    }
    c.globalCompositeOperation = 'lighter';
    c.globalAlpha = .75*smooth(.28,.72,t);
    seal(radius,t);
    if (palette === 'boss') seal(radius*1.15,-t);
    for (const [dx,dy] of [[-2,-170],[-128,-49],[124,-49],[-182,42],[182,42],[0,0]]) {
      const r = scale*(11+2*sin(6*t+dx));
      glow(dx*scale,dy*scale,r*2.2,'#854bff');
      glint(dx*scale,dy*scale,r);
    }
    c.globalAlpha = .23*smooth(.11,.65,t);
    glow(0,0,radius*1.55,'#6738ff');
    const intensity = smooth(.06,.55,t);
    for (const star of stars) {
      const z = (star.depth+.25*t+.85*dive)%1;
      const a = star.angle+.48*t-.54*z;
      const d = radius*(.025+2.35*z*z);
      const u = cos(a), v = sin(a), px = u*d, py = v*d;
      if (Math.abs(px+x-w/2)>w/2+40 || Math.abs(py+y-h/2)>h/2+40) continue;
      c.globalAlpha = intensity*smooth(0,.19,z)*(1-smooth(.75,1,z))*(.75+.25*sin(7*t+star.angle));
      if (star.size > 2.6) glint(px,py,star.size*2.3);
      else {
        c.lineWidth = star.size;
        c.strokeStyle = '#fff0cd';
        const length = 1.5+d*.21*dive;
        c.beginPath();
        c.moveTo(px,py);
        c.lineTo(px+u*length,py+v*length);
        c.stroke();
      }
    }
    c.restore();

    // Dip to the same black as BattleEntry, including while the route chunk loads.
    c.globalAlpha = smooth(1.40,1.81,t);
    c.fillStyle = '#000';
    c.fillRect(0,0,w,h);
    c.globalAlpha = 1;
  };
}
