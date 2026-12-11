"""Fei: ImageGen eight-frame jade aura + code-drawn bow charge and split release.
Run python3 tools/sprites/fei_ult_charge.py, then npm run sprites:optimize.
Aura rise .35–.65 s, then 8 × 93.75 ms × 2 cycles until ANIMATION_END 2.15 s.
The runtime holds the final pose and fades both layers for 400 ms after the skill ends.
"""
from pathlib import Path
import math
import json
import numpy as np
from PIL import Image
from fei_vfx import Canvas, disc, strip, seg, sparkle, JADE, JADE_D, IVORY, GOLD, ult_arrow

ROOT = Path(__file__).resolve().parents[2]
SIZE = (240, 320)
PIVOT = (120, 269)
COUNT = 8
SOURCE = ROOT / 'assets/generated/fei-ult/aura-imagegen.png'


def frame(phase, back):
    sheet=Image.open(SOURCE).convert('RGBA')
    w,h=sheet.width//4,sheet.height//2
    index=int((phase%1)*COUNT+1e-6)%COUNT
    im=sheet.crop(((index%4)*w,(index//4)*h,(index%4+1)*w,(index//4+1)*h)).resize(SIZE,Image.Resampling.LANCZOS)
    # Split depth at the low ground ring; the kneeling actor stays between these two layers.
    front=np.clip((np.arange(SIZE[1],dtype=np.float32)-248)/30,0,1)[:,None]
    alpha=np.asarray(im.getchannel('A'),dtype=np.float32)*(1-front if back else front)
    im.putalpha(Image.fromarray(np.rint(alpha).astype(np.uint8)))
    return im


def tip_charge():
    frames=[]
    for i in range(25):
        t=i/24; cv=Canvas(120,120);x,y=cv.grid()
        power=min(1,t*5);r=4+8*t
        cv.add(cv.glow(disc(x,y,60,60,r+4),5),JADE_D,.75*power)
        cv.add(cv.glow(disc(x,y,60,60,r),1.5),JADE,.8*power)
        sparkle(cv,x,y,60,60,12+13*t,.9*power,IVORY,JADE)
        for j in range(5):
            a=2*math.pi*(j/5+t)
            rr=28-13*t
            px,py=60+math.cos(a)*rr,60+math.sin(a)*rr
            cv.add(cv.glow(seg(x,y,px,py,60+math.cos(a)*(rr-6),60+math.sin(a)*(rr-6),.8),.8),GOLD,.8*power)
        frames.append(cv.image())
    return frames


def split_release():
    frames=[]
    for i in range(12):
        t=i/11;cv=Canvas(200,180);x,y=cv.grid();alpha=(1-t)**1.8
        cv.add(cv.glow(disc(x,y,100,90,9+12*t),4),JADE,.7*alpha)
        sparkle(cv,x,y,100,90,20+16*t,alpha,IVORY,JADE)
        for j in range(5):
            a=(j-2)*math.pi/10;radius=12+66*t
            px,py=100+math.cos(a)*radius,90+math.sin(a)*radius
            cv.add(cv.glow(seg(x,y,100+math.cos(a)*radius*.4,90+math.sin(a)*radius*.4,px,py,1.2),1),JADE_D,alpha)
            cv.add(seg(x,y,100+math.cos(a)*radius*.5,90+math.sin(a)*radius*.5,px,py,.65),IVORY,alpha)
            sparkle(cv,x,y,px,py,4,alpha,GOLD,JADE)
        frames.append(cv.image())
    return frames


def main():
    out=ROOT/'public/sprites'; out.mkdir(parents=True,exist_ok=True)
    review=ROOT/'docs/reviews/fei-ult-charge';review.mkdir(parents=True,exist_ok=True)
    layers={}
    for layer in ('back','front'):
        frames=[frame(i/COUNT,layer=='back') for i in range(COUNT)]
        first,last=np.asarray(frame(0,layer=='back'),dtype=int),np.asarray(frame(1,layer=='back'),dtype=int)
        assert np.abs(first-last).max()<=1, 'loop seam must be periodic'
        assert all(f.getchannel('A').getextrema()[1]>0 for f in frames), 'no blank frame in loop'
        strip(frames).save(out/f'fx-fei-ult-charge-loop-{layer}.png',optimize=True)
        layers[layer]=frames
        rise=[]
        for i in range(12):
            k=i/11;im=frame(0,layer=='back');im.putalpha(im.getchannel('A').point(lambda v: round(v*(1-(1-k)**2))))
            rise.append(im)
        strip(rise).save(out/f'fx-fei-ult-aura-rise-{layer}.png',optimize=True)
    strip(tip_charge()).save(out/'fx-fei-ult-tip-charge.png',optimize=True)
    strip(split_release()).save(out/'fx-fei-ult-split-release.png',optimize=True)
    strip(ult_arrow()).save(out/'fx-fei-ult-split-arrow.png',optimize=True)
    proof=[]
    for i in range(COUNT):
        im=Image.new('RGBA',SIZE,(14,25,31,255))
        im.alpha_composite(layers['back'][i]); im.alpha_composite(layers['front'][i]); proof.append(im.convert('RGB'))
    proof[0].save(review/'charge-loop.webp',save_all=True,append_images=proof[1:],duration=94,loop=0,lossless=True)
    contact=Image.new('RGB',(SIZE[0]*4,SIZE[1]*2),(14,25,31))
    for j,i in enumerate(range(COUNT)):contact.paste(proof[i],((j%4)*SIZE[0],(j//4)*SIZE[1]))
    contact.save(review/'sheet-preview.jpg',quality=95)
    (review/'manifest.json').write_text(json.dumps({'cell':SIZE,'pivot':PIVOT,'frames':COUNT,'frameMs':93.75,'repeat':2,'riseMs':300,'startMs':350,'releaseMs':1600,'skillEndMs':2150,'fadeOutMs':400,'loopPeriodMs':750,'imagegenSource':str(SOURCE.relative_to(ROOT)),'generator':'tools/sprites/fei_ult_charge.py'},indent=2)+'\n')

if __name__=='__main__':main()
