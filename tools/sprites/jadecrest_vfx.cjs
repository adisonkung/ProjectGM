// node tools/sprites/jadecrest_vfx.cjs  (offline build dependency @napi-rs/canvas 0.1.100)
const { createCanvas } = require('@napi-rs/canvas');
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
function sides(draw) {
  for(const s of [-1,1]) local(0,0,0,1,()=>{c.scale(s,1);draw(s)});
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
function petal(x,y,len,w,a,life,front) {
  local(x,y,a,life,()=>{
    c.beginPath();c.moveTo(0,0);
    c.bezierCurveTo(-w,-len*.35,-w*.52,-len*.59,0,-len);
    c.bezierCurveTo(w*.68,-len*.56,w*.84,-len*.31,0,0);
    paint(gradient(0,0,0,-len,front?['#0ae3d400','#0fffb996','#bcffebcc']:['#008479cc','#19d8b6','#c3ffdf']),ivory,1.6);
    c.beginPath();c.moveTo(0,-len);c.quadraticCurveTo(-w*.1,-len*.52,0,0);c.quadraticCurveTo(-w*.74,-len*.48,0,-len);
    paint('#fffbec70');
    jewel(0,-len*.72,Math.min(11,w*.29));
    star(0,-len,w*.2,ivory);
  });
}
bake('s2-land',448,336,28,t=>{
  const bloom=ease(t*4.1),fade=sat((1-t)*2.45);
  local(224,242,0,fade,()=>{
    glow(0,-26,220,110,deep);
    for(let i=-5;i<=5;i++) {
      const p=ease((t-.014*Math.abs(i))*5);
      if(p===0)continue;
      const a=i*(.145+.13*bloom+.029*t);
      const h=(i%2===0?195:146)*p*(1-.41*t*t);
      petal(i*3,-9,h,52*p,a,1,false);
      glow(h*sin(a),-h*cos(a),25,39,jade,.74);
    }
    glow(0,-8,202,59,pale);
  });
});
bake('s2-rim',448,336,28,t=>{
  const k=ease(t*5),fade=sat(2.3*(1-t));
  local(224,242,0,fade,()=>{
    sides(()=>{
      for(let i=0;i<4;i++) {
        petal(18+i*16,28+26*k,10+k*(122-16*i)*(1-t*.53),k*26,.78+i*.19,.86,true);
      }
    });
    glow(0,26,215,30,'#34ffc6',.9);
    glow(0,15,155,53,ivory,1-k);
    local(0,6,0,.84,()=>{c.scale(1.19,.75);fragments(t,42)});
    for(let i=0;i<28;i++){
      const d=2*rand(i)-1,f=sat(t*(1+.7*rand(i+22)));
      leaf(195*d*ease(f),12-4*f*(1-f)*(45+142*rand(i+16)),10,f*PI*2+i,sin(PI*f),i%3===0);
    }
  });
});
bake('s2-ripple',400,180,24,t=>{
  for(let i=0;i<3;i++){
    const u=(t-i*.09)*1.26;
    if(u<0||u>=1) continue;
    const r=21+172*ease(u);
    local(200,90,0,(1-u)**1.25,()=>{
      c.scale(1,.4);
      ring(0,0,r,r,i===1?ivory:pale,5);
      ring(0,0,r-6,r-6,jade,3);
      for(let j=0;j<8;j++)local(0,0,t+j*PI/4,1,()=>jewel(r-13,0,9,PI/2));
    });
  }
});

// S3. The roaring guardian is drawn from paired halves. Its lower jaw opens
// independently as the sound front passes through the spectral mane.
function tiger(t) {
  const mouth=ease(t*6)*(1-sat((t-.42)*2.2)),ink='#012f37',edge='#6affc8';
  glow(0,0,150,140,deep);
  for(let i=0;i<3;i++) {
    const a=t*3+i*tau/3;
    crescent(0,0,108,103,a,2.06,3,gold,ivory);
    crescent(0,0,117,112,a+.7,1.6,6,jade);
  }
  sides(()=>{
    for(let i=0;i<9;i++){
      const a=-.9+i*.25+.04*sin(i+t*9);
      local(0,0,a,1,()=>{
        const d=123+14*cos(i*3+t*10);
        feather(53,0,d-53,31,37,jade,i%3?jade:ivory);
      });
    }
    c.beginPath();c.moveTo(37,-61);
    c.bezierCurveTo(77,-115,111,-91,74,-28);
    c.closePath();paint(ink,ivory,3);
    poly([[51,-62],[80,-80],[69,-42]],gold);
    poly([[47,-65],[75,-76],[66,-39]],deep);
  });
  // Broad cheek ruffs, dark eye sockets and white-gold brows.
  const top=gradient(0,-90,0,60,[pale,'#2ed8a3','#006465',ink]);
  sides(()=>{
    poly([[0,-86],[51,-70],[75,-39],[78,-19],[105,-31],[84,3],[103,8],[68,27],[74,44],[37,58],[0,77]],top,edge,2);
    poly([[0,-73],[41,-64],[18,-59],[6,-33],[0,-20]],ink);
    poly([[0,-54],[47,-58],[14,-44],[0,-20]],ink);
    poly([[13,-26],[38,-46],[77,-55],[60,-37],[31,-29],[16,-14]],pale);
    poly([[11,-13],[29,-30],[67,-38],[43,-15],[24,-6],[18,6]],ink);
    poly([[19,-17],[52,-29],[35,-14],[24,-13]],gold,ivory,1.4);
    glow(34,-21,28,11,gold,.91);
    poly([[20,-17],[48,-26],[34,-17]],'#ffffff');
    poly([[83,-25],[46,-1],[28,1],[57,-6]],ink);
    poly([[79,-9],[53,16],[27,23],[46,10]],ink);
    poly([[89,9],[49,37],[36,49],[46,25]],pale);
    poly([[13,-10],[15,6],[26,13],[9,18]],ivory);
    star(37,-21,4,ivory);
  });
  sides(()=>{
    poly([[0,-71],[29,-74],[49,-83],[32,-62],[0,-47]],'#035448',gold,1.5);
    poly([[0,-67],[34,-72],[19,-62],[0,-57]],ivory);
    glow(34,-21,40,15,gold,.46);
    glow(50,27,38,28,jade,.48);
  });
  jewel(0,-66,24);
  local(0,17,0,1,()=>{
    c.scale(1,.58+.46*mouth);
    c.beginPath();c.moveTo(-39,3);
    c.bezierCurveTo(-38,98,38,98,39,3);
    c.quadraticCurveTo(0,-28,-39,3);
    paint('#012730',ivory,3.5);
    glow(0,48,27,21,jade,.8);
    sides(()=>{
      poly([[13,64],[24,37],[25,55]],ivory);
      poly([[2,66],[9,56],[12,65]],pale);
    });
  });
  sides(()=>{
    c.beginPath();c.moveTo(0,10);
    c.bezierCurveTo(24,-8,57,6,40,30);
    c.quadraticCurveTo(21,22,0,27);
    paint(gradient(0,4,0,31,[pale,'#58ebbd','#039b84']),pale,1.5);
    poly([[17,26],[33,24],[29,42],[17,56],[21,38]],'#ffffff',gold,1);
    poly([[1,27],[13,27],[8,36]],ivory);
    for(let i=0;i<3;i++)crescent(70,39+i*9,36+i*4,24,3.6,2.2,1.5,ivory);
  });
  poly([[-19,6],[-12,2],[0,5],[12,2],[19,6],[0,22]],ink,ivory,1.5);
  star(0,-66,8,ivory);
}
bake('s3-wave',520,396,36,t=>{
  const power=sat((1-t)*2.75),reach=ease(t*3.4);
  local(64,157,0,power,()=>{
    glow(22,0,82,77,jade,.88);
    glow(20,0,52,42,pale);
    for(let i=0;i<16;i++){
      const d=reach*(225+115*rand(i));
      const y=(i/15-.4)*d*.78;
      feather(0,0,d,y,(i%2?1:-1)*(30+10*sin(i+9*t)),i%4?jade:gold,pale);
    }
    for(let i=0;i<4;i++){
      const f=sat((t-i*.105)*1.51);
      if(!f || f===1)continue;
      const w=22+57*f,h=40+140*ease(f);
      local(24+326*ease(f),49*f,0,(1-f**2),()=>{
        ring(0,0,w,h,'#11efb070',5);
        crescent(0,0,w,h,-1.9,3.8,13,jade);
        crescent(9,0,w,h,-1.75,3.5,3,gold,ivory);
        for(let j=0;j<13;j++){
          const a=rand(j+39)*tau+t*1.8;
          star(w*cos(a),h*sin(a),2+rand(j)*5,ivory);
        }
      });
    }
    for(let i=0;i<68;i++){
      const f=sat((t-.16*rand(i))*1.38);
      leaf(15+410*ease(f),(.5-rand(i+31))*310*f+51*f,4+5*rand(i+21),i+7*f,sin(f*PI),i%2===0);
    }
    const k=ease(t*4.8);
    local(12+196*k+53*t,57*k,0,sat(t*12)*sat((.84-t)*3.6)*.91,()=>{
      const scale=.25+.87*k+.19*t;
      c.scale(scale,scale);
      tiger(t);
    });
    flash(0,0,sat(t*3.5),59);
  });
});
