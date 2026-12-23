import bpy,os
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'refs_v7','mmt_fix.blend'))
sc=bpy.context.scene; ob=bpy.data.objects['流萤3.0_mesh']; arm=ob.parent
keep={ob.name,arm.name,'FF_KeySun'}
for o in list(bpy.data.objects):
    if o.name not in keep: bpy.data.objects.remove(o,do_unlink=True)
for c in list(bpy.data.collections): bpy.data.collections.remove(c)
fire=bpy.data.collections.new('FF | Firefly'); sc.collection.children.link(fire)
for o in list(bpy.data.objects):
    for c in list(o.users_collection): c.objects.unlink(o)
    fire.objects.link(o)
ob.name='Firefly_Mesh'; ob.data.name='Firefly_Mesh'; arm.name='Firefly_Rig'; arm.data.name='Firefly_Rig'
sc.use_nodes=False; sc.compositing_node_group=None; sc.camera=None; sc.render.use_stamp=False; sc.view_settings.exposure=0.8; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'
for im in bpy.data.images:
    if im.source=='FILE' and im.users>0 and not im.packed_file: im.pack()
txt=bpy.data.texts.get('FF_LOOKDEV_README') or bpy.data.texts.new('FF_LOOKDEV_README'); txt.clear(); txt.write('FIREFLY V7 Lookdev (A-pose) — MikuMikuToon 4.3.4 (BVan, GPL-3.0-or-later) one-click toon shading + auto baked Face SDF. Sun light FF_KeySun drives Shadow Toon. Standard / Exposure +0.8. Original PMX textures + mc1/mc3/toon2/toon3. No stage.')
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'Firefly_HSR_Lookdev.blend'),compress=True); print('LOOKDEV_V7_APOSE_SAVED')