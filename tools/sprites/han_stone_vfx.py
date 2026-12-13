"""Han: orbiting stone buff + ImageGen spirit-mountain manifestation.
Run python3 tools/sprites/han_stone_vfx.py, then npm run sprites:optimize.
Original character/source art is never changed. All clocks are runtime game clocks.
"""
from pathlib import Path
from math import cos, sin, pi
import random
import json
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance

ROOT=Path(__file__).resolve().parents[2]
OUT=ROOT/'public/sprites'
REVIEW=ROOT/'docs/reviews/han-stone-vfx'
SOURCE=ROOT/'assets/generated/han-stone/spirit-mountain.png'
STONE_SIZE=(220,240)
STONE_PIVOT=(110,208)
MOUNTAIN_SIZE=(384,384)
MOUNTAIN_PIVOT=(192,300)


def fade(im,a):
    f=im.copy();f.putalpha(im.getchannel('A').point(lambda v:round(v*max(0,min(1,a)))));return f


def rock(seed):
    rng=random.Random(seed)
    im=Image.new('RGBA',(64,64));d=ImageDraw.Draw(im)
    pts=[(10,24),(21,8),(44,12),(57,29),(48,52),(24,57),(8,42)]
    d.polygon(pts,fill=(77,66,54,255))
    d.polygon([(10,24),(21,8),(44,12),(32,31)],fill=(187,161,122,255))
    d.polygon([(44,12),(57,29),(48,52),(32,31)],fill=(122,105,82,255))
    d.polygon([(8,42),(10,24),(32,31),(24,57)],fill=(119,103,82,255))
    d.line(pts+[pts[0]],fill=(46,38,31,255),width=2)
    d.line([(21,8),(32,31),(48,52)],fill=(226,196,143,220),width=2)
    d.line([(12,26),(31,31),(28,43)],fill=(255,193,78,210),width=1)
    for _ in range(18):
        x,y=rng.randrange(19,45),rng.randrange(19,47)
        d.line([(x,y),(x+3,y-2)],fill=(53,46,37,140),width=1)
    return im


ROCKS=[rock(i+31) for i in range(10)]


def stones(phase):
    im=Image.new('RGBA',STONE_SIZE);glow=Image.new('RGBA',STONE_SIZE)
    d=ImageDraw.Draw(glow)
    # Loose glowing earth dust, no solid shield or flame outline.
    rng=random.Random(73)
    for j in range(32):
        offset=rng.random();u=(phase+offset)%1
        x=110+rng.uniform(-67,67)+sin((phase+offset)*2*pi)*5
        y=205-u*112
        a=round(150*sin(pi*u)**2)
        r=.6+rng.random()*.8
        d.ellipse((x-r,y-r,x+r,y+r),fill=(250,204,118,a))
    im.alpha_composite(glow.filter(ImageFilter.GaussianBlur(.45)))
    items=[]
    for j in range(10):
        angle=phase*2*pi+j*2*pi/10
        radius=61+(j%3)*3
        x=110+cos(angle)*radius
        y=153+sin(angle)*27+sin(phase*2*pi+j)*7
        size=13+(j*7)%11
        alpha=.75+.2*sin(angle)
        tile=ROCKS[j].resize((round(size*(.82+.18*cos(angle))),size),Image.Resampling.LANCZOS)
        tile=tile.rotate(phase*360*(1 if j%2 else -1)+j*29,Image.Resampling.BICUBIC,expand=True)
        items.append((y,tile,x,alpha))
    for y,tile,x,a in sorted(items,key=lambda f:f[0]):
        im.alpha_composite(fade(tile,a),(round(x-tile.width/2),round(y-tile.height/2)))
    return im


def mountain_plate():
    plate=Image.open(SOURCE).convert('RGBA')
    plate.thumbnail((360,360),Image.Resampling.LANCZOS)
    im=Image.new('RGBA',MOUNTAIN_SIZE)
    im.alpha_composite(plate,((384-plate.width)//2,round(300-plate.height*.8)))
    return im


def light(phase, power=1):
    im=Image.new('RGBA',MOUNTAIN_SIZE);d=ImageDraw.Draw(im)
    rng=random.Random(91)
    for j in range(28):
        offset=rng.random();u=(phase+offset)%1
        x=192+rng.uniform(-150,150)+sin((phase+offset)*2*pi)*5
        y=300-u*200
        a=round(180*power*sin(u*pi)**2)
        d.ellipse((x-1,y-2,x+1,y+2),fill=(255,213,128,a))
    return im.filter(ImageFilter.GaussianBlur(.35))


def burst(base,i):
    t=i/19;g=1-(1-min(1,t/.42))**3
    # Ground-anchored rise, full stone mass at activation peak, then pass to the status-owned ward.
    f=Image.new('RGBA',MOUNTAIN_SIZE)
    rising=base.resize((384,max(1,round(384*g))),Image.Resampling.LANCZOS)
    alpha=min(1,t*8)*min(1,(1-t)/.37)
    f.alpha_composite(fade(rising,alpha),(0,round(300*(1-g))))
    flash=Image.new('RGBA',MOUNTAIN_SIZE);d=ImageDraw.Draw(flash)
    rng=random.Random(18)
    for j in range(24):
        a=rng.random()*2*pi
        r=(22+180*t)*rng.uniform(.7,1)
        x=192+cos(a)*r;y=300+sin(a)*r*.22-90*t+80*t*t
        sz=rng.uniform(2,6)
        d.polygon([(x,y-sz),(x+sz,y),(x,y+sz),(x-sz,y)],fill=(234,185,101,round(210*(1-t)**1.5)))
    for ring in range(2):
        r=30+145*t+ring*6
        d.ellipse((192-r,300-r*.22,192+r,300+r*.22),outline=(255,220,148,round(200*(1-t)**2)),width=2)
    f.alpha_composite(flash)
    return f


def strip(name,frames):
    w,h=frames[0].size
    im=Image.new('RGBA',(w*len(frames),h))
    for i,f in enumerate(frames):im.alpha_composite(f,(i*w,0))
    im.save(OUT/name,optimize=True)


def preview(name,frames,ms):
    shots=[]
    for f in frames:
        im=Image.new('RGBA',f.size,(18,25,31,255));im.alpha_composite(f);shots.append(im.convert('RGB'))
    shots[0].save(REVIEW/name,save_all=True,append_images=shots[1:],duration=ms,loop=0,lossless=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True);REVIEW.mkdir(parents=True,exist_ok=True)
    aura=[stones(i/32) for i in range(32)]
    strip('fx-han-s2-stone-orbit.png',aura);preview('s2-orbit.webp',aura,50)
    base=mountain_plate()
    main=[burst(base,i) for i in range(20)]
    strip('fx-han-ult-stone-rise.png',main);preview('ult-main.webp',main,50)
    hold=[]
    for i in range(12):
        phase=i/12
        f=fade(ImageEnhance.Brightness(base).enhance(1+.035*sin(phase*2*pi)),.85)
        f.alpha_composite(light(phase))
        hold.append(f)
    strip('fx-han-ult-stone-ward.png',hold);preview('ult-ward.webp',hold,90)
    (REVIEW/'manifest.json').write_text(json.dumps({'source':str(SOURCE.relative_to(ROOT)),
      's2':{'cell':STONE_SIZE,'pivot':STONE_PIVOT,'frames':32,'frameMs':50,'lifetime':'iron_body status'},
      'ultimate':{'cell':MOUNTAIN_SIZE,'pivot':MOUNTAIN_PIVOT,'riseFrames':20,'riseFrameMs':50,
        'wardFrames':12,'wardFrameMs':90,'wardDelayMs':650,'lifetime':'unshakable_mountain status'}},indent=2)+'\n')

if __name__=='__main__':main()
