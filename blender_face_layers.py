"""Render hero01 with independent eye and mouth layers and a blink key."""
import bpy
from pathlib import Path

root=Path(__file__).parent
ENABLE_EXPERIMENTAL_FACE_LAYERS=False
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=512,288,100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=96
scene.world=bpy.data.worlds.new('KADR Face World');scene.world.color=(.03,.04,.08)

def layer(name,path,z):
    bpy.ops.mesh.primitive_plane_add(size=2,location=(0,0,z))
    obj=bpy.context.object;obj.name=name
    # The source views are portrait (461x887). Keep every layer on the same
    # aspect ratio so facial pixels land on the same coordinates as the body.
    obj.scale=(461/887,1.0,1.0)
    mat=bpy.data.materials.new(name+'_material');mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links;nodes.clear()
    out=nodes.new('ShaderNodeOutputMaterial');shader=nodes.new('ShaderNodeBsdfPrincipled');tex=nodes.new('ShaderNodeTexImage')
    tex.image=bpy.data.images.load(str(path));links.new(tex.outputs['Color'],shader.inputs['Base Color']);links.new(tex.outputs['Alpha'],shader.inputs['Alpha']);links.new(shader.outputs['BSDF'],out.inputs['Surface'])
    try: mat.surface_render_method='DITHERED'
    except Exception: pass
    obj.data.materials.append(mat)
    return obj

base=layer('hero01_front',root/'characters/hero01/front.png',0)
if ENABLE_EXPERIMENTAL_FACE_LAYERS:
    eyes_open=layer('hero01_eyes_open',root/'characters/hero01/layers/eyes_open.png',.02)
    eyes_closed=layer('hero01_eyes_closed',root/'characters/hero01/layers/eyes_closed.png',.03)
    mouth=layer('hero01_mouth_A',root/'characters/hero01/layers/mouth_A.png',.04)
    for obj in (eyes_open,mouth):
        obj.hide_render=False;obj.keyframe_insert('hide_render',frame=1);obj.keyframe_insert('hide_render',frame=96)
    eyes_closed.hide_render=True;eyes_closed.keyframe_insert('hide_render',frame=1)
    eyes_closed.hide_render=False;eyes_closed.keyframe_insert('hide_render',frame=49)
    eyes_closed.hide_render=True;eyes_closed.keyframe_insert('hide_render',frame=55)
scene.camera=None
bpy.ops.object.camera_add(location=(0,0,5));scene.camera=bpy.context.object;scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=2.6
for frame,name in ((40,'face_open'),(51,'face_closed'),(70,'face_after_blink')):
    scene.frame_set(frame);scene.render.filepath=str(root/f'{name}.png');bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'face_layers_scene.blend'))
