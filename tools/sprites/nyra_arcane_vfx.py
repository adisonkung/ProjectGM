"""Nyra arcane revision: ImageGen stone plates + deterministic animated rune/smoke layers.
Run python3 tools/sprites/nyra_arcane_vfx.py, then npm run sprites:optimize.
Original hero and approved S2 circle remain untouched. All frames use straight RGBA.
"""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFilter
import math, random, json
ROOT=Path(__file__).resolve().parents[2]
SRC=ROOT/'assets/generated/nyra-arcane'
OUT=ROOT/'public/sprites'
TAU=math.tau

def blank(w,h): return Image.new('RGBA',(w,h))
def trim(im):
    box=im.getchannel('A').point(lambda a:255 if a>12 else 0).getbbox()
    return im.crop(box)
def sized(im,h): return im.resize((round(im.width*h/im.height),round(h)),Image.Resampling.LANCZOS)
def alpha(im,a):
    im=im.copy();im.putalpha(im.getchannel('A').point(lambda x:round(x*max(0,min(1,a)))));return im
def place(dst,im,x,tip): dst.alpha_composite(im,(round(x-im.width/2),round(tip-im.height)))
def glow_layer(im,r=3):
    glow=im.filter(ImageFilter.GaussianBlur(r));glow.alpha_composite(im);return glow
def strip(name,frames,pivot):
    w,h=frames[0].size;sheet=blank(w*len(frames),h)
    for i,f in enumerate(frames): sheet.alpha_composite(f,(i*w,0))
    sheet.save(OUT/f'fx-nyra-{name}.png',optimize=True)
    manifest[name]={'frames':len(frames),'width':w,'height':h,'pivot':pivot}

def ellipse(draw,x,y,rx,ry,fill=None,outline=None,width=1): draw.ellipse((x-rx,y-ry,x+rx,y+ry),fill,outline,width)
def burst(im,x,y,t,seed=9,radius=100):
    rng=random.Random(seed);d=ImageDraw.Draw(im)
    for j in range(30):
        a=rng.uniform(0,TAU);v=rng.uniform(.3,1);r=radius*t*v
        px=x+math.cos(a)*r;py=y+math.sin(a)*r*.24-34*math.sin(t*math.pi)*v
        s=(1-t)*rng.uniform(2,6);c=(175,99,249,round(230*(1-t)))
        d.polygon([(px-s,py),(px,py-s*2),(px+s,py),(px,py+s)],fill=c)

plate=Image.open(SRC/'eruption-stones.png').convert('RGBA')
stones=[trim(plate.crop((i*724,0,(i+1)*724,724))) for i in range(3)]
sky=trim(Image.open(SRC/'sky-monolith.png').convert('RGBA'));giant=sized(sky,300)
giant=giant.resize((round(giant.width*1.4),giant.height),Image.Resampling.LANCZOS)
manifest={}
# Seven stones, three silhouettes and deliberately uneven bases/heights; staggered rise then fragmentation.
frames=[]
layout=[(125,237,124,0),(248,238,140,2),(192,255,172,1),(80,260,101,2),(306,266,112,0),(156,281,90,0),(238,280,95,2)]
for i in range(18):
    f=blank(384,320);d=ImageDraw.Draw(f)
    for j,(x,y,h,k) in enumerate(layout):
        rise=max(0,min(1,(i-j%3*.45)/3));rise=1-(1-rise)**3
        fade=max(0,min(1,(17-i)/5))
        ellipse(d,x,y,26*rise,7*rise,fill=(77,25,118,round(160*fade)))
        if rise>0:
            rock=sized(stones[k],max(1,h*rise));place(f,alpha(rock,fade),x,y)
        if i>=11:burst(f,x,y,(i-10)/8,seed=j,radius=44)
    frames.append(f)
strip('s2-stones',frames,[192,250])
# Three complete charge loops (.35→2.595 s), then renderer fade. Half-open frames avoid a duplicated seam.
circles=[];backs=[];fronts=[]
for i in range(16):
    phase=TAU*i/16
    c=blank(256,128);d=ImageDraw.Draw(c)
    ellipse(d,128,68,112,38,fill=(28,8,49,55),outline=(90,34,148,180),width=4)
    for rx,ry,col in [(106,35,(176,96,251,215)),(89,29,(117,50,192,205)),(68,22,(200,137,255,160))]:
        ellipse(d,128,68,rx,ry,outline=col,width=2)
    pts=[]
    for k in range(12):
        a=k*TAU/12+phase;xx=128+99*math.cos(a);yy=68+33*math.sin(a)
        d.line([(xx-3*math.sin(a),yy+3*math.cos(a)),(xx+3*math.sin(a),yy-3*math.cos(a))],fill=(226,180,255,230),width=2)
        if k%2==0:pts.append((128+62*math.cos(a),68+20*math.sin(a)))
    d.line(pts+[pts[0]],fill=(164,88,234,145),width=1)
    circles.append(glow_layer(c,2))
    layers=[blank(200,240),blank(200,240)]
    # Broad shadow-violet wisps connect the motes into a readable ascending vortex.
    # The middle remains translucent, with the back/front split following orbit depth.
    for strand in range(2):
        ribbons=[blank(200,240),blank(200,240)]
        for step in range(38):
            q=step/37;a=phase+q*TAU*.9+strand*math.pi
            xx=100+math.cos(a)*(47-8*q)+math.sin(q*19+phase)*2
            yy=210-139*q;env=math.sin(math.pi*q)**.65
            depth=1 if math.sin(a)>0 else 0
            rd=ImageDraw.Draw(ribbons[depth]);r=(9+2*math.sin(q*13+phase))*env
            ellipse(rd,xx,yy,r,r*.72,fill=(53,17,80,round((110 if depth else 155)*env)))
            ellipse(rd,xx-2,yy-2,r*.45,r*.4,fill=(124,53,173,round(56*env)))
        for depth in range(2):layers[depth].alpha_composite(ribbons[depth].filter(ImageFilter.GaussianBlur(2)))
    # Tapered asymmetric wisps: each packet circles while rising, divided by depth around the silhouette.
    for j in range(14):
        q=(i/16+j/14)%1;a=q*TAU*1.35+j*2.4
        x=100+math.cos(a)*(45-9*q);y=210-139*q
        env=math.sin(math.pi*q)**.7
        depth=1 if math.sin(a)>0 else 0
        smoke=blank(200,240);sd=ImageDraw.Draw(smoke)
        for z in range(6):
            r=(11-z*.9)*(1-.25*q);xx=x+math.sin(a-z*.28)*z*1.1;yy=y+z*3
            ellipse(sd,xx,yy,r,r*.63,fill=(53+z*5,16+z*2,78+z*8,round((120-z*7)*env)))
        smoke=smoke.filter(ImageFilter.GaussianBlur(2));layers[depth].alpha_composite(smoke)
        ld=ImageDraw.Draw(layers[depth]);ld.ellipse((x-1,y-2,x+1,y+2),fill=(192,117,255,round(200*env)))
        ld.arc((x-7,y-4,x+8,y+9),190,285,fill=(130,63,193,round(100*env)),width=1)
    backs.append(layers[0]);fronts.append(layers[1])
strip('ult-circle',circles,[128,68]);strip('ult-aura-back',backs,[100,210]);strip('ult-aura-front',fronts,[100,210])
# Larger, higher hovering stone. Landing remains exactly at STRIKE_START + 13*35ms.
frames=[]
for i in range(13):
    f=blank(320,720);visible=min(1,(i+1)/5)
    drop=max(0,(i-8)/4)**2;tip=430+250*drop
    place(f,alpha(giant,visible),160,tip)
    if i>=9:
        trail=blank(320,720);d=ImageDraw.Draw(trail)
        for j in range(9):
            xx=160+(j-4)*9;d.line((xx,tip-325-j%3*12,xx,tip-120),fill=(140,65,207,65),width=2)
        trail.alpha_composite(f);f=trail
    frames.append(f)
strip('ult-monolith',frames,[160,680])
# Matching silhouette breaks into real stone fragments; no snap back to the old tiny crystal.
frames=[]
for i in range(22):
    f=blank(384,480);t=i/21
    if i<4:place(f,alpha(giant,1-i/4),192,420)
    else:
        rng=random.Random(42)
        for k in range(18):
            # Alpha-masked horizontal/vertical sections keep the generated rock texture.
            col=k%3;row=k//3;crop=giant.crop((col*giant.width//3,row*giant.height//6,(col+1)*giant.width//3,(row+1)*giant.height//6))
            a=(t-.14)/.86;xx=192+(col-1)*giant.width/3+rng.uniform(-125,125)*a;yy=420-giant.height+row*giant.height/6-rng.uniform(20,95)*math.sin(a*math.pi)+a*a*100
            f.alpha_composite(alpha(crop.rotate(rng.uniform(-95,95)*a,Image.Resampling.BICUBIC,expand=True),1-a),(round(xx-crop.width/2),round(yy)))
    d=ImageDraw.Draw(f);r=25+148*math.sqrt(t)
    for off in [0,9]:ellipse(d,192,420,r-off,(r-off)*.22,outline=(183,111,255,round(210*(1-t))),width=max(1,round(6*(1-t))))
    smoke=blank(384,480);sd=ImageDraw.Draw(smoke)
    for k in range(12):
        a=k*TAU/12;xx=192+math.cos(a)*r*.74;yy=415+math.sin(a)*r*.16-20*t
        ellipse(sd,xx,yy,24+14*t,13+10*t,fill=(57,23,82,round(95*(1-t))))
    f.alpha_composite(smoke.filter(ImageFilter.GaussianBlur(6)));burst(f,192,415,t,radius=165)
    if i<4:
        flash=blank(384,480);fd=ImageDraw.Draw(flash);ellipse(fd,192,416,60-i*8,26-i*3,fill=(220,167,255,175-i*40));f.alpha_composite(flash.filter(ImageFilter.GaussianBlur(7)))
    frames.append(f)
strip('ult-shatter',frames,[192,420])
(SRC/'manifest.json').write_text(json.dumps({'source':'ImageGen transparent plates; deterministic Pillow assembly','sheets':manifest},indent=2)+'\n')
print('Generated',len(manifest),'Nyra strips')
