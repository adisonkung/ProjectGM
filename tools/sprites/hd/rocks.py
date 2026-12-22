"""Tumbling rock library: 6 chipped stones x 24 poses, stored as normal map + cavity so any effect can light them itself.
usage: python rocks.py -> rocks.npz (next to this file)"""
import math
import os
import random

import bpy
import numpy as np
from mathutils import Euler, noise

import solid as B

HERE = os.path.dirname(os.path.abspath(__file__))
N, POSES, R = 6, 24, 48


def main():
    s = B.reset(16, 0)
    s.cycles.use_denoising = False
    B.camera(2.4, 2.4, 1.2, 1.2, R / 2.4 * 2, elev=0)
    bpy.context.scene.camera.data.ortho_scale = 2.4
    m = B.Mat()
    g = m.n('ShaderNodeNewGeometry')
    nrm = m.n('ShaderNodeVectorMath', {0: g.outputs['Normal'], 1: (.5, .5, .5), 2: (.5, .5, .5)}, operation='MULTIPLY_ADD')
    mat = m.surface(m.n('ShaderNodeEmission', {0: nrm.outputs[0]}).outputs[0])
    out = []
    for i in range(N):
        rng = random.Random(i + 40)
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=5, radius=.8)
        o = bpy.context.object
        o.data.materials.append(mat)
        # chip an ellipsoid with random planes, then roughen
        planes = []
        for _ in range(11 + i):
            v = np.array([rng.gauss(0, 1) for _ in range(3)])
            planes.append((v / np.linalg.norm(v), rng.uniform(.42, .74)))
        sc = np.array([rng.uniform(.8, 1.25), rng.uniform(.7, 1), rng.uniform(.6, .95)])
        for v in o.data.vertices:
            p = np.array(v.co) * sc
            for n, d in planes:
                k = p @ n - d
                if k > 0:
                    p = p - n * k * .97
            q = p * 3 + i * 7
            p = p * (1 + .05 * noise.noise(q) + .025 * noise.noise(q * 2.7))
            v.co = p
        o.data.update()
        ax = [rng.uniform(0, 6.28) for _ in range(3)]
        for k in range(POSES):
            a = k / POSES * math.tau
            o.rotation_euler = Euler((ax[0] + a, ax[1] + math.sin(a) * .8, ax[2] + a))
            out.append(B.render())
        bpy.data.objects.remove(o)
    a = np.stack(out)
    n = np.where(a[..., 3:] > .01, a[..., :3] / np.maximum(a[..., 3:], .01) * 2 - 1, 0)
    np.savez_compressed(f'{HERE}/rocks.npz', n=(n * 127).astype(np.int8), a=(a[..., 3] * 255).clip(0, 255).astype(np.uint8))
    print(a.shape)


if __name__ == '__main__':
    main()
