import bpy,sys,os,math,traceback
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'scripts')); import stage_scene as S
bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'refs_v7','mmt_fix.blend'))
scene=bpy.context.scene; ob=bpy.data.objects['流萤3.0_mesh']; arm=ob.parent; print('ARM',arm.name)
keep={ob.name,arm.name,'FF_KeySun'}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o,do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
fire=bpy.data.collections.new('FF | Firefly'); scene.collection.children.link(fire)
for o in bpy.data.objects:
    for c in list(o.users_collection): c.objects.unlink(o)
    fire.objects.link(o)
ob.name='Firefly_Mesh'; ob.data.name='Firefly_Mesh'; arm.name='Firefly_Rig'; arm.data.name='Firefly_Rig'
arm['ff_notes']='V7: MikuMikuToon 4.3.4 one-click shading + auto-baked face SDF; PMX culling restored, hidden skirt lining removed; FF_KeySun drives the toon terminator.'
ob['ff_notes']='V7: MikuMikuToon 4.3.4 materials (MikuMikuToon_Shading, face SDF bake) with PMX culling restored; exposure adjusted; no hand-painted texture.'
S.COLL=bpy.data.collections.new('FF | Stage'); scene.collection.children.link(S.COLL)
S.setup_render(); S.CAM=S.setup_camera(); S.pose_firefly(); mats=S.build_stage_materials(); S.build_environment(mats); S.build_particles_fixed(mats); S.build_wings(); S.setup_compositor()
scene.view_settings.exposure=0.8
scene.render.filepath='//renders/hero.png'; scene.render.resolution_x=1440; scene.render.resolution_y=1800
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'stage_scene_v7.blend')); print('STAGE_V7_SAVED',len(bpy.data.objects),len(bpy.data.materials))