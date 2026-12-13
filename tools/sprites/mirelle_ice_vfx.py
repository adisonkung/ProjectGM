"""Bake new Mirelle ice VFX. Source plate stays separate from character art.
Run: python3 tools/sprites/mirelle_ice_vfx.py
Transparent strips, stable ground pivot (256, 288), seeded fragmentation.
"""
from pathlib import Path
from math import sin, cos, pi
import random
from PIL import Image, ImageDraw, ImageFilter, ImageEnhance, ImageChops

ROOT = Path(__file__).resolve().parents[2]
OUT = ROOT / 'public/sprites'
SOURCE = ROOT / 'assets/generated/mirelle-ice/domain.png'
SIZE = (512, 400)
PIVOT = (256, 288)


def blank():
    return Image.new('RGBA', SIZE)


def fade(im, a):
    im = im.copy()
    im.putalpha(im.getchannel('A').point(lambda v: round(v * max(0, min(1, a)))))
    return im


def glow(im, strength=.4):
    return Image.alpha_composite(fade(im.filter(ImageFilter.GaussianBlur(5)), strength), im)


def floor(t=0, a=1):
    im = blank(); d = ImageDraw.Draw(im)
    for r in range(110, 6, -3):
        k=1-r/110
        d.ellipse((256-r*1.95, 288-r*.56, 256+r*1.95, 288+r*.56), fill=(30, 119, 187, round((16+k*25)*a)))
    for r in (174, 192, 214):
        d.ellipse((256-r, 288-r*.29, 256+r, 288+r*.29), outline=(156, 237, 255, round((100+45*sin(t*2*pi))*a)), width=2)
    rng=random.Random(36)
    for j in range(20):
        ang=rng.random()*2*pi
        pts=[(256+cos(ang)*r, 288+sin(ang)*r*.29) for r in (rng.randint(25,75), 110, 160, 205)]
        d.line(pts, fill=(179, 240, 255, round(115*a)), width=1)
    return glow(im)


def load_plate(name, bounds, ground_fraction):
    plate=Image.open(SOURCE.parent/name).convert('RGBA')
    plate.thumbnail(bounds,Image.Resampling.LANCZOS)
    im=blank()
    im.alpha_composite(plate,((512-plate.width)//2,round(288-plate.height*ground_fraction)))
    return glow(im,.18)


def rise(plate,g):
    # Hold the ground anchor fixed while the crystal geometry rises upwards.
    resized=plate.resize((512,max(1,round(400*g))),Image.Resampling.LANCZOS)
    im=blank()
    im.alpha_composite(fade(resized,min(1,g*3)),(0,round(288*(1-g))))
    return im


def s2_frame(i):
    t=i/23
    plate=load_plate('eruption.png',(440,300),.88)
    if t>.62:
        return explosion(plate, (t-.62)/.38, 62)
    g=1-(1-min(1,t/.26))**3
    return rise(plate,g)


def explosion(base,t,seed=91):
    if t>=.999: return blank()
    im=blank(); rng=random.Random(seed)
    # Break the authored structure into independent tiles; rotate and throw each outward.
    for y in range(24,360,28):
        for x in range(32,480,28):
            # Two triangular ice facets per tile avoid square confetti silhouettes.
            for tri in [[(0,0),(28,0),(0,28)],[(28,0),(28,28),(0,28)]]:
                tile=base.crop((x,y,x+28,y+28))
                mask=Image.new('L',(28,28)); ImageDraw.Draw(mask).polygon(tri,fill=255)
                tile.putalpha(ImageChops.multiply(tile.getchannel('A'),mask))
                if not tile.getbbox(): continue
                vx=(x-256)*.6+rng.uniform(-80,80)
                vy=rng.uniform(-120,-35)
                tile=fade(tile,(1-t)**1.2).rotate(rng.uniform(-220,220)*t,resample=Image.Resampling.BICUBIC,expand=True)
                im.alpha_composite(tile,(round(x+vx*t),round(y+vy*t+100*t*t)))
    d=ImageDraw.Draw(im)
    r=35+230*t
    d.ellipse((256-r,288-r*.30,256+r,288+r*.30),outline=(201,250,255,round(230*(1-t)**2)),width=3)
    return glow(im,.7*(1-t))


def save(name,frames):
    strip=Image.new('RGBA',(SIZE[0]*len(frames),SIZE[1]))
    for i,f in enumerate(frames): strip.alpha_composite(f,(i*SIZE[0],0))
    strip.save(OUT/f'fx-mirelle-{name}.png',optimize=True)


def main():
    OUT.mkdir(parents=True,exist_ok=True)
    save('s2-eruption',[s2_frame(i) for i in range(24)])
    domain=load_plate('domain.png',(480,350),.73)
    opening=[]
    for i in range(16):
        g=1-(1-i/15)**3
        f=floor(0,g)
        f.alpha_composite(rise(domain,g))
        opening.append(f)
    save('ult-rise',opening)
    frames=[]
    for i in range(24):
        phase=i/24
        # Architecture holds stable; only its cold radiance breathes.
        f=floor(phase,.8)
        f.alpha_composite(ImageEnhance.Brightness(domain).enhance(1+.035*sin(phase*2*pi)))
        frames.append(f)
    save('ult-domain',frames)
    save('ult-collapse',[explosion(domain,i/19) for i in range(20)])
    save('ult-frostfade',[fade(floor(0), (1-i/11)**2) for i in range(12)])
    preview=Image.new('RGB',(1024,800),(13,24,40))
    for j,f in enumerate([s2_frame(8),s2_frame(18),frames[0],explosion(domain,.3)]):
        preview.paste(f,((j%2)*512,(j//2)*400),f)
    preview.save(ROOT/'docs/reviews/mirelle-ice-vfx/sheet-preview.jpg',quality=94)

if __name__=='__main__': main()
