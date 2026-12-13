// node tools/sprites/jadecrest_vfx.cjs  (offline build dependency @napi-rs/canvas 0.1.100)
const { createCanvas, loadImage } = require('@napi-rs/canvas');
const { writeFileSync } = require('node:fs');
const { sin, cos, PI } = Math;
const tau = 2 * PI;
const sat = x => Math.min(1, Math.max(0, x));
const ease = x => 1 - (1 - sat(x)) ** 3;
const fract = x => x - Math.floor(x);
const rand = i => fract(sin(i * 161.87 + 1.37) * 27841.33);
const gold = '#ffb331', ivory = '#fff4b4', deep = '#008477', jade = '#2affad', pale = '#ccffef';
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
  writeFileSync('public/sprites/fx-jadecrest-' + name + '.png', atlas.toBuffer('image/png'));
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
function jewel(x, y, size, angle = 0) {
  local(x, y, angle, 1, () => {
    c.scale(size, size);
    diamond(.56, 1.13, '#67341a', ivory, .055);
    diamond(.5, 1, gradient(0,-1,0,1,[ivory,gold,'#be5d11',ivory]));
    diamond(.33, .74, '#003a32', '#ffd97a', .06);
    poly([[0,-.64],[.26,0],[0,.62],[0,0]], '#00a684');
    poly([[-.26,0],[0,-.64],[0,0],[0,.62]], jade);
    diamond(.11,.49,pale);
  });
}
function feather(x, y, length, bow, thickness, color, highlight) {
  const grad = gradient(x,y,x+length,y+bow,[color+'00',color+'9b',highlight,color+'29']);
  c.beginPath(); c.moveTo(x,y);
  c.bezierCurveTo(x+length*.34,y+thickness,x+length*.76,y+bow*.38+thickness,x+length,y+bow);
  c.bezierCurveTo(x+length*.76,y+bow*.52,x+length*.34,y,x,y);
  paint(grad,grad,.8);
}
function fragments(t,count=102) {
  for (let i=0;i<count;i++) {
    const rock=i%4===0, side=rand(i+128)>.5 ? 1 : -1;
    const f=sat((t-.085*rand(i+17))*(1.08+.68*rand(i+9)));
    const x=(rand(i+14)-.5)*147 + side*ease(f)*(24+73*rand(i+42));
    const y=rand(i+51)*54 - 4*f*(1-f)*(54+rand(i+72)*(rock ? 114 : 152));
    const r=(rock ? 5+rand(i+45)*9 : 1+rand(i+15)*3)*(1-.48*f);
    local(x,y,side*(i+f*7),sat(20*f)*sat(4-4*f),()=>{
      if (rock) {
        poly([[-r,-r*.4],[0,-r],[r,-r*.25],[r*.67,r*.67],[-r*.42,r]],'#107565',gold,1.2);
        poly([[-r,-r*.4],[0,-r],[r,-r*.25],[0,-r*.07]],ivory);
        poly([[0,-r*.07],[r,-r*.25],[r*.67,r*.67],[-r*.42,r]],'#123a38');
      } else {
        glow(0,0,r*3,r*6,gold);
        diamond(r*.64,r*(1+4*(1-f)),ivory);
      }
    });
  }
}
function crescent(x,y,rx,ry,start,span,width,color,light=pale) {
  const pts=[];
  for(const side of [1,-1]) for(let j=0;j<=40;j++){
    const t=side>0 ? j/40 : 1-j/40,a=start+span*t;
    const d=side*width*sin(PI*t)**1.45;
    pts.push([x+(rx+d)*cos(a),y+(ry+d)*sin(a)]);
  }
  poly(pts,gradient(x-rx,y-ry,x+rx,y+ry,[color+'1c',color,light,'#ffffff',color+'50']));
}
function leaf(x,y,r,a,alpha,light) {
  local(x,y,a,alpha,()=>{
    c.scale(r,r);
    c.beginPath();c.moveTo(0,1);
    c.bezierCurveTo(-.6,.1,-.38,-.5,.24,-1);
    c.quadraticCurveTo(.56,.49,0,1);
    paint(gradient(0,-1,0,1,light?[ivory,gold,'#c76314']:[pale,jade,deep]),light?ivory:pale,.06);
    poly([[0,1],[.24,-1],[.07,.02]],light?ivory:pale);
  });
}
// The two halves of the orbit cross at the sides of the paws.
function garden(t,front) {
  const x=160,y=162.5,phase=t*1.7;
  if(!front){
    glow(x,y,159,72,'#00c38e',.82);
    local(x,y,0,.98,()=>{
      c.scale(1,.34);
      ring(0,0,130,130,'#004632bb',12);
      for(const [r,col,w] of [[138,ivory,1.7],[133,gold,2],[124,jade,2],[106,pale,1]])ring(0,0,r,r,col,w);
      for(let i=0;i<12;i++)local(0,0,tau*i/12+phase*.36,1,()=>{
        c.beginPath();c.moveTo(-34,-126);c.quadraticCurveTo(0,-110,0,-62);c.quadraticCurveTo(0,-110,34,-126);
        paint('#00c98776',ivory,1.3);
        local(0,-106,0,1,()=>diamond(6,18,pale));
        for(let j=-2;j<=2;j++)local(0,0,j*.083,1,()=>local(0,-128,0,1,()=>diamond(1.5,j===0?4:2,gold)));
      });
    });
    for(let i=0;i<7;i++) {
      const a=i*PI/6;
      glow(x+122*cos(a),y-36*sin(a)-22,22,62,jade,.38+.24*sin(6*t+i));
    }
  }
  for(let i=0;i<8;i++) {
    const a=phase+tau*i/8;
    if ((sin(a)>0)!==front) continue;
    const px=x+137*cos(a),py=y+46*sin(a)-5-4*sin(a*3+t*5);
    glow(px,py,21,25,jade,.75);
    jewel(px,py,12+2*cos(i*PI),.18*cos(a));
    star(px,py-7,3+2*cos(a*3),ivory);
  }
  for(let i=0;i<68;i++) {
    const a=tau*rand(i)+phase*.8, f=fract(rand(i+21)+t*(1+rand(i+44)));
    if ((sin(a)>0)!==front) continue;
    const px=x+(128-26*f)*cos(a+.09*sin(5*f)),py=y+42*sin(a)-f*(front?68:123);
    const life=sin(PI*f);
    if(i%4===0)leaf(px,py,8*life,a+f*3,life,i%3===0);
    else star(px,py,life*(1+rand(i+7)*2.6),i%3?jade:gold);
  }
  for(let i=0;i<3;i++) {
    const a=(front?0:PI)+fract(t*.86+i/3)*PI;
    local(x,y-6-i*3,0,.7*sin(a%PI),()=>crescent(0,0,138,48,a-.64,1.28,2.2,i===1?gold:jade));
  }
}
bake('charge-under',320,240,48,t=>garden(t,false));
bake('charge-front',320,240,48,t=>garden(t,true));

// Fireflies rush into the paws and the pearl in front of the mouth.
function gather(t,size) {
  const r=size*(.42+.57*ease(t))*(.95+.06*sin(12*t));
  glow(0,0,size,size,deep,.7);
  glow(0,0,r,r,jade);
  for(let i=0;i<3;i++) {
    const a=t*3.8+i*tau/3;
    crescent(0,0,r*.73,r*.73,a,1.94,r*.079,i===0?gold:jade);
    crescent(0,0,r*.52,r*.52,-a,2,r*.04,i===1?gold:jade);
    star(r*.69*cos(a+1),r*.69*sin(a+1),r*.085,ivory);
  }
  for(let i=0;i<26;i++){
    const f=fract(t*1.8+rand(i)),a=rand(i+66)*tau+2.1*f;
    star(size*(1-f)*cos(a),size*(1-f)*sin(a),sin(f*PI)*3,i%2?gold:jade);
  }
  glow(0,0,r*.61,r*.61,pale);
  glow(0,0,r*.34,r*.34,'#ffffff');
  star(0,0,r*(.24+.16*t**4),ivory,1.22);
}
bake('s1-gather',108,108,36,t=>local(54,54,0,1,()=>gather(t,53)));
bake('s3-charge',192,192,48,t=>local(96,96,0,1,()=>gather(t,93)));
function crystal(x,y,w,h,angle,life) {
  local(x,y,angle,life,()=>{
    glow(0,-h*.6,w*2.7,h*.51,jade,.65);
    const body=gradient(0,-h,0,0,[pale,'#36ffb5','#00a575','#003a41']);
    poly([[-w*.64,0],[-w,-h*.64],[w*.24,-h],[w,-h*.69],[w*.56,0]],body,ivory,1.1);
    poly([[-w,-h*.64],[w*.24,-h],[w*.13,-h*.49]],pale);
    poly([[w*.24,-h],[w,-h*.69],[w*.56,0],[w*.13,-h*.49]],'#003f44b2');
    poly([[-w,-h*.64],[w*.13,-h*.49],[-w*.58,-h*.07]],'#037659ac');
    poly([[-w*.87,-h*.46],[w*.16,-h*.3],[w*.92,-h*.53],[w*.16,-h*.36]],gold,ivory,.7);
    poly([[w*.24,-h],[w*.13,-h*.49],[0,-h*.32]],'#ffffff');
    glow(0,-h*.85,w*1.6,h*.25,pale,.75);
    jewel(w*.1,-h*.33,w*.43);
    star(w*.24,-h,w*.48,pale);
  });
}
function flash(x,y,t,r) {
  local(x,y,0,(1-t)**1.6,()=>{
    glow(0,0,r,r,jade);glow(0,0,r*.78,r*.66,pale);
    for(let i=0;i<11;i++) {
      const a=tau*i/11, d=r*(.29+ease(t)*.53);
      local(d*cos(a),d*sin(a),a+PI/2,1,()=>diamond(r*.042,r*.26*(1-t),i%2?gold:pale));
    }
    star(0,0,r*.64,ivory,1.25);
  });
}
bake('s1-paw',166,166,8,t=>flash(83,83,t,78));
bake('hit',104,104,10,t=>flash(52,52,t,48));
bake('s1-front',384,304,24,t=>{
  const x=192,y=224,fade=sat((1-t)*3);
  const open=ease(t*4.2);
  glow(x,y,190,76,'#00e488',fade);
  local(x,y,0,fade,()=>{
    const r=50+128*open;
    ring(0,0,r,r*.38,gold,2);
    ring(0,0,r*.95,r*.36,pale,3*(1-t));
    for(let i=0;i<10;i++)local(0,0,0,1,()=>{
      c.scale(1,.38);c.rotate(i*tau/10);
      poly([[0,0],[r*.52,-12],[r*.58,-3],[r,0],[r*.54,2],[r*.49,-6]],i%2?gold:pale);
    });
  });
  // The crystals chase the paw strike outwards, then sink back into the seal.
  for(let i=0;i<7;i++) {
    const u=t-.022*i;
    if(u<0) continue;
    const v=ease(u*6)*(1-ease((u-.49)*2.2));
    const h=[100,142,187,208,159,119,86][i]*v;
    crystal(92+28*i,y+sin(i*4)*13,12+12*v,h,(i-1)*.13,fade*sat(v*3));
  }
  local(x,y,0,fade,()=>fragments(t,82));
  glow(x,y,176,46,pale,fade);
  glow(x,y-25,147,80,jade,.64*fade);
  star(x,y,42*(1-t)**3,ivory);
});

// Pounce. A continuous target seal is independent of the one-shot landing.
bake('s2-warning',216,112,24,(_,t)=>{
  local(108,56,0,1,()=>{
    c.scale(1,.47);
    glow(0,0,103,103,deep,.66);
    ring(0,0,91,91,'#012e35b0',10);
    ring(0,0,96,96,ivory,2);
    ring(0,0,86,86,jade,3);
    for(let i=0;i<4;i++)local(0,0,i*PI/2+t*PI/2,1,()=>{
      crescent(0,0,73,73,-.73,1.46,4,gold);
      jewel(86,0,14,PI/2);
      poly([[55,-10],[34,0],[55,10],[47,0]],pale);
    });
    star(0,0,13+5*cos(t*tau),jade);
  });
});
bake('s2-trail',320,170,24,t=>{
  for(let i=0;i<6;i++){
    const y=34+i*18+11*sin(i+t*5);
    local(313,y,0,.87,()=>{
      glow(-118,0,163,24,deep);
      feather(0,0,-294+i*9,18*sin(t*5+i),i%2?30:-29,i%4===0?gold:jade,pale);
    });
  }
  for(let i=0;i<52;i++){
    const p=fract(t*1.3+rand(i));
    leaf(300-282*p,83+57*sin(4*p+i),4+rand(i+2)*6,1.3+p*3,sin(p*PI),i%3===0);
  }
});

// The two painted source strips are the original 480 x 360 landing frames
// from 05fd4b1e. Blend at bake time so the two layers stay in registration.
function paintedImpact(strip,t) {
  const frame=7*(1-(1-t)**1.46);
  const i=Math.floor(frame),mix=frame-i,alpha=c.globalAlpha;
  c.save();
  c.globalCompositeOperation='lighter';
  for(const [index,weight] of [[i,1-mix],[i+1,mix]]) {
    if(weight<=0) continue;
    c.globalAlpha=alpha*weight*sat((1-t)*5);
    c.drawImage(strip,index*480,0,480,360,0,0,480,360);
  }
  c.restore();
}

// Fast shards leave the paw print first. The smaller grit falls back later.
// Most of the fragments stay at the sides so the legs remain visible.
function ejecta(t,front) {
  for(let i=0;i<(front?28:54);i++) {
    const n=front?i+84:i;
    const u=sat((t-rand(n)*.06)*(.99+.76*rand(n+52)));
    const side=rand(n+231)>.5?1:-1;
    const x=side*(24+rand(n+11)*50+(1-(1-u)**2)*(47+103*rand(n+14)));
    const h=front?16+47*rand(n+8):44+115*rand(n+8);
    const y=(front?26:-9)+rand(n+27)*24-4*u*(1-u)*h;
    const life=sat(11*u)*sat(4*(1-u));
    const r=(.9+rand(n+1)*3.5)*(1-.48*u);
    local(x,y,side*(.25+rand(n+19)+u*3*rand(n+53)),life,()=>{
      if(i%4===0) {
        const w=1.5*r, l=4*r;
        poly([[0,-l],[w,-r],[.46*w,l],[-w,r]],'#00504a',ivory,.6);
        poly([[0,-l],[w,-r],[0,.8*l]],jade);
        poly([[0,-l],[-w,r],[0,0]],pale);
        star(0,-l,r*.88,ivory);
      } else {
        glow(0,0,r*3,r*5,i%3?gold:jade);
        diamond(r*.49,r*(1+4*(1-u)),i%3?ivory:pale);
      }
    });
  }
}

async function landing() {
  const [land,rim]=await Promise.all(['landing','rim'].map(n=>loadImage(__dirname+'/jadecrest/'+n+'.png')));
  bake('s2-land',480,360,32,t=>{
    const fade=sat(2.2*(1-t));
    // Echo the painted blast past both shoulders, where the actor would
    // otherwise mask the crystal fans. Keep the original footprint centred.
    for(const side of [-1,1]) local(240+side*77,258,0,.74*ease(t*9),()=>{
      c.scale(side*.88,.87);
      c.translate(-240,-258);
      paintedImpact(land,sat((t-.055)*1.07));
    });
    paintedImpact(land,t);
    // Feather the rear plate into the ground light at the original split.
    // The matching front plate is composited above the actor in the game.
    c.save();
    c.globalCompositeOperation='destination-in';
    c.fillStyle=gradient(0,226,0,259,['#ffffff','#ffffff99','#ffffff00']);
    c.fillRect(0,0,480,360);
    c.restore();
    glow(240,253,229,55,'#36ffc3',fade*.69);
    glow(240,256,163,22,ivory,fade*.68);
    local(240,258,0,fade,()=>ejecta(t,false));
  });
  bake('s2-rim',480,360,32,t=>{
    paintedImpact(rim,t);
    local(240,258,0,sat((1-t)*3),()=>{
      glow(0,2,196,44,jade,.32*(1-t));
      glow(0,3,148,19,ivory,.7*(1-t)**2);
      glow(0,-4,117,72,pale,(1-sat(t*3.2))**2);
      ejecta(t,true);
    });
  });
}

// A low pressure front sweeps across the stone and dissolves into two wakes.
bake('s2-ripple',432,184,32,t=>{
  for(let i=0;i<2;i++) {
    const u=(t-.125*i)*1.17;
    if(u<0 || u>=1) continue;
    const r=46+156*(1-(1-u)**2.35);
    local(216,92,0,(1-u)**1.35,()=>{
      c.scale(1,.35);
      ring(0,0,r,r,'#00cc8860',22*(1-u));
      ring(0,0,r,r,i?ivory:pale,3.5*(1-u));
      for(let j=0;j<3;j++){
        const a=j*tau/3+u*1.6+i;
        crescent(0,0,r-5,r-5,a,1.94,7*(1-u),jade);
        crescent(0,0,r+6,r+6,a+.5,1.62,2,gold,ivory);
      }
    });
  }
});

// Roar. Each wave is an open elliptical shell travelling away from the
// muzzle. Light skims its leading edge as the trailing side dissipates.
function pressureWave(u,index) {
  const travel=1-(1-u)**1.45;
  const h=24+174*(1-(1-u)**1.68),w=h*.43;
  const power=sat((1-u)*2.48)*(.96-index*.055);
  const rotation=1.3*u+.98*index;
  local(15+344*travel,51*travel,-.12,power,()=>{
    // Soft refraction inside the ring with a transparent centre.
    local(0,0,0,1,()=>{
      c.scale(w,h);
      const aura=c.createRadialGradient(0,0,0,0,0,1.18);
      for(const [at,color] of [[0,'#007e7900'],[.57,'#009d8014'],[.78,'#00877e68'],[.94,'#42ffbeab'],[1,'#b2ffda89'],[1.18,'#29ffc200']]) {
        aura.addColorStop(at,color);
      }
      c.fillStyle=aura;c.fillRect(-1.18,-1.18,2.36,2.36);
    });
    ring(0,0,w,h,'#aaffdfad',1.8);
    const k=sat(h/104);
    crescent(-2,0,w,h,-1.98,3.96,12*k,'#00d29c');
    crescent(3,0,w,h,-1.67,3.34,4.4*k,jade);
    crescent(-6,0,w*.91,h*.9,-1.6,3.12,2.1*k,gold,ivory);
    for(let i=0;i<3;i++){
      const a=rotation+i*tau/3;
      crescent(0,0,w*.98,h*.98,a,1.84,3.5*k,jade);
      crescent(0,0,w*1.055,h*1.055,a-.47,1.52,1.65*k,gold,ivory);
      const b=a+.74;
      glow(w*cos(b),h*sin(b),13*k,21*k,pale,.85);
    }
  });
}
bake('s3-wave',512,464,48,t=>{
  const fade=sat((1-t)*3);
  local(49,182,0,fade,()=>{
    for(let i=0;i<5;i++){
      const u=(t-i*.11)/.56;
      if(u>=0 && u<1)pressureWave(u,i);
    }
    const pulse=1-sat((t-.41)*3.5);
    glow(12,0,58,55,jade,.9*pulse);
    glow(9,0,33,33,pale,pulse);
  });
});
landing().catch(error=>{console.error(error);process.exitCode=1});
