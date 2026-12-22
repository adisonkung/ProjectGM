"""Blender (bpy) side of the kit: real 3D matter seen by the board's camera, returned as linear premultiplied RGBA.

The camera is orthographic, tilted so that a ground circle flattens like the board's (FLAT 0.34). World units are atlas px:
x forward, z up, -y toward the viewer; the origin lands on the canvas origin.
"""
import math
import os
import tempfile

import bpy
import numpy as np
from mathutils import Vector

ELEV = math.asin(0.34)


def reset(samples=48, bounces=3):
    bpy.ops.wm.read_factory_settings(use_empty=True)
    s = bpy.context.scene
    s.render.engine = 'CYCLES'
    s.cycles.device = 'CPU'
    s.cycles.samples = samples
    s.cycles.use_adaptive_sampling = True
    s.cycles.adaptive_threshold = .03
    s.cycles.use_denoising = True
    s.cycles.max_bounces = bounces
    s.cycles.transparent_max_bounces = 16
    s.render.film_transparent = True
    s.render.threads_mode = 'FIXED'
    s.render.threads = int(os.environ.get('HD_THREADS', '4'))
    s.render.use_persistent_data = True
    s.view_settings.view_transform = 'Raw'
    s.render.image_settings.file_format = 'OPEN_EXR'
    s.render.image_settings.color_depth = '16'
    s.render.image_settings.color_mode = 'RGBA'
    w = bpy.data.worlds.new('w')
    s.world = w
    w.use_nodes = True
    w.node_tree.nodes['Background'].inputs[0].default_value = (0, 0, 0, 1)
    return s


def world(color, strength=1.0):
    bg = bpy.context.scene.world.node_tree.nodes['Background']
    bg.inputs[0].default_value = (*[float(c) for c in color], 1)
    bg.inputs[1].default_value = strength


def camera(w, h, ox, oy, px, elev=ELEV):
    s = bpy.context.scene
    s.render.resolution_x, s.render.resolution_y = int(round(w * px)), int(round(h * px))
    s.render.resolution_percentage = 100
    c = bpy.data.objects.new('cam', bpy.data.cameras.new('cam'))
    bpy.context.collection.objects.link(c)
    s.camera = c
    c.data.type = 'ORTHO'
    c.data.ortho_scale = max(w, h)
    c.data.clip_end = 6000
    fwd = Vector((0, math.cos(elev), -math.sin(elev)))
    up = Vector((0, math.sin(elev), math.cos(elev)))
    c.location = -fwd * 2000 + Vector((1, 0, 0)) * (w / 2 - ox) - up * (h / 2 - oy)
    c.rotation_euler = (math.pi / 2 - elev, 0, 0)
    return c


def light(kind, loc, color, power, size=20.0):
    d = bpy.data.lights.new('l', kind)
    d.color = [float(c) for c in color]
    d.energy = power
    if kind == 'AREA':
        d.size = size
    elif kind == 'SUN':
        d.angle = .2
    else:
        d.shadow_soft_size = size
    o = bpy.data.objects.new('l', d)
    bpy.context.collection.objects.link(o)
    o.location = loc
    if kind in ('AREA', 'SUN'):
        o.rotation_euler = (Vector((0, 0, 0)) - Vector(loc)).to_track_quat('-Z', 'Y').to_euler()
    return o


def mesh(name, verts, faces, mat=None, smooth=False):
    m = bpy.data.meshes.new(name)
    m.from_pydata([tuple(map(float, v)) for v in verts], [], [tuple(map(int, f)) for f in faces])
    m.update()
    if smooth:
        for p in m.polygons:
            p.use_smooth = True
    o = bpy.data.objects.new(name, m)
    bpy.context.collection.objects.link(o)
    if mat:
        m.materials.append(mat)
    return o


class Mat:
    """tiny node builder"""

    def __init__(self, name='m'):
        self.m = bpy.data.materials.new(name)
        self.m.use_nodes = True
        self.t = self.m.node_tree
        self.t.nodes.clear()
        self.out = self.n('ShaderNodeOutputMaterial')

    def n(self, kind, inputs=None, **props):
        x = self.t.nodes.new(kind)
        for k, v in props.items():
            setattr(x, k, v)
        for k, v in (inputs or {}).items():
            if hasattr(v, 'is_output') or isinstance(v, bpy.types.NodeSocket):
                self.t.links.new(v, x.inputs[k])
            else:
                if hasattr(v, '__len__') and len(v) == 3 and x.inputs[k].type == 'RGBA':
                    v = (*[float(c) for c in v], 1)
                x.inputs[k].default_value = v
        return x

    def math(self, op, a, b=0.0, c=0.0):
        return self.n('ShaderNodeMath', {0: a, 1: b, 2: c}, operation=op).outputs[0]

    def ramp(self, fac, stops):
        r = self.n('ShaderNodeValToRGB', {0: fac})
        e = r.color_ramp.elements
        while len(e) < len(stops):
            e.new(.5)
        for q, (p, c) in zip(e, stops):
            q.position = p
            q.color = (*[float(v) for v in c], 1) if hasattr(c, '__len__') else (c, c, c, 1)
        return r.outputs[0]

    def surface(self, shader):
        self.t.links.new(shader, self.out.inputs[0])
        return self.m


def render():
    """linear premultiplied RGBA float32 (h, w, 4), row 0 on top"""
    s = bpy.context.scene
    f = tempfile.mktemp(suffix='.exr')
    s.render.filepath = f
    bpy.ops.render.render(write_still=True)
    im = bpy.data.images.load(f)
    im.colorspace_settings.name = 'Non-Color'
    w, h = im.size
    a = np.empty(w * h * 4, np.float32)
    im.pixels.foreach_get(a)
    bpy.data.images.remove(im)
    os.remove(f)
    return a.reshape(h, w, 4)[::-1].copy()
