"""Create the 96-frame technical 3D comparison scene for KADR."""
import bpy
from mathutils import Vector
from pathlib import Path

bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=512,288,100
scene.render.fps=24
scene.frame_start,scene.frame_end=1,96
scene.render.image_settings.file_format='PNG'
scene.render.filepath=str(Path(__file__).parent/'blender_compare_')

def cube(name, location, scale, color=(.18,.32,.65,1)):
    bpy.ops.mesh.primitive_cube_add(location=location)
    obj=bpy.context.object;obj.name=name;obj.scale=scale
    mat=bpy.data.materials.new(name+'Material');mat.diffuse_color=color;obj.data.materials.append(mat)
    return obj
def sphere(name, location, scale, color=(.8,.65,.5,1)):
    bpy.ops.mesh.primitive_uv_sphere_add(segments=16, ring_count=8, location=location)
    obj=bpy.context.object;obj.name=name;obj.scale=scale
    mat=bpy.data.materials.new(name+'Material');mat.diffuse_color=color;obj.data.materials.append(mat)
    return obj

body=cube('KADR_Hero_Body',(0,0,1.0),(.38,.22,.75))
head=sphere('KADR_Hero_Head',(0,0,2.0),(.48,.38,.55))
arm=sphere('KADR_Hero_Arm',(0,-.02,1.05),(.14,.14,.62),(.2,.35,.8,1))
arm.parent=body;arm.location=(.55,0,.1)
head.keyframe_insert('rotation_euler',frame=1,index=2)
head.keyframe_insert('rotation_euler',frame=24,index=2)
head.rotation_euler[2]=0.0;head.keyframe_insert('rotation_euler',frame=60,index=2)
head.rotation_euler[2]=0.6;head.keyframe_insert('rotation_euler',frame=96,index=2)
arm.rotation_euler[1]=0.0;arm.keyframe_insert('rotation_euler',frame=1,index=1)
arm.rotation_euler[1]=-.45;arm.keyframe_insert('rotation_euler',frame=48,index=1)
arm.rotation_euler[1]=0.0;arm.keyframe_insert('rotation_euler',frame=96,index=1)
cube('KADR_Ground',(0,0,0),(4,4,.05),(.06,.08,.12,1))
bpy.ops.object.camera_add(location=(0,-8,2.0),rotation=(1.42,0,0))
scene.camera=bpy.context.object
scene.camera.data.lens=52
bpy.ops.object.light_add(type='AREA', location=(-3,-4,5));bpy.context.object.data.energy=900;bpy.context.object.data.shape='DISK';bpy.context.object.data.size=5
bpy.ops.wm.save_as_mainfile(filepath=str(Path(__file__).parent/'blender_compare.blend'))
scene.frame_set(1);bpy.ops.render.render(write_still=True)
scene.render.filepath=str(Path(__file__).parent/'blender_compare_end.png');scene.frame_set(96);bpy.ops.render.render(write_still=True)
