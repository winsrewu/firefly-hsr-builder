import bpy,os,numpy as np
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=os.path.join(B,'textures'); src=bpy.data.images.load(os.path.join(T,'FF_HSR_FaceMap_W168_SDF_RG.png')); w,h=src.size; a=np.empty(w*h*4,np.float32); src.pixels.foreach_get(a); A=a.reshape(h,w,4).copy()
def boxblur(x,r=2):
    x=np.pad(x,((0,0),(r,r)),mode='edge'); c=np.cumsum(x,axis=1); x=(c[:,2*r:]-c[:,:-2*r])/(2*r); x=x[:,:x.shape[1]]; x=np.pad(x,((r,r),(0,0)),mode='edge'); c=np.cumsum(x,axis=0); x=(c[2*r:,:]-c[:-2*r,:])/(2*r); return x[:x.shape[0],:].astype(np.float32)
for c in (0,1): A[:,:,c]=boxblur(A[:,:,c],2)
im=bpy.data.images.new('FF_HSR_FaceMap_W168_SDF_RG_Soft',w,h,alpha=True); im.colorspace_settings.name='Non-Color'; im.pixels.foreach_set(A.ravel()); im.filepath_raw=os.path.join(T,'FF_HSR_FaceMap_W168_SDF_RG_Soft.png'); im.file_format='PNG'; im.save(); im.pack(); print('SOFT_IMG_SAVED')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; old=nt.nodes['mmt_face_sdf'].image; new=bpy.data.images.load(os.path.join(T,'FF_HSR_FaceMap_W168_SDF_RG_Soft.png'),check_existing=False); new.colorspace_settings.name='Non-Color'; new.pack(); nt.nodes['mmt_face_sdf'].image=new; nt.nodes['mmt_face_sdf'].image.name='FF_HSR_FaceMap_W168_SDF_RG_Soft'
    # add 0.012-wide smoothstep on the dynamic threshold
    sr=nt.nodes['V19 SDF Selected Channel']; th=nt.nodes['V28 Face SDF Threshold + Offset']
    lo=nt.nodes.new('ShaderNodeMath'); lo.name='V29 Face SDF Low'; lo.operation='SUBTRACT'; nt.links.new(th.outputs[0],lo.inputs[0]); lo.inputs[1].default_value=.006
    hi=nt.nodes.new('ShaderNodeMath'); hi.name='V29 Face SDF High'; hi.operation='ADD'; nt.links.new(th.outputs[0],hi.inputs[0]); hi.inputs[1].default_value=.006
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.name='V29 Face SDF Soft Hard Mask'; mr.interpolation_type='SMOOTHSTEP'; mr.clamp=True; nt.links.new(sr.outputs[0],mr.inputs['Value']); nt.links.new(lo.outputs[0],mr.inputs['From Min']); nt.links.new(hi.outputs[0],mr.inputs['From Max']); mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0; nt.links.new(mr.outputs[0],nt.nodes['V28 Face SDF Dynamic Mix'].inputs['Fac']); print('V29_MASK',fn)
    bpy.context.scene.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')