"""Live EYE-THROUGH sync test: shared Firefly_Mesh data + Geometry Nodes material filters must follow shape keys and direct vertex edits."""
import bpy, sys, json, numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
target=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT/'Firefly_HSR_Tune.blend'
FAIL=[]; REP={}
def ck(c,m):
    if not c: FAIL.append(m)
    return bool(c)
def evmesh(ob): return ob.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
def evcoords(ob):
    me=evmesh(ob); a=np.empty(len(me.vertices)*3,np.float32); me.vertices.foreach_get('co',a); return a.reshape(-1,3)
bpy.ops.wm.open_mainfile(filepath=str(target)); sc=bpy.context.scene
src=bpy.data.objects.get('Firefly_Mesh'); ev=bpy.data.objects.get('FF_ET_EYE'); blk=bpy.data.objects.get('FF_ET_BLOCK')
ck(src is not None and ev is not None and blk is not None,'eyethrough sync objects missing')
if FAIL: raise RuntimeError('; '.join(FAIL))
ck(ev.data is src.data and blk.data is src.data,'EyeThrough does not share Firefly_Mesh data')
ck(ev.modifiers.get('FF_EyeThrough_LiveMask') is not None and blk.modifiers.get('FF_EyeThrough_LiveMask') is not None,'EyeThrough live mask modifier missing')
# EyeThrough collection is excluded from the main layer; include it temporarily for dependency-graph evaluation.
mainvl=next((v for v in sc.view_layers if v.name!='FF_EyeThrough'),None); evlc=next((lc for lc in mainvl.layer_collection.children if lc.name=='FF | EYE_THROUGH'),None) if mainvl else None
ck(evlc is not None,'FF | EYE_THROUGH layer collection missing')
if evlc is not None: evlc.exclude=False
bpy.context.view_layer.update()
me=evmesh(ev); ck(len(me.polygons)==1496,'EyeThrough evaluated face count changed: '+str(len(me.polygons)))
evm={ev.material_slots[p.material_index].material.name for p in me.polygons if ev.material_slots[p.material_index].material}
ck(evm=={'眼睛','眼白','眉毛','表情'},'EyeThrough evaluated materials wrong: '+repr(sorted(evm)))
c0=evcoords(ev)
# 1) shape-key change on the shared data must move the evaluated eye-through geometry
sk=src.data.shape_keys.key_blocks.get('まばたき') if src.data.shape_keys else None
ck(sk is not None,'まばたき shape key missing')
if sk is not None:
    old=sk.value; sk.value=0.5; bpy.context.view_layer.update(); c1=evcoords(ev)
    dm=float(np.max(np.abs(c1-c0))); ck(dm>1e-3,'EyeThrough did not follow shape key: max delta %.6g'%dm); REP['shapekey_max_delta']=round(dm,5)
    sk.value=old; bpy.context.view_layer.update()
# 2) direct mesh vertex edit on the shared data must move the evaluated eye-through geometry
base=evcoords(ev)
eyeidx={i for i,s in enumerate(src.material_slots) if s.material and s.material.name in ('眼睛','眼白','眉毛','表情')}
poly=next((p for p in src.data.polygons if p.material_index in eyeidx),None); ck(poly is not None,'no eye polygon')
if poly is not None:
    vi=poly.vertices[0]; kbasis=src.data.shape_keys.key_blocks['Basis'] if src.data.shape_keys else None; tk=kbasis or src.data; oldco=tk.data[vi].co.copy(); tk.data[vi].co.x+=0.01; src.data.update(); bpy.context.view_layer.update()
    c2=evcoords(ev); dm2=float(np.max(np.abs(c2-base))); ck(dm2>1e-4,'EyeThrough did not follow direct vertex edit: max delta %.6g'%dm2); REP['vertex_edit_max_delta']=round(dm2,5)
    tk.data[vi].co=oldco; src.data.update(); bpy.context.view_layer.update()
if evlc is not None: evlc.exclude=True
print('EYETHROUGH_SYNC_TEST',json.dumps(REP,ensure_ascii=False))
if FAIL: raise RuntimeError('EYETHROUGH_SYNC_FAIL: '+'; '.join(FAIL))
print('EYETHROUGH_SYNC_TEST_OK')
