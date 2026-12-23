"""Regression: FF_EyeShadow must carry all Firefly_Mesh facial shape keys and follow their values. """
import bpy, sys, json
from pathlib import Path
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
target=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT/'Firefly_HSR_Tune.blend'
FAIL=[]; REP={}
def ck(c,m):
    if not c: FAIL.append(m)
    return bool(c)
bpy.ops.wm.open_mainfile(filepath=str(target)); sc=bpy.context.scene
src=bpy.data.objects.get('Firefly_Mesh'); es=bpy.data.objects.get('FF_EyeShadow')
ck(src is not None and es is not None,'eyeshadow shapekey test objects missing')
if FAIL: raise RuntimeError('; '.join(FAIL))
meta=json.loads((ROOT/'tmp'/'eyeshadow_from_pmx.json').read_text(encoding='utf-8'))
vi=meta.get('source_vertex_indices') or []; ck(len(vi)==54,'eyeshadow metadata source_vertex_indices missing/not54')
# The main view layer excludes FF | EYE_SHADOW for the compositor; temporarily include it so the EyeShadow shape-key drivers evaluate in this context.
mvl=sc.view_layers['ViewLayer']; eslc=next((lc for lc in mvl.layer_collection.children if lc.collection is bpy.data.collections.get('FF | EYE_SHADOW')),None)
ck(eslc is not None,'FF | EYE_SHADOW layer collection missing')
if eslc is not None: eslc.exclude=False; bpy.context.view_layer.update()
mkeys=src.data.shape_keys.key_blocks if src.data.shape_keys else []
ekeys=es.data.shape_keys.key_blocks if es.data.shape_keys else []
ck(len(mkeys)>10 and [k.name for k in mkeys]==[k.name for k in ekeys],'EyeShadow shape-key names/order do not mirror Firefly_Mesh')
if len(mkeys)==len(ekeys) and ekeys:
    # 1) all copied shape-key vertex data must match the source PMX snapshot
    maxdata=0.0
    for kd,ek in zip(meta.get('shape_keys',[]),ekeys):
        ck(kd['name']==ek.name,'metadata shape-key order mismatch: %s vs %s'%(kd.get('name'),ek.name))
        if kd.get('co') and len(kd['co'])==54:
            a=np.array(kd['co'],np.float32); b=np.empty(54*3,np.float32); ek.data.foreach_get('co',b); maxdata=max(maxdata,float(np.abs(a-b.reshape(54,3)).max()))
    ck(maxdata<1e-5,'EyeShadow shape-key vertex data differs from source: %.6g'%maxdata); REP['max_shape_data_error']=round(maxdata,7)
    # 2) every non-Basis key value driver must follow Firefly_Mesh
    bad=[]; changed=0
    for mk in mkeys:
        if mk.name=='Basis': continue
        old=mk.value; mk.value=0.5; bpy.context.view_layer.update()
        ev=ekeys[mk.name].value
        if abs(ev-0.5)>1e-4: bad.append((mk.name,round(float(ev),4)))
        else: changed+=1
        mk.value=old; bpy.context.view_layer.update()
    ck(not bad,'EyeShadow shape-key values do not follow Firefly_Mesh: %s'%bad[:8]); REP['following_keys']=changed
    # 3) evaluated deformation must move with the source blink shape key
    bl=mkeys.get('まばたき'); ck(bl is not None,'blink shape key missing')
    if bl is not None and 'まばたき' in ekeys:
        old=bl.value; bl.value=0.0; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
        a0=np.empty(54*3,np.float32); es.evaluated_get(dg).data.vertices.foreach_get('co',a0); a0=a0.reshape(54,3).copy()
        bl.value=0.5; bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get(); dg.update()
        a1=np.empty(54*3,np.float32); es.evaluated_get(dg).data.vertices.foreach_get('co',a1); a1=a1.reshape(54,3).copy()
        # expected from metadata: 0.5 * (blink-basis)
        basis=np.array(meta['shape_keys'][0]['co'],np.float32); blink=np.array(meta['shape_keys'][mkeys.find('まばたき')]['co'],np.float32)
        exp=0.5*(blink-basis); err=float(np.abs((a1-a0)-exp).max()); move=float(np.abs(a1-a0).max())
        ck(err<2e-5 and move>1e-4,'EyeShadow evaluated deform does not match blink: err %.6g move %.6g'%(err,move)); REP['blink_eval_error']=round(err,7); REP['blink_eval_max_delta']=round(move,6)
        bl.value=old; bpy.context.view_layer.update()
print('EYESHADOW_SHAPEKEY_TEST',json.dumps(REP,ensure_ascii=False))
if FAIL: raise RuntimeError('EYESHADOW_SHAPEKEY_FAIL: '+ '; '.join(FAIL))
print('EYESHADOW_SHAPEKEY_TEST_OK')
