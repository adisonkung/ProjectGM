// Original Aegis VFX. Run after the legacy actor bake, then npm run sprites:optimize.
// node tools/sprites/aegis_vfx.cjs  (offline build dependency @napi-rs/canvas 0.1.100)
// Names s2/s3 on existing files predate the Judgement / Lance slot swap.
const { createCanvas } = require('@napi-rs/canvas');
const { writeFileSync } = require('node:fs');
const { sin, cos, PI, pow } = Math;
const tau = 2 * PI;
const sat = x => Math.min(1, Math.max(0, x));
const ease = x => 1 - (1 - sat(x)) ** 3;
const fract = x => x - Math.floor(x);
const rand = i => fract(sin(i * 161.87 + 1.37) * 27841.33);
const gold = '#ffb331', ivory = '#fff4b4', blue = '#1472ff', cyan = '#37efff', ice = '#deffff';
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
  writeFileSync('public/sprites/fx-aegis-' + name + '.png', atlas.toBuffer('image/png'));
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
    diamond(.33, .74, '#033465', '#ffd97a', .06);
    poly([[0,-.64],[.26,0],[0,.62],[0,0]], '#15adfc');
    poly([[-.26,0],[0,-.64],[0,0],[0,.62]], cyan);
    diamond(.11,.49,ice);
  });
}
// Elliptical floor inlay. The four spokes echo the guardian's chest insignia.
function seal(x, y, radius, phase, warm, opacity = 1) {
  const tint = warm ? gold : cyan, light = warm ? ivory : ice;
  local(x,y,0,opacity,() => {
    c.scale(radius/100,radius/315);
    glow(0,0,118,118,warm ? '#ff630b' : blue,.74);
    ring(0,0,95,95,tint+'85',8);
    ring(0,0,98,98,light,1.7);
    ring(0,0,87,87,gold,1.1);
    ring(0,0,68,68,tint,2);
    for (let i=0; i<48; i++) {
      const a = tau*i/48 + phase;
      local(0,0,a,1,() => {
        if (i%6 === 0) {
          poly([[-9,84],[0,59],[9,84],[0,98]],'#642a3070',ivory,1.5);
          local(0,81,0,1,()=>diamond(3,11,light));
          ring(0,0,75,75,light,2,-1.42,-.94);
        } else { c.fillStyle = i%2 ? tint : ivory; c.fillRect(-1,89,2,i%2 ? 4 : 6); }
      });
    }
    for (let i=0; i<4; i++) {
      local(0,0,-phase+PI*i/2,.94,() => {
        poly([[0,66],[11,15],[34,0],[8,8]],light);
        poly([[0,66],[-11,15],[-34,0],[-8,8]],tint);
      });
    }
  });
}
function motes(x, y, w, h, phase, count, tint) {
  for (let i=0; i<count; i++) {
    const f=fract(rand(i)+phase), a=rand(i+111)*tau;
    const px=x+w*(.86*cos(a)+.085*sin(f*5+a)), py=y+sin(a)*w*.2-f*h*(.5+.5*rand(i+91));
    star(px,py,(1+rand(i+22)*3.5)*sin(f*PI),i%3 ? tint : gold,2.2);
  }
}

// S1. Lift a luminous mosaic up from the footing. The centre stays clear for the actor.
function guard(phase, rise, casting) {
  const a=tau*phase, pulse=.5+.5*cos(a);
  const rx=131, ry=195, y=217;
  const opacity=casting ? ease(phase*5)*.88 : 1;
  local(170,0,0,opacity,()=>{
    // A quarter-turn aligns both the eight inlays and the four-pointed centre at wrap.
    seal(0,y,rx*(.95+.05*rise),a/4,false,casting ? 1 : .48);
    motes(0,y,137,190,phase,56,cyan);
    if (casting) {
      for(let i=0;i<9;i++) {
        const theta=tau*i/9+phase*.7, x=cos(theta)*118, foot=y+sin(theta)*37;
        const h=rise*(90+55*sin(theta*2+1))*(1-.53*phase**6);
        glow(x,foot-h/2,12,h*.76,blue,.55);
        glow(x,foot-h/2,2,h*.66,cyan,.95);
        jewel(x,foot-h,5+rise*6);
        star(x,foot-h,5+3*sin(theta+a),cyan);
      }
      return;
    }
    c.save();
    c.beginPath();
    c.ellipse(0,y,rx,ry,0,PI,tau);
    c.ellipse(0,y,rx,39,0,0,PI);
    c.closePath();
    c.clip();
    c.save();
    c.translate(0,y);c.scale(rx,ry);
    const shell=c.createRadialGradient(0,0,0,0,0,1);
    for(const [at,color] of [[0,'#1039901a'],[.58,'#147ee527'],[.86,'#146fdd55'],[.97,'#189cff9a'],[1,'#8dffffed']]) shell.addColorStop(at,color);
    c.fillStyle=shell;c.fillRect(-1,-1,2,2); c.restore();
    for(let i=-6;i<=6;i++) for(let j=0;j<10;j++){
      const x=i*22.5, v=16+j*26+(i%2 ? 13 : 0);
      const edge=Math.hypot(x/rx,(y-v)/ry);
      const wave=pow(.5+.5*cos(a-v*.033+x*.019),7);
      local(x,v,0,sat((edge-.32)*1.25)*(.16+.59*wave),()=>{
        poly(Array.from({length:6},(_,k)=>[15*cos(k*PI/3),15*sin(k*PI/3)]),wave>.5?'#67edff60':null,ice,.9);
      });
    }
    glow(0,y-ry,175,18,cyan,.32);
    c.restore();
    ring(0,y,rx,ry,cyan,2,PI,tau);
    ring(0,y,rx-3,ry-4,ice,.85,PI,tau);
    ring(0,y,rx,39,cyan,2.4,0,PI);
    ring(0,y,rx,43,ivory,1,0,PI);
    for(const side of [-1,1]){
      local(0,y,0,1,()=>{
        c.scale(side,1);
        for(const [from,to] of [[.08,.61],[.67,1.35]]){
          ring(0,0,134,199,gold,2.4,-to,-from);
          ring(0,0,135,200,ivory,1,-to,-from);
        }
        for(const t of [.06,.64,1.38]) jewel(134*cos(t),-199*sin(t),8,-t);
        const angle=.79+.71*sin(a+side*.65);
        star(rx*cos(angle),-ry*sin(angle),6+3*pulse,cyan);
      });
    }
    // A small crown above the helm, and matching keystone on the lower lip.
    for(const [v,s] of [[20,13],[255,15]]){
      glow(0,v,40,17,cyan,.68);
      for(const side of [-1,1]) local(0,v,0,1,()=>{
        c.scale(side,1);
        poly([[4,-4],[35,-2],[16,1],[7,7]],gold,ivory,.8);
        poly([[8,2],[22,3],[6,10]],'#2aa9f5',ice,.65);
      });
      jewel(0,v,s);star(0,v,3+2*pulse,ice);
    }
  });
}
bake('s1-prayer',340,280,60,t=>guard(t,ease(t),true));
bake('barrier-in',340,280,14,t=>{
  const rise=t*(2-t);
  guard((t-1)*.35/2.56,rise,false);
  // A curved front with a soft outer fringe rises from the seal. By the
  // final frame its radius clears the crown and matches the first loop pose.
  if(t===1) return;
  const radius=4+326*rise;
  const front=c.createRadialGradient(170,232,0,170,232,radius);
  front.addColorStop(0,ice);
  front.addColorStop(.76,ice);
  front.addColorStop(1,ice+'00');
  c.globalCompositeOperation='destination-in';
  c.fillStyle=front;
  c.fillRect(0,0,340,280);
  c.globalCompositeOperation='source-atop';
  ring(170,232,radius*.8,radius*.8,cyan+'a0',15);
  ring(170,232,radius*.8,radius*.8,ice,3);
  c.globalCompositeOperation='destination-over';
  local(0,0,0,(1-rise)**2,()=>guard(1,1,true));
});
bake('barrier-loop',340,280,64,(_,phase)=>guard(phase,1,false));

// A curved, tapered sheet of light with a fine, hot leading edge.
function feather(x, y, length, bow, thickness, color, highlight) {
  const grad = gradient(x,y,x+length,y+bow,[color+'00',color+'9b',highlight,color+'29']);
  c.beginPath(); c.moveTo(x,y);
  c.bezierCurveTo(x+length*.34,y+thickness,x+length*.76,y+bow*.38+thickness,x+length,y+bow);
  c.bezierCurveTo(x+length*.76,y+bow*.52,x+length*.34,y,x,y);
  paint(grad,grad,.8);
}
function corona(x, y, r, angle, warm) {
  const color=warm?gold:cyan, light=warm?ivory:ice;
  local(x,y,angle,1,()=>{
    for(let i=0;i<6;i++) local(0,0,i*tau/6,1,()=>{
      feather(0,0,r*.72,r*.55,r*.25,color,light);
      feather(0,0,r*.64,r*.26,r*.14, i%2 ? gold : color,light);
      ring(0,0,r*.69,r*.69,ivory,1,.36,.96);
      jewel(.74*r,0,r*.108,PI/2);
    });
    glow(0,0,.64*r,.64*r,color,.85);
    star(0,0,r*.48,light);
  });
}
bake('s3-ground-charge',320,240,54,t=>{
  const k=ease(t*3);
  c.globalAlpha=k;
  const radius=87+46*k-29*t**6;
  glow(160,153,158,72,'#ff8d0a',.58);
  for(let i=0;i<16;i++){
    const a=tau*i/16+.52*t, x=160+cos(a)*radius*.89, y=153+sin(a)*radius*.28;
    const h=(.33+.67*t)*(70+60*rand(i));
    glow(x,y-h*.4,16,h*.73,gold,.52);
    glow(x,y-h*.4,1.7,h*.64,ivory,.9);
    star(x,y-h*.72,2+3*sin(PI*fract(i*.72+t)),gold,2.1);
  }
  seal(160,153,radius,1.24*t,true);
  motes(160,153,radius,137,t,64,gold);
  for(let i=0;i<4;i++) {
    const a=tau*i/4+.5*t;
    const x=160+radius*cos(a), y=153+radius*.32*sin(a);
    jewel(x,y,9+4*t);
    star(x,y,4+2*sin(t*14),gold);
  }
  glow(160,153,144,28,ivory,t**4);
});
bake('s3-tip-charge',176,176,54,t=>{
  const r=25+48*ease(t)*(.92-.17*cos(t*11));
  glow(88,88,86,86,'#ff7609',.84);
  corona(88,88,r,t*2.9,true);
  star(88,88,37*t*t,ivory,1.83);
  for(let i=0;i<18;i++){
    const u=fract(t*1.5+rand(i)), a=rand(i+9)*tau+t*.56;
    star(88+73*u*cos(a),88+73*u*sin(a),3*sin(PI*u),gold);
  }
});
// S2 erupts at the authored point of contact. Tall fluted shards collapse into
// the base while the shock front and ballistic fragments continue outwards.
bake('s3-slam',420,280,26,t=>{
  const x=210, y=280*.76, open=ease(t*4.5), fade=sat((1-t)*1.6);
  c.globalAlpha=fade;
  glow(x,y,205,70,'#ff6c0b',.92);
  seal(x,y,69+103*ease(t*1.85),.5*t,true,fade);
  for(let i=-4;i<=4;i++){
    const f=t-.021*Math.abs(i), u=sat(f/.78);
    if(f<0) continue;
    const h=(i===0 ? 197 : 175-22*Math.abs(i))*(.17+.83*ease(u*6))*(1-u**1.8);
    const w=(i===0 ? 19 : 12)*(1-u);
    local(x+i*(19+16*open),y+6*sin(i*4),i*.118,1-u,()=>{
      glow(0,-h*.4,42,h*.75,'#ff830d',.98);
      glow(0,-h*.44,19,h*.76,gold);
      const fill=gradient(0,-h,0,0,['#ffce3f00',gold,ivory,'#ffffff']);
      poly([[0,-h],[-w,-h*.64],[-w*.35,0],[w*.35,0],[w,-h*.64]],fill);
      poly([[0,-h],[-w*.5,-h*.67],[0,-h*.35],[w*.5,-h*.67]],'#ffd244',ivory,1.5);
      poly([[-w*.27,0],[0,-h],[w*.4,-h*.64],[w*.1,0]],ice);
      star(0,-h*.67,w*.75,gold);
    });
  }
  for(const side of [-1,1]) local(x,y,0,1,()=>{
    c.scale(side,1);
    for(let i=0;i<5;i++){
      const h=-(35+24*i)*(1-t);
      feather(0,0,(194-i*15)*open,h,23*(1-t),i%2 ? cyan : gold,ivory);
    }
  });
  for(let i=0;i<72;i++){
    const d=rand(i+22)*2-1, f=sat(t*(1.05+.5*rand(i+1)));
    const px=x+d*189*ease(f), py=y-4*f*(1-f)*(34+rand(i)*149)+rand(i+11)*22;
    local(px,py,d*PI*f,1-f*f,()=>{
      const r=(2+rand(i+12)*7)*(1-.54*f);
      if(i%3) diamond(r*.4,r,i%4?ivory:cyan,gold,.65);
      else star(0,0,r,gold);
    });
  }
  glow(x,y,202,13,ivory,1-t);
  glow(x,y,86,77,ivory,1-t);
  star(x,y,(1-t)**3*57,ice,1.9);
});

// Impact accents. The core peaks immediately, then small gems disperse.
function impact(t, warm) {
  const color=warm?gold:cyan;
  c.globalAlpha=1-t;
  glow(80,64,74,62,warm?'#ff6c0f':blue);
  ring(80,64,52*ease(t),52*ease(t),color,2.5*(1-t));
  for(let i=0;i<15;i++){
    const a=tau*rand(i), r=12+ease(t)*(25+rand(i+11)*28);
    local(80+r*cos(a),64+r*sin(a),a+PI/2,1,()=>diamond(1.6,9*(1-t),i%2?ivory:color));
  }
  star(80,64,44*(1-t),color,1.2);
}
bake('impact',160,128,12,t=>impact(t,false));
bake('judgement-hit',160,128,12,t=>impact(t,true));
bake('barrier-hit',160,128,12,t=>{
  impact(t,false);
  local(80,64,PI/6,1-t,()=>{
    const r=55*ease(t);
    poly(Array.from({length:6},(_,i)=>[r*cos(i*PI/3),r*sin(i*PI/3)]),'#48dbff36',ivory,2);
  });
});

// S3. A royal astrolabe behind the armour opens while the guardian aims.
// Only the smaller forward charge is tied to the spear after it lowers.
bake('s3-astrolabe',256,256,60,t=>{
  const u=ease(t*3);
  c.globalAlpha=u*(1-t**6);
  c.translate(128,128);
  c.scale(.48+.52*u,.48+.52*u);
  glow(0,0,128,128,blue,.74);
  for(let i=0;i<12;i++){
    local(0,0,i*PI/6+.59*t,1,()=>{
      ring(0,0,96,96,cyan,2,.02,.49);
      ring(0,0,99,99,ivory,.75,.02,.49);
      poly([[73,-14],[107,0],[73,14],[87,0]],'#1b75cbbc',gold,1);
      jewel(101,0,i%3 ? 8 : 17,PI/2);
      star(102,0,3+3*sin(t*9+i),cyan);
    });
    local(0,0,i*PI/6-.86*t,1,()=>{
      ring(0,0,79,79,ice,1,.06,.49);
      for(let j=0;j<4;j++) local(0,0,.11*j,.9,()=>{ c.fillStyle=cyan; c.fillRect(68,-.7,j===0?14:7,1.4); });
    });
  }
});
bake('s2-charge',224,224,56,t=>{
  const r=28+55*ease(t*1.15)-18*t**7;
  c.globalAlpha=ease(t*6);
  glow(112,112,112,112,blue);
  glow(112,112,r,r,cyan,.8);
  corona(112,112,r,3.7*t,false);
  for(let i=0;i<40;i++){
    const f=fract(rand(i)+1.42*t), a=rand(i+5)*tau+t;
    const d=(1-f)*99;
    local(112+cos(a)*d,112+sin(a)*d,a,sin(f*PI),()=>{
      diamond(4+12*f,1.35,i%4 ? ice : ivory);
    });
  }
  star(112,112,26+32*t**4,ice);
  glow(112,112,107,6,ice,t);
});
bake('beam-muzzle',320,320,32,(_,phase)=>{
  const p=tau*phase, pulse=.5+.5*cos(p);
  c.translate(160,160);
  glow(0,0,137,153,blue,.97);
  for(const side of [-1,1]) local(0,0,0,1,()=>{
    c.scale(1,side);
    for(let i=0;i<5;i++){
      const s=i/4, x=-131+94*s, y=-53-78*s+5*cos(p+i*.45);
      const g=gradient(0,0,x,y,['#f9ffff',i%2?cyan:'#3082fb','#dffbff']);
      c.beginPath();c.moveTo(0,-15);
      c.quadraticCurveTo(x*.55,-68,x,y);
      c.quadraticCurveTo(x*.83,y+41,-6,4);
      paint(g,ivory,1.45);
      c.beginPath();c.moveTo(-8,-10);c.quadraticCurveTo(x*.74,y+42,x,y);
      paint(null,ice,1.9);
    }
  });
  for(let i=0;i<2;i++){
    const r=96+12*i+2*pulse;
    ring(0,0,r*.38,r,i?ivory:cyan,i?2.4:5);
    for(let j=0;j<8;j++){
      const a=(j+phase*(i?1:-1))*PI/4;
      const x=r*.38*cos(a), y=r*sin(a);
      if(i) jewel(x,y,9,Math.atan2(.38*sin(a),cos(a))+PI/2);
      else star(x,y,5,cyan);
    }
  }
  glow(0,0,92,108,cyan);
  star(0,0,61+8*pulse,ice,1.78);
  glow(33,0,121,15,ice);
});
// Authored facing right. The renderer stretches only this stream to the board
// edge, never the lens or feathers. All phase multipliers wrap at one cycle.
bake('beam',480,216,32,(_,phase)=>{
  const p=tau*phase;
  c.translate(0,108);
  const core=gradient(0,-90,0,90,['#1026f900','#1259ff56','#0e8cffba','#2adefff6',ice,
    '#2adefff6','#0e8cffba','#1259ff56','#1026f900']);
  c.fillStyle=core;c.fillRect(0,-90,480,180);
  for(const sign of [-1,1]) local(0,0,0,1,()=>{
    c.scale(1,sign);
    for(let i=0;i<7;i++){
      const edge=[], inner=[];
      for(let x=0;x<=480;x+=3){
        const a=x*(.009+.001*i)-p+i*1.78;
        const d=1-Math.exp(-x/108);
        const y=(9+i*5.3+d*(i*3.7+9*sin(a)+2*sin(2*a+.42)))*(1-.38*Math.exp(-x/58));
        const w=(.6+.4*cos(a+.55))*(i===6 ? 4 : 18);
        edge.push([x,y]); inner.push([x,y-w]);
      }
      const gilded=i===6;
      poly(edge.concat(inner.reverse()),gilded?'#ffc340cf':'#52faff4b');
      c.beginPath();for(const [x,y] of edge)c.lineTo(x,y);
      if(gilded || i===2) paint(null,gilded?ivory:ice,gilded?1.35:.9);
    }
    for(let i=0;i<56;i++){
      const f=fract(rand(i+9)+phase*(i%2?1:2)), x=f*590-55;
      const y=(14+rand(i+1)*69)*(.43+.57*ease(f*3))+sin(p+i)*6;
      local(x,y,0,sin(f*PI),()=>{
        const w=rand(i+24)*40+7;
        diamond(w,rand(i+77)*1.7+.4,i%3 ? ice : gold);
        if(i%6===0) star(0,0,4,gold);
      });
    }
  });
  const d=11+2*cos(p);
  c.fillStyle=gradient(0,-d*2,0,d*2,['#80faff00',ice,'#ffffff',ice,'#80faff00']);
  c.fillRect(0,-d*2,480,d*4);
  c.globalCompositeOperation='destination-in';
  c.fillStyle=gradient(0,0,30,0,['#ffffff00','#ffffff']);
  c.fillRect(0,-108,480,216);
});

// S2. The near column erupts on contact, followed by the centre and far
// columns one frame apart. The strip mirrors with the attacker's facing.
function judgementPillar(i, age) {
  const rise = ease(age/145), collapse = sat((age-275)/390);
  const h = (i ? 293 : 380) * (.14+.86*rise) * (1-.93*collapse**2);
  const w = (i ? 32 : 42) * (1+.35*(1-rise)) * (1-.84*collapse);
  const life = 1-collapse**1.6;
  local(i*97,0,0,life,()=>{
    glow(0,-h*.46,76,h*.6,'#ff6400',.92);
    glow(0,-h*.45,w*1.6,h*.58,gold);
    const rim = gradient(0,0,0,-h,['#fffbcd','#ff9900cc','#ffca49c0','#fff09400']);
    const core = gradient(0,0,0,-h,['#ffffff','#fffdeb','#fff9af','#fff6cc50']);
    // Flaring feet and vaulted capitals frame the much brighter shaft.
    for (const sign of [-1,1]) local(0,0,0,1,()=>{
      c.scale(sign,1);
      c.beginPath();
      c.moveTo(0,0);
      c.lineTo(57,0);
      c.bezierCurveTo(w*.55,-h*.13,w,-h*.61,w*1.28,-h*.9);
      c.lineTo(0,-h);
      c.closePath();
      paint(rim);
      c.beginPath();
      c.moveTo(w*.8,0);
      c.quadraticCurveTo(w*.38,-h*.76,w*1.18,-h*.9);
      c.quadraticCurveTo(w*.64,-h*.87,0,-h);
      paint(null,ivory,1.7);
      poly([[0,0],[w*.76,0],[w*.4,-h*.36],[w*.3,-h*.83],[0,-h]],core);
      local(0,-h*.83,0,rise,()=>{
        feather(0,0,w*1.3,-h*.13,w*.38,gold,ivory);
      });
    });
    glow(0,-h*.4,w*.65,h*.56,'#ffffff',.94);
    glow(0,-h*.91,62,32,gold);
    local(0,-h*.91,0,rise,()=>{
      ring(0,0,w*1.32,w*.27,ivory,1.8);
      jewel(0,0,w*.62);
      star(0,-w*.73,w*.54,ivory,1.8);
    });
    motes(0,0,48,h,age/650,36,gold);
    glow(0,-18,76,66,'#ffab12');
    star(0,-5,44*(1-collapse),ivory);
  });
}

// Lift fractured stone into the light, with faster sparks trailing the blast.
function judgementDebris(t) {
  for (let i=0;i<102;i++) {
    const rock=i%4===0, side=rand(i+128)>.5 ? 1 : -1;
    const f=sat((t-.085*rand(i+17))*(1.08+.68*rand(i+9)));
    const x=(rand(i+14)-.5)*147 + side*ease(f)*(24+73*rand(i+42));
    const y=rand(i+51)*54 - 4*f*(1-f)*(54+rand(i+72)*(rock ? 138 : 264));
    const r=(rock ? 5+rand(i+45)*9 : 1+rand(i+15)*3)*(1-.48*f);
    local(x,y,side*(i+f*7),sat(20*f)*sat(4-4*f),()=>{
      if (rock) {
        poly([[-r,-r*.4],[0,-r],[r,-r*.25],[r*.67,r*.67],[-r*.42,r]],'#563229',gold,1.2);
        poly([[-r,-r*.4],[0,-r],[r,-r*.25],[0,-r*.07]],ivory);
        poly([[0,-r*.07],[r,-r*.25],[r*.67,r*.67],[-r*.42,r]],'#211f37');
      } else {
        glow(0,0,r*3,r*6,gold);
        diamond(r*.64,r*(1+4*(1-f)),ivory);
      }
    });
  }
}

bake('judgement-gate',360,520,26,t=>{
  const ms=t*750, blast=ease(ms/210), fade=sat((1-t)*3.5);
  local(180,430,0,fade,()=>{
    const radius=56+105*blast;
    glow(0,-14,180,93,'#ff6700');
    local(0,0,0,1,()=>{
      c.scale(1,1.55);
      seal(0,0,radius,.45*t,true,.94);
    });
    for(const i of [-1,0,1]) {
      const age=ms-(i+1)*30;
      if(age>=0) judgementPillar(i,age);
    }
    // Immediate white-hot contact flattens into a travelling pressure ring.
    const flash=(1-sat(ms/230))**2;
    glow(0,-26,179,116,'#ffbf33',.44+flash);
    glow(0,-8,175,65,'#ffffff',flash);
    local(0,0,0,1-sat(ms/270),()=>{
      for(let i=0;i<26;i++) {
        const x=(rand(i+51)-.5)*178;
        const dx=(x<0 ? -1 : 1)*(29+52*rand(i+11))*(.3+.7*blast);
        const h=(65+91*rand(i+22))*(.23+.77*blast);
        feather(x,0,dx,-h,14+18*rand(i),gold,ivory);
      }
      glow(0,-18,144,48,ivory);
    });
    glow(0,-7,179,14,ivory,1-t);
    local(0,0,0,1-sat(ms/365),()=>{
      ring(0,0,radius+8,radius*.42,ivory,3+11*(1-blast));
      ring(0,0,radius,radius*.39,gold,2);
    });
    judgementDebris(t);
  });
});
