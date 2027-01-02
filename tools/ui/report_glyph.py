"""The sign of "report a problem" in the quick menu: a black diamond plate in a gold frame with an exclamation mark of amber, modelled to
stand beside the painted signs (anvil, gear, trophy).  Needs bpy and Pillow:  python tools/ui/report_glyph.py <work.png>
-> public/ui/home-k7/glyphs/report.webp"""
import math, sys
from pathlib import Path

import bpy
from mathutils import Vector
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
def mat(name,color,metal,rough,bump=0,bs=8,emit=None):
    m=bpy.data.materials.new(name); m.use_nodes=True; n=m.node_tree.nodes; l=m.node_tree.links; b=n['Principled BSDF']
    b.inputs['Base Color'].default_value=(*color,1); b.inputs['Metallic'].default_value=metal; b.inputs['Roughness'].default_value=rough
    t=n.new('ShaderNodeTexNoise'); t.inputs['Scale'].default_value=bs; t.inputs['Detail'].default_value=6
    r=n.new('ShaderNodeMix'); r.data_type='RGBA'; r.inputs[6].default_value=(*[c*.55 for c in color],1); r.inputs[7].default_value=(*[min(1,c*1.2) for c in color],1)
    l.new(t.outputs['Fac'],r.inputs[0]); l.new(r.outputs[2],b.inputs['Base Color'])
    if bump: p=n.new('ShaderNodeBump'); p.inputs['Strength'].default_value=bump; l.new(t.outputs['Fac'],p.inputs['Height']); l.new(p.outputs['Normal'],b.inputs['Normal'])
    return m
gold=mat('gold',(.62,.34,.1),1,.34,.5,6); black=mat('lacquer',(.03,.028,.03),.3,.42,.5,7); amber=mat('amber',(.95,.3,.02),.1,.1,0,3)
amber.node_tree.nodes['Principled BSDF'].inputs['Emission Color'].default_value=(1,.32,.03,1); amber.node_tree.nodes['Principled BSDF'].inputs['Emission Strength'].default_value=.35
def diamond(r,corner):
    """a square on its tip, its corners cut a little"""
    P=[]
    for k in range(4):
        a=math.pi/2*k; c,s=math.cos(a),math.sin(a)
        for side in (-1,1): P.append(((r-corner)*c-side*corner*s,(r-corner)*s+side*corner*c))
    return P
def plate(P,z,depth,bevel,m,name):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=depth; c.bevel_depth=bevel; c.bevel_resolution=4
    s=c.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=True
    for p,(x,y) in zip(s.points,P): p.co=(x,y,0,1)
    o=bpy.data.objects.new(name,c); o.location.z=z; sc.collection.objects.link(o); c.materials.append(m); return o
plate(diamond(1.17,.1),0,.09,.07,gold,'rim'); plate(diamond(.95,.07),.13,.05,.03,black,'plate'); plate(diamond(.83,.05),.17,.03,.012,gold,'line'); plate(diamond(.79,.05),.19,.03,.012,black,'inner')
# a golden thorn on every corner, like the frames of the game
for k in range(4):
    a=math.pi/2*k
    bpy.ops.mesh.primitive_cone_add(vertices=4,radius1=.12,radius2=0,depth=.3,location=(1.27*math.cos(a),1.27*math.sin(a),.02)); o=bpy.context.object
    o.rotation_euler=(math.pi/2,0,a+math.pi/2); o.data.materials.append(gold)
mark=[(-.155,.52),(.155,.52),(.085,-.12),(-.085,-.12)]
plate([(x*1.42,(y-.2)*1.16+.2) for x,y in mark],.24,.04,.02,gold,'mark rim'); plate(mark,.29,.06,.035,amber,'mark')
bpy.ops.mesh.primitive_torus_add(major_radius=.145,minor_radius=.04,location=(0,-.4,.28)); bpy.context.object.data.materials.append(gold)
bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2,radius=.135,location=(0,-.4,.3)); bpy.context.object.scale=(1,1,.8); bpy.context.object.data.materials.append(amber)
def area(loc,e,size,col):
    d=bpy.data.lights.new('a','AREA'); d.energy=e; d.size=size; d.color=col; o=bpy.data.objects.new('a',d); o.location=loc; sc.collection.objects.link(o)
    o.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-2.6,3,4),420,1.6,(1,.93,.8)); area((3,-1,2.5),70,2,(.55,.7,1)); area((0,-3,2),40,2,(1,.7,.4))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.3,.26,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=3.0; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.rotation_euler=(math.radians(10),math.radians(-12),0); co.location=co.rotation_euler.to_matrix()@Vector((0,0,5))
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=608
sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; out=Path(sys.argv[-1]); sc.render.filepath=str(out.with_suffix('.png')); bpy.ops.render.render(write_still=True)
from PIL import Image
art=Image.open(out.with_suffix('.png')).convert('RGBA'); art=art.crop(art.getchannel('A').point(lambda v: 255 if v>12 else 0).getbbox()); art.thumbnail((144,144),Image.LANCZOS)
icon=Image.new('RGBA',(152,152)); icon.alpha_composite(art,((152-art.width)//2,(152-art.height)//2))
icon.save(Path(__file__).resolve().parents[2]/'public/ui/home-k7/glyphs/report.webp',quality=91,method=6)
