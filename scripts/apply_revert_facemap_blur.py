import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=os.path.join(B,'textures')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; old=nt.nodes['mmt_face_sdf'].image; new=bpy.data.images.load(os.path.join(T,'FF_HSR_FaceMap_W168_SDF_RG.png'),check_existing=False); new.colorspace_settings.name='Non-Color'; new.pack(); nt.nodes['mmt_face_sdf'].image=new; new.name='FF_HSR_FaceMap_W168_SDF_RG'; print('RESTORED_ORIGINAL_FACEMAP',fn)
    for im in list(bpy.data.images):
        if im.name.startswith('FF_HSR_FaceMap_W168_SDF_RG_Soft'): bpy.data.images.remove(im); print('removed_soft')
    bpy.context.scene.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')