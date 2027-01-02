"""The chat sign of the top bar: a speech bubble of parchment in a gold frame, three blue stones, modelled to stand beside the painted
signs (bag, horn, letter).  Needs bpy and Pillow:  python tools/ui/chat_glyph.py <work.png>  -> public/ui/home-k7/glyphs/chat.webp"""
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
gold=mat('gold',(.62,.34,.1),1,.34,.5,6); parch=mat('parch',(.56,.38,.2),0,.72,.7,4); blue=mat('gem',(.02,.16,.5),.15,.08,0,3)
def outline(w,h,r,tail):
    P=[]
    def arc(cx,cy,a0,a1):
        for i in range(13): a=math.radians(a0+(a1-a0)*i/12); P.append((cx+r*math.cos(a),cy+r*math.sin(a)))
    arc(w-r,h-r,0,90); arc(-w+r,h-r,90,180); arc(-w+r,-h+r,180,270)
    P.extend([(-w*.45,-h),(-w*.62,-h-tail),(w*.02,-h)]); arc(w-r,-h+r,270,360); return P
def plate(P,z,depth,bevel,m,name):
    c=bpy.data.curves.new(name,'CURVE'); c.dimensions='2D'; c.fill_mode='BOTH'; c.extrude=depth; c.bevel_depth=bevel; c.bevel_resolution=5
    s=c.splines.new('POLY'); s.points.add(len(P)-1); s.use_cyclic_u=True
    for p,(x,y) in zip(s.points,P): p.co=(x,y,0,1)
    o=bpy.data.objects.new(name,c); o.location.z=z; sc.collection.objects.link(o); c.materials.append(m); return o
plate(outline(1.0,.74,.3,.5),0,.1,.07,gold,'rim'); plate(outline(.86,.6,.2,.3),.13,.05,.035,parch,'page')
for i,x in enumerate((-.48,0,.48)):
    bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=1,radius=.165,location=(x,0,.24)); o=bpy.context.object; o.scale=(1,1,.75); o.data.materials.append(blue)
    bpy.ops.mesh.primitive_torus_add(major_radius=.185,minor_radius=.04,location=(x,0,.2)); bpy.context.object.data.materials.append(gold)
for o in sc.collection.objects: o.location.y+=.16
def area(loc,e,size,col):
    d=bpy.data.lights.new('a','AREA'); d.energy=e; d.size=size; d.color=col; o=bpy.data.objects.new('a',d); o.location=loc; sc.collection.objects.link(o)
    o.rotation_euler=(Vector((0,0,0))-Vector(loc)).to_track_quat('-Z','Y').to_euler()
area((-2.6,3,4),260,1.6,(1,.93,.8)); area((3,-1,2.5),70,2,(.55,.7,1)); area((0,-3,2),40,2,(1,.7,.4))
w=bpy.data.worlds.new('w'); sc.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs[0].default_value=(.35,.3,.26,1); w.node_tree.nodes['Background'].inputs[1].default_value=.5
cam=bpy.data.cameras.new('c'); cam.type='ORTHO'; cam.ortho_scale=2.75; co=bpy.data.objects.new('c',cam); sc.collection.objects.link(co); sc.camera=co
co.rotation_euler=(math.radians(14),math.radians(-15),0); co.location=co.rotation_euler.to_matrix()@Vector((0,0,5))
sc.render.engine='CYCLES'; sc.cycles.samples=96; sc.cycles.use_denoising=True; sc.render.film_transparent=True; sc.render.resolution_x=sc.render.resolution_y=608
sc.view_settings.view_transform='Standard'; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; out=Path(sys.argv[-1]); sc.render.filepath=str(out.with_suffix('.png')); bpy.ops.render.render(write_still=True)
from PIL import Image
art=Image.open(out.with_suffix('.png')).convert('RGBA'); art=art.crop(art.getchannel('A').point(lambda v: 255 if v>12 else 0).getbbox()); art.thumbnail((144,144),Image.LANCZOS)
icon=Image.new('RGBA',(152,152)); icon.alpha_composite(art,((152-art.width)//2,(152-art.height)//2))
icon.save(Path(__file__).resolve().parents[2]/'public/ui/home-k7/glyphs/chat.webp',quality=91,method=6)
