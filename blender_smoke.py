import bpy
from mathutils import Vector

bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.engine = 'BLENDER_EEVEE'
scene.render.resolution_x = 512
scene.render.resolution_y = 288
scene.render.resolution_percentage = 100
scene.render.fps = 24
scene.frame_start, scene.frame_end = 1, 24

# Minimal controllable test actor. This is a technical scene, not final art.
bpy.ops.mesh.primitive_uv_sphere_add(segments=24, ring_count=12, location=(0, 0, 1.7), scale=(.65, .5, .8))
head = bpy.context.object
head.name = 'KADR_Hero_Head'
bpy.ops.object.modifier_add(type='NODES') if False else None
head.rotation_euler = (0, 0, 0)
head.keyframe_insert('rotation_euler', frame=1, index=2)
head.rotation_euler[2] = 0.6
head.keyframe_insert('rotation_euler', frame=24, index=2)

bpy.ops.mesh.primitive_plane_add(size=20, location=(0, 0, 0))
plane = bpy.context.object
plane.name = 'KADR_Ground'

bpy.ops.object.camera_add(location=(0, -7, 2.2), rotation=(1.42, 0, 0))
camera = bpy.context.object
scene.camera = camera
scene.render.filepath = '//kadr_blender_smoke.png'
bpy.ops.wm.save_as_mainfile(filepath='//kadr_blender_smoke.blend')
bpy.ops.render.render(write_still=True)
