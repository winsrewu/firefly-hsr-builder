import bpy,os,numpy as np
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); fp=os.path.join(B,'textures','FF_HSR_FaceMap_W168_SDF_RG.png')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); sc=bpy.context.scene; old=bpy.data.images.get('FF_HSR_FaceMap_W168_SDF_RG'); new=bpy.data.images.load(fp,check_existing=False); new.colorspace_settings.name='Non-Color'; new.pack(); w,h=new.size; a=np.empty(w*h*4,np.float32); new.pixels.foreach_get(a); q=a.reshape(h,w,4); print('NEWSTATS',fn,float(q[:,:,0].max()),float(q[:,:,1].max()),float(q[h//2,w//2,0]),float(q[h//2,w//2,1]))
    hit=0
    for m in bpy.data.materials:
        if not m.use_nodes: continue
        for n in m.node_tree.nodes:
            if n.type=='TEX_IMAGE' and n.image==old: n.image=new; hit+=1; print('SWAPNODE',fn,m.name,n.name)
    print('HITS',fn,hit)
    if old: old.name='FF_HSR_FaceMap_W168_SDF_RG_BLANK_OLD'; old.user_clear(); bpy.data.images.remove(old) if old.users==0 else None
    new.name='FF_HSR_FaceMap_W168_SDF_RG'; sc.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True); print('V15_SAVED',fn)
print('DONE')