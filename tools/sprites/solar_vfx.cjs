// From the repo root: node tools/sprites/solar_vfx.cjs && npm run sprites:optimize
// Offline dependency: @napi-rs/canvas 0.1.100. solar/ holds the original four strips
// from solar.py so a new bake never samples its own output.
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { writeFileSync } = require('node:fs');
const { sin, cos, PI } = Math;
const tau = 2 * PI;
const sat = x => Math.min(1, Math.max(0, x));
const ease = x => 1 - (1 - sat(x)) ** 3;
const fract = x => x - Math.floor(x);
const rand = i => fract(sin(i * 161.87 + 1.37) * 27841.33);
const gold = '#ffb331', ivory = '#fff4b4';
let c;
function bake(name, w, h, count, draw) {
  if (process.argv.length > 2 && !process.argv.slice(2).includes(name)) return;
  const atlas = createCanvas(w * count, h);
  const frame = createCanvas(w * 2, h * 2);
  c = frame.getContext('2d');
  const out = atlas.getContext('2d');
  out.imageSmoothingQuality = 'high';
  for (let i = 0; i < count; ++i) {
    c.clearRect(0, 0, w * 2, h * 2);
    c.save();
    c.scale(2, 2);
    c.lineJoin = 'round';
    draw(i / (count - 1), i / count);
    c.restore();
    out.drawImage(frame, w * i, 0, w, h);
  }
  writeFileSync('public/sprites/fx-solar-' + name + '.png', atlas.toBuffer('image/png'));
}

function paint(fill, stroke, width) {
  if (fill) { c.fillStyle = fill; c.fill(); }
  if (stroke) { c.strokeStyle = stroke; c.lineWidth = width; c.stroke(); }
}
function poly(points, fill, stroke, width = 1) {
  c.beginPath();
  c.moveTo(...points[0]);
  for (let i = 1; i < points.length; ++i) c.lineTo(...points[i]);
  c.closePath();
  paint(fill, stroke, width);
}
function gradient(x, y, u, v, stops) {
  const g = c.createLinearGradient(x, y, u, v);
  stops.forEach((color, i) => g.addColorStop(i / (stops.length - 1), color));
  return g;
}
function local(x, y, angle, alpha, draw) {
  if (alpha <= .001) return;
  c.save();
  c.translate(x, y);
  c.rotate(angle);
  c.globalAlpha *= sat(alpha);
  draw();
  c.restore();
}
function glow(x, y, rx, ry, color, alpha = 1) {
  if (rx <= 0 || ry <= 0 || alpha <= .001) return;
  c.save();
  c.translate(x, y);
  c.scale(rx, ry);
  c.globalAlpha *= sat(alpha);
  const g = c.createRadialGradient(0, 0, 0, 0, 0, 1);
  g.addColorStop(0, color);
  g.addColorStop(.32, color + '97');
  g.addColorStop(.66, color + '2c');
  g.addColorStop(1, color + '00');
  c.fillStyle = g;
  c.fillRect(-1, -1, 2, 2);
  c.restore();
}
function ring(x, y, rx, ry, color, width, a = 0, b = tau) {
  c.beginPath();
  c.ellipse(x, y, rx, ry, 0, a, b);
  paint(null, color, width);
}
function diamond(w, h, fill, stroke, width) {
  poly([[0,-h], [w,0], [0,h], [-w,0]], fill, stroke, width);
}
function star(x, y, r, tint, tall = 1.5) {
  if (r < .15) return;
  glow(x, y, 2*r, 2*r, tint, .7);
  local(x, y, 0, 1, () => {
    c.scale(1, tall);
    const d = r * .16;
    poly([[0,-r],[d,-d],[r,0],[d,d],[0,r],[-d,d],[-r,0],[-d,-d]], '#ffffff');
  });
}

const ember = '#ff6717', rose = '#ff3473';
const smooth = x => sat(x) ** 2 * (3 - 2 * sat(x));

// Mix adjacent source frames in premultiplied alpha onto an empty frame.
function sample(strip, count, frame, alpha = 1) {
  const w = strip.width / count, h = strip.height;
  c.save();
  c.globalCompositeOperation = 'lighter';
  for (const i of [Math.floor(frame), Math.floor(frame) + 1]) {
    c.globalAlpha = alpha * (1 - Math.abs(i - frame));
    c.drawImage(strip, i % count * w, 0, w, h, 0, 0, w, h);
  }
  c.restore();
}

// A tapered ribbon with a moving highlight, following a circular orbit.
function arc(angle, radius, length, thickness, color) {
  local(0, 0, angle, 1, () => {
    const points = [];
    for (let i = 0; i <= 36; i++) {
      const t = i/36, a = -length*t, r = radius + thickness*sin(PI*t);
      points.push([r*cos(a), r*sin(a)]);
    }
    for (let i = 36; i >= 0; i--) {
      const a = -length*i/36;
      points.push([radius*cos(a), radius*sin(a)]);
    }
    poly(points, gradient(radius, 0, radius*cos(length), -radius*sin(length),
      [ivory, color, color+'00']));
    star(radius, 0, thickness*1.8, color, 1);
  });
}

function orbit(t) {
  local(128, 128, 0, 1, () => {
    // Two opposing streams spiralling in to the original iris.
    const r = 99 - 69*smooth(t);
    for (let k = 0; k < 2; k++) {
      arc(PI*k + tau*(.74*t + .51*t*t), r, 1.98, 2.8, gold);
    }
    for (let i = 0; i < 54; i++) {
      const q = fract(rand(i) + t*(1.6 + rand(i+83)));
      const a = i*2.4 + q*1.65, d = 12 + 102*(1-q)**1.25;
      const x = d*cos(a), y = d*sin(a), size = sin(PI*q)*(1 + 2*rand(i+5));
      glow(x, y, size*2.8, size*2.8, gold);
      star(x, y, size, ivory);
    }
    const flare = smooth((t-.68)/.32);
    glow(0, 0, 125, 10, gold, flare);
    glow(0, 0, 113, 2, '#ffffff', flare);
  });
}

function corona(t) {
  const growth = ease(t*1.95), r = 54 + 51*growth + 3*sin(t*tau*2);
  local(160, 160, 0, 1, () => {
    glow(0, 0, 159, 159, '#240027');
    glow(0, 0, r*1.5, r*1.5, rose);
    // Coronal plumes move at different speeds along the limb.
    for (let i = 0; i < 108; i++) {
      const a = tau*i/108 + .53*t, heat = .5+.5*sin(7*a-9*t+sin(13*a+6*t));
      const l = 14 + 27*heat*(.5+.5*rand(i));
      local(r*cos(a), r*sin(a), a+.45, .6, () => glow(4,0,l,10, i%4 ? ember : gold));
    }
    for (let i = 0; i < 5; i++) {
      arc(i*tau/5 + 1.7*t, r+4+3*sin(8*t+i), 1.15, 2.3, gold);
    }
    c.beginPath();
    c.arc(0, 0, r, 0, tau);
    paint(gradient(0,-r,0,r,['#150822','#09091c','#3c0c31']), ivory, 2.5);
    ring(0,0,r-3,r-3,'#ff8b27',1);
    for (let i = 0; i < 36; i++) {
      const a = tau*i/36 - .38*t;
      local((r-9)*cos(a),(r-9)*sin(a),a,.86,() => diamond(i%3 ? 2 : 5,1.6,gold));
    }
    const a = -2.3 + t*3.5, x = r*cos(a), y = r*sin(a);
    glow(x,y,42,38,gold);
    glow(x,y,53,3,ivory);
    star(x,y,16,ivory);
    for (let i = 0; i < 60; i++) {
      const p = fract(rand(i) + t*1.4), a = i*2.4 + .45*p, d = r+44*p;
      star(d*cos(a),d*sin(a),sin(PI*p)*2.6, gold);
    }
  });
}

function impact(strip, t, size, eclipse) {
  const x = size/2, y = size*380/512;
  // Bring the original fourth (peak) pose forward; spend more time on the falling embers.
  const index = t < .22 ? 3*t/.22 : 3+4*(t-.22)/.78;
  sample(strip, 8, index);
  const burst = sin(PI*sat(t/.64))**2, wave = ease(t*1.45);
  const light = eclipse ? rose : ember;
  local(x, y, 0, 1, () => {
    glow(0,0,x,43,light,burst);
    glow(0,0,x*.86,6,ivory,burst);
    local(0,0,0,(1-t)**2,() => {
      c.scale(1,.28);
      const r = x*(.33+.62*wave);
      ring(0,0,r,r,light,6*(1-t));
      ring(0,0,r-2,r-2,ivory,2);
      for (let k=0;k<4;k++) arc(k*PI/2 + t*2,r-11,1.35,3,gold);
    });
    // Keep the seal low and extend Judgement above the party.
    const height = y*(eclipse ? .99 : .83)*ease(t*5);
    const width = (eclipse ? 21 : 12)*(1-.72*t);
    local(0,0,0,burst,() => {
      glow(0,-height*.49,width*3,height*.51,light);
      for (const k of [1,.42,.18]) {
        const color = k===1 ? light : k===.42 ? gold : '#ffffff';
        const w = width*k;
        poly([[-w,0],[-w*.57,-height],[w*.57,-height],[w,0]],
          gradient(0,0,0,-height,[color,color,color+'a0',color+'00']));
      }
      star(0,-height*.7,12,ivory,2.2);
    });
    for(let i=0;i<(eclipse ? 44 : 28);i++){
      const q = sat((t-.12*rand(i))/(.68+.2*rand(i+5)));
      const dx = (i%2 ? 1 : -1)*(.2+rand(i+2)*.72)*x*ease(q);
      const dy = -y*(.16+.69*rand(i+6))*4*q*(1-q);
      local(dx,dy,.55*sin(4*q+i),sin(PI*q),() => {
        glow(0,0,7,13,light);
        if(i%3) diamond(1.7,4+rand(i)*5,ivory);
        else star(0,0,4+2*rand(i),gold);
      });
    }
  });
}

async function build() {
  const original = name => loadImage(__dirname + '/solar/fx-solar-' + name + '.png');
  const emitter = await original('emitter'), beam = await original('beam');
  bake('emitter',256,256,26,t => {
    sample(emitter,1,0);
    local(128,128,0,1,() => {
      const r = 37 + 60*ease(t);
      for (let i=0;i<3;i++) arc(i*tau/3+3.2*t,r,1.8,4,gold);
      glow(0,0,83,78,ember,.65);
      glow(0,0,76,22,ivory);
      star(0,0,24+9*sin(3*PI*t),ivory);
      for (let i=0;i<28;i++) {
        const a=i*2.4, q=fract(t*1.5+rand(i)), d=45+69*q;
        star(d*cos(a),d*sin(a),3*sin(q*PI),gold);
      }
    });
  });
  bake('beam',768,120,20,(t,phase) => {
    sample(beam,8,phase*16);
    for (let i=0;i<18;i++) {
      const q=fract(phase*(1+rand(i)*1.3)+rand(i+20));
      const x=q*768, y=60+(i%2 ? 1 : -1)*(13+23*rand(i))*(.7+.3*sin(t*6+i));
      glow(x,y,44,6,gold,sin(PI*q));
      glow(x,y,26,2,ivory,sin(PI*q));
    }
    glow(370,60,490,17,ivory,.55+.24*sin(phase*tau*3));
  });
  const seal = await original('seal-impact'), judgement = await original('judgement-impact');
  bake('seal-impact',320,320,25,t => impact(seal,t,320,false));
  bake('judgement-impact',360,360,30,t => impact(judgement,t,360,true));
  bake('s3-corona',320,320,48,corona);
  bake('s1-orbit',256,256,60,orbit);
}
build().catch(error => { console.error(error); process.exitCode = 1; });
