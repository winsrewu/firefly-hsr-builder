"""Build the chosen official Avatar Hair source object from the user's own asset-tree FBX
plus the derived PMX-hair weight map (hair_weights_avatar_from_pmx.npz, weights only, no geometry).

Writes a minimal blend containing FF_AvatarHair_Chosen; this is used by apply_hair_fbx_swap.
"""
import bpy, sys, os, numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SCALE=1.0272001110130524

def args():
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    def get(k): return a[a.index(k)+1] if k in a else None
    return get('--asset-tree'),get('--hair-fbx'),get('--out'),get('--weights')

def main():
    tree,hair_fbx,out,weights=args(); tree=Path(tree).resolve() if tree else None; out=Path(out).resolve() if out else ROOT/'hair_fbx_rigged_source.blend'
    if hair_fbx is None:
        if tree is None: raise SystemExit('bootstrap_hair_source requires --asset-tree or --hair-fbx')
        matches=list(tree.rglob('Avatar_Firefly_00_Model_Chara.fbx')) or list(tree.rglob('*Firefly_00*.fbx'))
        if not matches: raise FileNotFoundError('no Firefly FBX under '+str(tree))
        hair_fbx=matches[0]
    weights=Path(weights).resolve() if weights else ROOT/'scripts'/'hair_weights_avatar_from_pmx.npz'
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=str(hair_fbx))
    src=bpy.data.objects.get('Hair')
    if src is None or len(src.data.vertices)!=5015 or len(src.data.polygons)!=6430:
        src=next((o for o in bpy.data.objects if o.type=='MESH' and len(o.data.vertices)==5015 and len(o.data.polygons)==6430), None)
    assert src is not None, 'FBX Hair 5015/6430 missing (role is chosen by geometry count, not object name)'
    me0=src.data; nv=len(me0.vertices); nf=len(me0.polygons)
    P=np.array([(src.matrix_world@v.co)[:] for v in me0.vertices],np.float64)*SCALE
    F=np.array([list(p.vertices) for p in me0.polygons],np.int32)
    R=np.array(src.matrix_world.to_3x3(),float)
    N=np.array([tuple(l.vector) for l in me0.corner_normals],np.float32) @ R.T
    u=me0.uv_layers[0]; uv=np.empty(len(u.data)*2,np.float32); u.data.foreach_get('uv',uv); UV=uv.reshape(-1,2)
    ca=me0.color_attributes[0]; C=np.empty(len(ca.data)*4,np.float32); ca.data.foreach_get('color',C); C=C.reshape(-1,4)
    print('HAIR_ARRAYS',nv,nf,N.shape,UV.shape,C.shape)
    me=bpy.data.meshes.new('FF_AvatarHair_ChosenMesh'); me.from_pydata(P.tolist(),[],F.tolist()); me.update()
    uvl=me.uv_layers.new(name='UVMap'); uvl.data.foreach_set('uv',UV.reshape(-1,2).ravel())
    me.polygons.foreach_set('use_smooth',np.ones(len(me.polygons),dtype=np.bool_)); me.update()
    col=me.color_attributes.new(name='Attribute',type='BYTE_COLOR',domain='CORNER'); col.data.foreach_set('color',C.reshape(-1,4).ravel())
    mh=bpy.data.materials.new('头发'); mo=bpy.data.materials.new('mmt_outline'); me.materials.append(mh); me.materials.append(mo)
    me.normals_split_custom_set([tuple(x) for x in N.reshape(-1,3)]); me.update()
    h=bpy.data.objects.new('FF_AvatarHair_Chosen',me); bpy.context.scene.collection.objects.link(h)
    # alpha vertex group first, then 142 bone groups, matching the accepted source order
    av=np.zeros(nv); ch=np.zeros(nv); CC=C.reshape(nf,3,4); FFx=F
    for j in range(3): np.add.at(av,FFx[:,j],CC[:,j,3]); np.add.at(ch,FFx[:,j],1)
    av/=ch; vg=h.vertex_groups.new(name='FF_AvatarHair_OutlineAlpha')
    for w in np.unique(np.round(av,4)): vg.add(np.where(np.round(av,4)==w)[0].tolist(),float(w),'REPLACE')
    Z=np.load(weights,allow_pickle=True); W=Z['W'].astype(np.float32); names=[str(x) for x in Z['names']]; print('HAIR_WEIGHTS',W.shape,len(names))
    for gi,nm in enumerate(names):
        vg=h.vertex_groups.new(name=nm); colw=W[:,gi]; nz=np.where(colw>1e-7)[0]
        if len(nz)==0: continue
        vals=np.round(colw[nz],7)
        for v in np.unique(vals): vg.add(nz[vals==v].tolist(),float(v),'REPLACE')
    am=h.modifiers.new('mmd_armature','ARMATURE')
    ol=h.modifiers.new('FF_AvatarHair_Outline','SOLIDIFY'); ol.thickness=0.0008500000112690032; ol.offset=1.0; ol.use_rim=False; ol.use_rim_only=False; ol.use_flip_normals=True; ol.use_even_offset=False; ol.use_quality_normals=False; ol.thickness_clamp=0.0; ol.thickness_vertex_group=0.0; ol.vertex_group='FF_AvatarHair_OutlineAlpha'; ol.invert_vertex_group=False; ol.material_offset=1; ol.material_offset_rim=0; ol.use_flat_faces=False; ol.use_thickness_angle_clamp=False
    h['ff_source']='FBX Hair (5015v/6430f), raw corner normals + vertex color alpha; weight map derived from PMX'; h['ff_scale']=SCALE
    bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True); print('HAIR_SOURCE_SAVED',out,'groups',len(h.vertex_groups),'mods',[(m.name,m.type) for m in h.modifiers])
if __name__=='__main__': main()