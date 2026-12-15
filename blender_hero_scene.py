"""Build a 2D cutout scene from hero01 reference views."""
import bpy
from pathlib import Path

root=Path(__file__).parent
views=[('front',1,32),('three_quarter',33,64),('profile',65,96)]
bpy.ops.wm.read_factory_settings(use_empty=True)
scene=bpy.context.scene
scene.render.engine='BLENDER_EEVEE'
scene.render.resolution_x,scene.render.resolution_y,scene.render.resolution_percentage=512,288,100
scene.render.fps=24;scene.frame_start=1;scene.frame_end=96
scene.render.image_settings.file_format='PNG'
scene.world=bpy.data.worlds.new('KADR World');scene.world.color=(.03,.04,.08)

for name,start,end in views:
    bpy.ops.mesh.primitive_plane_add(size=2, location=(0,0,1.3))
    obj=bpy.context.object;obj.name='hero01_'+name;obj.scale=(1.0,1.0,1.0)
    mat=bpy.data.materials.new('hero01_'+name+'_material');mat.use_nodes=True
    nodes=mat.node_tree.nodes;links=mat.node_tree.links
    nodes.clear();out=nodes.new('ShaderNodeOutputMaterial');shader=nodes.new('ShaderNodeBsdfPrincipled')
    image=nodes.new('ShaderNodeTexImage');image.image=bpy.data.images.load(str(root/'characters'/'hero01'/(name+'.png')))
    links.new(image.outputs['Color'],shader.inputs['Base Color']);links.new(shader.outputs['BSDF'],out.inputs['Surface'])
    obj.data.materials.append(mat)
    for frame in (1, start, end+1, 96):
        obj.hide_render=not(start<=frame<=end);obj.hide_viewport=obj.hide_render
        obj.keyframe_insert('hide_render',frame=frame);obj.keyframe_insert('hide_viewport',frame=frame)

bpy.ops.object.camera_add(location=(0,0,5),rotation=(0,0,0))
scene.camera=bpy.context.object;scene.camera.data.type='ORTHO';scene.camera.data.ortho_scale=2.6
scene.render.filepath=str(root/'hero_scene_front.png');scene.frame_set(1);bpy.ops.render.render(write_still=True)
scene.render.filepath=str(root/'hero_scene_three_quarter.png');scene.frame_set(48);bpy.ops.render.render(write_still=True)
scene.render.filepath=str(root/'hero_scene_profile.png');scene.frame_set(80);bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=str(root/'hero_scene.blend'))
