import bpy,os,sys,importlib,numpy as np
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register(); ms=importlib.import_module('miku_miku_toon.mmt_shading')
# build official FaceMap alpha -> MMT R/G SDF once from the provided in-game texture
src=bpy.data.images.load(os.path.join(BASE,'textures','W_168_Miss_FaceMap_00.png')); w,h=src.size; arr=np.empty(w*h*4,np.float32); src.pixels.foreach_get(arr); alpha=arr.reshape(h,w,4)[:,:,3].copy(); out=np.zeros((h,w,4),np.float32); out[:,:,0]=alpha; out[:,:,1]=alpha[:,::-1]; out[:,:,3]=1.0
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); mm.register(); sc=bpy.context.scene
    old=bpy.data.images.get('mmt_face_sdf_流萤3.0_mesh'); new=bpy.data.images.get('FF_HSR_FaceMap_W168_SDF_RG')
    if new is None:
        new=bpy.data.images.new('FF_HSR_FaceMap_W168_SDF_RG',w,h,alpha=True,float_buffer=False); new.colorspace_settings.name='Non-Color'
    new.pixels.foreach_set(out.ravel()); new.colorspace_settings.name='Non-Color'
    # save a copy in the project textures so it is inspectable, then pack
    new.filepath_raw=os.path.join(BASE,'textures','FF_HSR_FaceMap_W168_SDF_RG.png'); new.file_format='PNG'; new.save(); new.pack()
    hits=0
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image==old: n.image=new; hits+=1; print('SWAP',fn,m.name,n.name)
    print('SWAP_COUNT',fn,hits)
    if old and old.users==0: bpy.data.images.remove(old); print('REMOVED_OLD_MMT_SDF',fn)
    # Eye-through is wired; make it a bit clearer (default 0.4 -> 0.65) and keep live preview flag
    try:
        sc.mmt_see_through=.65; sc.mmt_see_preview=True; print('SEETHROUGH_SET',fn,sc.mmt_see_through)
    except Exception as e: print('SEE_SET_ERR',e)
    try: ms._write_light(sc)
    except Exception as e: print('WRITE_ERR',e)
    sc['ff_v11_face_sdf']='Official W_168_Miss_FaceMap_00 alpha SDF, R=alpha G=mirrored U, packed as FF_HSR_FaceMap_W168_SDF_RG'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('V11_SAVED',fn)
print('DONE')