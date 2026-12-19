"""Procedural spore, antler and claw effects. Rebuild with Python 3 + Pillow."""
from math import cos, pi, sin, tau

from goblin_fx import oval, star, strip

MOON = ('#5624bb', '#1be6f5', '#b8fffc')
BLOOD = ('#801749', '#ff3035', '#ffd193')
SPORE = ('#692288', '#fc35bc', '#ffd4ed')


def ribbon(d, points, thickness, colors):
    """Paint a tapered crescent with a hot core along an arbitrary path."""
    for color, k in zip(colors, (1, .62, .26)):
        for i, (x, y) in enumerate(points):
            w = k*thickness*sin(pi*i/(len(points)-1))**.8
            if w > .35:
                d.ellipse((x-w, y-w, x+w, y+w), color)


def motes(d, t, rng, colors):
    for j in range(38):
        p = (t+rng.random()) % 1
        a = tau*(j/38 + t)
        r = (1-p)*rng.uniform(43, 84)
        x, y = 96+r*cos(a), 96+r*sin(a)
        k = sin(p*pi)
        d.ellipse((x-k*3,y-k*3,x+k*3,y+k*3), colors[1])
        star(d,x,y,k*rng.uniform(2,6),colors[2])
    for j in range(3):
        r = (1-t)*66+6
        ribbon(d, [(96+r*cos(a), 96+r*sin(a)) for a in
                   (tau*(t+j/3+i/162) for i in range(40))], 3.2, colors)
    star(d,96,96,5+23*t**3,colors[2])
    return min(1, .1+4*t)


def blisters(d, t, rng):
    for i in range(34):
        a = tau*i/34
        r = (1-(1-t)**3)*rng.uniform(18,68)
        x, y = 80+r*cos(a), 86+r*sin(a)*.74-22*t
        s = rng.uniform(2,9)*(1-t)**.7
        d.ellipse((x-s,y-s,x+s,y+s),SPORE[0],SPORE[1],2)
        star(d,x-s*.32,y-s*.36,s*.46,SPORE[2])
    star(d,80,86,40*(1-t)**4,SPORE[2])
    return 2*(1-t)


def snare(d, t, rng):
    rise = 1-(1-min(1,t*2.3))**3
    for side in [-1,1]:
        points = []
        for i in range(90):
            p = i/89*rise
            x = 88+side*(53-18*p)*cos(p*tau*1.3+t*2)
            y = 150-p*122
            points.append((x,y))
            if i%13 == 7:
                d.polygon([(x,y+8),(x+side*17*rise,y-14),(x,y)], MOON[1])
                star(d,x,y,5*rise,SPORE[1])
        ribbon(d,points,5,MOON)
    oval(d,88,149,66*rise,17*rise,MOON[1],2)
    for i in range(20):
        p = (rng.random()+t)%1
        star(d,rng.uniform(21,155),154-p*128,3.2*sin(pi*p),MOON[2])
    return min(1,(1-t)*4)


def strike(d, t, rng, gore=False):
    colors = MOON if gore else BLOOD
    # Strips face right. The sheet renderer mirrors them for left-facing actors.
    for j in range(2 if gore else 3):
        u = min(1,max(0,t*1.7-j*.09))
        if not u or u >= 1:
            continue
        points = []
        for i in range(150):
            a = i/149
            p = (1-(1-u)**3)*a + (1-a)*u**2
            if gore:
                x = 41+200*p
                y = 132+32*sin(p*pi)-103*p*p-20*j
            else:
                x = 21+156*p+27*j+23*sin(pi*p)
                y = 17+146*p-3*j
            points.append((x,y))
        ribbon(d,points,10 if gore else 8,colors)
    for j in range(50):
        p = max(0,t-rng.random()*.3)
        x = rng.uniform(70,172)+p*85
        y = rng.uniform(76,152)-p*rng.uniform(8,80)
        star(d,x,y,4.4*sin(p*pi),colors[1+j%2])
    return (1-t)*2


def bellow(d, t, rng):
    for j in range(3):
        p = (t-.15*j)*1.45
        if 0 < p < 1:
            r = 18+115*(1-(1-p)**2)
            for side in [-1,1]:
                a = [side*(.18+2.78*i/130)+t for i in range(131)]
                ribbon(d,[(150+r*cos(q),112+.72*r*sin(q)) for q in a],8*(1-p)**.6,BLOOD)
    for j in range(36):
        a = j*tau/36
        r = (1-(1-t)**3)*rng.uniform(65,138)
        star(d,150+r*cos(a),112+.72*r*sin(a),rng.uniform(2,6)*(1-t),BLOOD[2])
    return min(1,(1-t)*3)


def fever(d, t, rng):
    for j in range(56):
        p = (rng.random()+t)%1
        a = j*tau/56+t*tau
        x = 110+cos(a)*(90-33*p)
        y = 181+15*sin(a)-p*157
        r = sin(p*pi)*rng.uniform(2,7)
        d.polygon([(x-r,y),(x+r,y),(x+4,y-r*3)], BLOOD[1])
        star(d,x,y,r*.72,BLOOD[2])
    for i in range(2):
        a = [tau*(i*.5+t+j/200) for j in range(93)]
        ribbon(d, [(110+92*cos(q),179+20*sin(q)) for q in a], 4, BLOOD)
    return .9


if __name__ == '__main__':
    strip('blister',160,160,14,blisters)
    strip('moon-charge',192,192,24,lambda *args: motes(*args,MOON))
    strip('snare',176,176,20,snare)
    strip('gore',280,192,16,lambda *args: strike(*args,gore=True))
    strip('red-charge',192,192,22,lambda *args: motes(*args,BLOOD))
    strip('bellow',300,224,21,bellow)
    strip('rend',280,192,16,strike)
    strip('fever',220,220,24,fever)
