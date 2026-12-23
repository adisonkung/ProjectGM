"""Signed-distance sculptures: a skull, an eastern dragon's head and a serpent's. b_beasts.py turns them into meshes."""
import math

import numba as nb
import numpy as np

# ellipsoid: (material, centre x forward / y side / z up, radii, blend, tilt in the x-z plane); y != 0 is mirrored; blend < 0 carves
SKULL = dict(
    head=[(0, (-.08, 0, .36), (.78, .64, .62), .0, 0), (0, (.42, 0, .30), (.42, .56, .46), .20, 0), (0, (.64, .30, .43), (.25, .27, .13), .06, .28), (0, (.56, 0, -.06), (.36, .34, .34), .16, 0),
          (0, (.70, 0, -.26), (.30, .32, .20), .10, 0), (0, (.48, .50, .00), (.34, .13, .11), .08, .25), (0, (.04, .60, .02), (.36, .10, .10), .08, 0),
          (2, (.74, .27, .20), (.30, .185, .185), -.05, 0), (2, (.98, .075, -.02), (.22, .070, .13), -.03, .1), (0, (.34, .74, .20), (.26, .20, .16), -.10, 0), (2, (.30, 0, -.42), (.52, .24, .22), -.05, 0)],
    jaw=[(0, (.60, 0, -.66), (.34, .27, .13), .0, 0), (0, (.34, .32, -.60), (.46, .11, .17), .10, .12), (0, (-.04, .44, -.32), (.19, .10, .36), .12, 0), (0, (.82, 0, -.70), (.14, .17, .14), .08, 0)],
    hinge=(-.06, -.14),
    up=[(.95, .05, .17, .046), (.92, .14, .17, .048), (.85, .215, .19, .050), (.75, .265, .15, .048), (.63, .285, .14, .050), (.50, .29, .12, .050)],
    down=[(.86, .05, .15, .042), (.83, .13, .15, .044), (.76, .20, .17, .046), (.66, .245, .14, .046), (.54, .27, .13, .048)],
    lip=(-.34, -.62), horns=[], lift=0.0)


def rope(pts, m=0, k=.05, n=5, flat=1.0):
    """a soft roll of flesh through points (x, y, z, radius), as short cones laid end to end. flat > 1: a blade, that much thinner from side to side"""
    P = np.array(pts, float)
    Q = np.vstack([2 * P[0] - P[1], P, 2 * P[-1] - P[-2]])
    out = []
    for i in range(len(P) - 1):
        a, b, c, d = Q[i:i + 4]
        out += [.5 * (2 * b + (c - a) * u + (2 * a - 5 * b + 4 * c - d) * u * u + (3 * b - a - 3 * c + d) * u ** 3) for u in np.arange(n) / n]
    out.append(P[-1])
    return [((*a[:3],), tuple(b[:3] - a[:3]), float(np.linalg.norm(b[:3] - a[:3])), float(a[3]), float(b[3]), m, k, flat) for a, b in zip(out, out[1:])]


def thorn(root, r, *way, flat=1.0, k=.05, taper=1.05):
    """a spike that grows out of the skin at root and tapers to a point along its way"""
    Q = [c[0] for c in rope([(*p, 1) for p in (root, *way)], n=5)] + [way[-1]]
    d = np.r_[0, np.cumsum([math.dist(a, b) for a, b in zip(Q, Q[1:])])]
    w = r * ((1 - d / d[-1]) ** taper * (1 + .35 * np.exp(-d / d[-1] * 8))) + .005
    return [((*a,), tuple(np.subtract(b, a)), math.dist(a, b), float(u), float(v), 5, k, flat) for a, b, u, v in zip(Q, Q[1:], w, w[1:])]


# Bai Long's white dragon after the picture the user sent (2026-12-23): a long tapering muzzle, a brow that breaks into rows of thorns, narrow red eyes sunk
# under it, one pair of thick horns swept back, a fan of long thorns behind the cheeks, thorns along the jaw and for a beard
LOONG = dict(
    head=[(0, (-.26, 0, .10), (.52, .36, .36), .0, 0), (0, (.06, 0, .22), (.50, .27, .21), .16, -.20), (0, (.46, 0, .14), (.48, .19, .17), .14, -.20), (0, (.84, 0, .02), (.48, .185, .185), .14, -.12),
          (0, (1.17, 0, .015), (.20, .165, .160), .10, -.15), (0, (1.17, .105, .060), (.12, .070, .070), .06, -.2), (0, (.84, .115, -.075), (.42, .095, .075), .08, 0), (0, (.06, .26, .00), (.40, .14, .19), .14, -.12),
          (0, (-.12, .27, -.12), (.32, .15, .23), .12, 0), (2, (.385, .275, .125), (.215, .110, .075), -.05, -.32), (2, (1.235, .135, .075), (.055, .050, .036), -.02, -.5), (4, (.54, 0, -.215), (.74, .15, .105), -.04, 0)],
    jaw=[(0, (.42, 0, -.325), (.64, .165, .100), .0, 0), (0, (.95, 0, -.300), (.20, .145, .125), .10, .12), (0, (-.06, .27, -.25), (.33, .11, .21), .12, 0), (4, (.50, 0, -.225), (.56, .120, .055), .04, .03)],
    hinge=(-.14, -.16),
    up=[(1.24, .05, .10, .026, .03), (1.15, .115, .24, .042, .01, -.10), (1.02, .150, .11, .028), (.90, .160, .17, .034), (.76, .165, .11, .028), (.63, .170, .13, .030), (.50, .175, .10, .026), (.37, .180, .09, .024, .01)],
    down=[(1.07, .05, .10, .026, .02), (.99, .110, .23, .040, .01, .10), (.86, .130, .11, .028), (.73, .138, .14, .030), (.59, .145, .10, .026), (.45, .150, .10, .024)],
    lip=(-.125, -.235),
    horns=thorn((-.16, .20, .34), .180, (-.56, .33, .50), (-1.06, .45, .64), (-1.56, .52, .92), (-1.92, .53, 1.38), k=.10, taper=.86)      # the horns
    + thorn((-.22, .32, .20), .085, (-.70, .52, .30), (-1.22, .66, .44), (-1.66, .70, .74)) + thorn((.02, .24, .34), .078, (-.30, .36, .56), (-.62, .42, .86), (-.76, .42, 1.18))
    + [q for x, z, ln, r in ((.36, .27, .24, .046), (.18, .34, .40, .060), (-.02, .40, .60, .074), (-.24, .43, .80, .088), (-.48, .40, .84, .090)) for q in thorn((x, .001, z), r, (x - ln * .55, .001, z + ln * .30), (x - ln * .95, .001, z + ln * .85))]      # the crest
    + [q for x, z, ln, r in ((.10, .33, .34, .048), (-.12, .39, .52, .060), (-.36, .40, .70, .072)) for q in thorn((x, .115, z), r, (x - ln * .60, .16, z + ln * .25), (x - ln * 1.05, .18, z + ln * .70))]
    + rope([(.82, .115, .135, .034), (.66, .185, .200, .056), (.47, .265, .250, .074), (.24, .325, .310, .078), (.00, .350, .370, .058), (-.16, .35, .42, .03)], k=.06)      # the brow
    + [q for x, y, z, ln, r in ((.64, .20, .235, .19, .032), (.50, .265, .285, .27, .042), (.35, .31, .325, .37, .050), (.19, .345, .365, .50, .060)) for q in thorn((x, y, z), r, (x - ln * .62, y + ln * .16, z + ln * .30), (x - ln * 1.0, y + ln * .20, z + ln * .85))]
    + rope([(.62, .20, .045, .022), (.46, .30, -.005, .040), (.28, .36, .005, .046), (.10, .385, .060, .034)], k=.05)      # the lid below the eye
    + [q for s, r, a, b in (((-.18, .35, .10), .122, (-.74, .62, .10), (-1.42, .80, .34)), ((-.16, .38, -.02), .138, (-.76, .68, -.14), (-1.56, .88, -.02)), ((-.12, .38, -.15), .138, (-.66, .67, -.40), (-1.40, .86, -.48)),
                            ((-.06, .35, -.26), .120, (-.46, .60, -.62), (-1.06, .74, -.84)), ((.04, .30, -.34), .098, (-.24, .48, -.74), (-.66, .58, -1.06))) for q in thorn(s, r, a, b, flat=2.1)]      # the fan behind the cheek
    + [q for s, r, a, b in (((.14, .37, .09), .074, (-.26, .57, .14), (-.68, .66, .32)), ((.18, .375, -.03), .086, (-.26, .61, -.10), (-.78, .73, -.06)), ((.18, .36, -.14), .080, (-.18, .57, -.34), (-.62, .67, -.46))) for q in thorn(s, r, a, b, flat=1.9)]      # and a shorter row over it
    + [q for s, a, b in (((-.20, .35, .16), (-.62, .50, .24), (-1.02, .60, .44)), ((-.14, .39, .05), (-.60, .60, .00), (-1.06, .72, .10)), ((-.12, .39, -.08), (-.58, .62, -.24), (-1.02, .74, -.28)), ((-.04, .37, -.20), (-.44, .58, -.48), (-.82, .68, -.64)),
                         ((.26, .355, .06), (.02, .45, .12), (-.20, .49, .24)), ((.28, .35, -.05), (.04, .47, -.04), (-.22, .52, .02)), ((.28, .33, -.13), (.06, .44, -.20), (-.16, .49, -.28))) for q in thorn(s, .040, a, b, flat=1.5)]      # thin ones between them
    + thorn((1.15, .085, .11), .036, (1.24, .11, .25), (1.18, .12, .46), k=.05) + thorn((.70, .19, -.02), .030, (.54, .27, .00), (.38, .31, .05))      # by the nose and the corner of the mouth
    + rope([(1.33, .001, -.060, .030), (1.26, .095, -.105, .034), (1.08, .160, -.130, .036), (.84, .180, -.140, .034), (.58, .190, -.135, .032), (.34, .215, -.095, .032)], k=.045),      # the upper lip
    rims=rope([(1.13, .001, -.215, .030), (1.03, .115, -.220, .034), (.82, .145, -.235, .032), (.56, .160, -.240, .032), (.30, .200, -.205, .034)], k=.045)      # the lower lip
    + [q for x, y, ln in ((.62, .125, .26), (.46, .150, .30), (.30, .185, .34), (.16, .225, .38)) for q in thorn((x, y, -.355), .040, (x - ln * .55, y + .04, -.355 - ln * .55), (x - ln * 1.25, y + .06, -.355 - ln * .80))]      # along the jaw
    + thorn((1.00, .035, -.345), .062, (.93, .05, -.60), (.66, .06, -.94)) + thorn((.90, .090, -.345), .056, (.76, .14, -.58), (.44, .17, -.82)) + thorn((.76, .110, -.350), .050, (.58, .16, -.52), (.30, .19, -.66)),      # the beard
    tongue=rope([(.10, .001, -.235, .060), (.40, .001, -.195, .064), (.68, .001, -.155, .056), (.88, .001, -.135, .044), (1.04, .001, -.075, .030), (1.12, .001, .010, .014)], m=4, k=.03), lift=0.0)


# the serpent of Mordrienne's manor: a broad arrow of a head, eyes under a hard ridge. Horns in b_manor.py
VIPER = dict(
    head=[(0, (-.44, 0, .08), (.56, .40, .30), .0, 0), (0, (-.36, .36, -.02), (.46, .26, .24), .14, -.06), (0, (.28, 0, .06), (.68, .34, .23), .22, .02), (0, (.86, 0, .015), (.33, .25, .16), .12, .02),
          (0, (1.10, 0, .05), (.12, .15, .10), .05, .2), (2, (.40, .36, .135), (.23, .12, .080), -.030, -.30), (2, (1.14, .09, .09), (.05, .035, .028), -.015, .3), (4, (.44, 0, -.18), (.72, .22, .09), -.04, 0)],
    jaw=[(0, (.36, 0, -.33), (.74, .26, .09), .0, 0), (0, (-.16, .30, -.24), (.40, .13, .16), .10, 0), (4, (.46, 0, -.25), (.56, .17, .055), .04, .03)],
    hinge=(-.32, -.16),
    up=[(.90, .13, .50, .050), (.66, .21, .12, .026), (.50, .235, .11, .024), (.34, .245, .10, .022)],
    down=[(.90, .10, .20, .030), (.70, .17, .10, .022), (.52, .195, .10, .022)],
    lip=(-.12, -.26),
    horns=[((.80, .14, .17), (-.88, .28, .16), .82, .045, .100, 0), ((.92, .20, .02), (-.98, .22, -.02), 1.05, .045, .070, 0), ((1.02, .05, .13), (-.98, .04, .10), .75, .035, .045, 0)], lift=0.0)


def build(d, jaw):
    E, C = [], []
    ca, sa = math.cos(-jaw), math.sin(-jaw)
    hx, hz = d['hinge']

    def turn(x, z):
        dx, dz = x - hx, z - hz
        return hx + dx * ca - dz * sa, hz + dx * sa + dz * ca
    for grp in ('head', 'jaw'):
        for m, c, r, k, a in d[grp]:
            for s in ((1, -1) if c[1] else (1,)):
                x, y, z = c[0], c[1] * s, c[2]
                if grp == 'jaw':
                    x, z = turn(x, z)
                    a2 = a - jaw
                else:
                    a2 = a
                E.append((x, y, z, *r, k, a2, m))
    for s in (1, -1):
        for x, y, ln, r, *q in d['up']:                                      # q: how far the lip is lifted there, how the tooth leans forward
            up, lean = (*q, 0, 0)[:2]
            C.append((x, y * s, d['lip'][0] + up, .10 + lean, 0, -1, ln, r, .006, 3, 0, 1))
        for x, y, ln, r, *q in d['down']:
            up, lean = (*q, 0, 0)[:2]
            X, Z = turn(x, d['lip'][1] + up)
            C.append((X, y * s, Z, lean * ca - sa, 0, lean * sa + ca, ln, r, .006, 3, 0, 1))
        for b, v, ln, r0, r1, m, *k in d['horns']:
            C.append((b[0], b[1] * s, b[2], v[0], v[1] * s, v[2], ln, r0, r1, m, *(k or (.06, 1))))
        for b, v, ln, r0, r1, m, *k in (*d.get('rims', ()), *(d.get('tongue', ()) if s > 0 else ())):      # what moves with the jaw
            X, Z = turn(b[0], b[2])
            C.append((X, b[1] * s, Z, v[0] * ca - v[2] * sa, v[1] * s, v[0] * sa + v[2] * ca, ln, r0, r1, m, *(k or (.05, 1))))
    order = sorted(range(len(E)), key=lambda i: E[i][6] < 0)
    return np.array([E[i] for i in order], np.float64), np.array(C, np.float64)


@nb.njit(fastmath=True, cache=True)
def field(x, y, z, E, C):
    d, m = 1e9, 0
    for i in range(E.shape[0]):
        cx, cy, cz, rx, ry, rz, k, a, mat = E[i]
        px, py, pz = x - cx, y - cy, z - cz
        c, s = math.cos(a), math.sin(a)
        px, pz = px * c + pz * s, -px * s + pz * c
        q = math.sqrt((px / rx) ** 2 + (py / ry) ** 2 + (pz / rz) ** 2)
        g = math.sqrt((px / rx ** 2) ** 2 + (py / ry ** 2) ** 2 + (pz / rz ** 2) ** 2) + 1e-9
        e = q * (q - 1) / g
        if k < 0:
            h = max(-k - abs(-e - d), 0.0) / -k
            if -e > d:
                m = int(mat)
            d = max(d, -e) + h * h * -k * .25
        elif k > 0 and d < 1e8:
            h = max(k - abs(d - e), 0.0) / k
            if e < d:
                m = int(mat)
            d = min(d, e) - h * h * k * .25
        elif e < d:
            d, m = e, int(mat)
    for i in range(C.shape[0]):
        bx, by, bz, ux, uy, uz, ln, r0, r1, mat, k, flat = C[i]
        n = math.sqrt(ux * ux + uy * uy + uz * uz)
        ux, uy, uz = ux / n, uy / n, uz / n
        px, py, pz = x - bx, y - by, z - bz
        h = min(max(px * ux + py * uy + pz * uz, -.03), ln)
        rr = r0 + (r1 - r0) * max(h, 0) / ln
        px, py, pz = px - ux * h, py - uy * h, pz - uz * h
        e = math.sqrt(px * px + py * py + pz * pz)
        if flat > 1:                                                          # a leaf: sharp along both edges and along its middle
            q = math.sqrt(px * px + pz * pz)
            e = .55 * (q + abs(py) * flat) + .45 * math.sqrt(q * q + py * py * flat * flat)
        e -= rr
        if k > 0:
            q = max(k - abs(d - e), 0.0) / k
            if e < d:
                m = int(mat)
            d = min(d, e) - q * q * k * .25
        elif e < d:
            d, m = e, int(mat)
    return d, m
