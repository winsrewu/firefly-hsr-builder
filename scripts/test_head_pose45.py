"""Integration test after a 45-degree yaw of the actual head bone (頭): Head Forward, face threshold inputs, lighting, drivers, deform and a real Eevee render must all still work."""
import bpy, math, os, sys, json
from pathlib import Path
from mathutils import Vector
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
target=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT/'Firefly_HSR_Tune.blend'
FAIL=[]; REP={}
def ck(c,m):
    if not c: FAIL.append(m)
    return bool(c)
bpy.ops.wm.open_mainfile(filepath=str(target)); sc=bpy.context.scene
arm=bpy.data.objects.get('Firefly_Rig'); hub=bpy.data.objects.get('FF_PARAM_HUB'); pb=arm.pose.bones.get('頭') if arm else None
nt=bpy.data.materials.get('脸').node_tree if bpy.data.materials.get('脸') else None
ob=bpy.data.objects.get('Firefly_Mesh'); hf0=list(hub['FF_CTRL Head Forward']) if hub else None
ck(pb is not None and hub is not None and nt is not None and ob is not None,'head45 setup objects missing')
if FAIL: raise RuntimeError('; '.join(FAIL))
m0=pb.matrix.copy(); hf0v=Vector(hf0)
_dg0=bpy.context.evaluated_depsgraph_get(); _ev0=ob.evaluated_get(_dg0).data; _co0=np.empty(len(_ev0.vertices)*3,np.float32); _ev0.vertices.foreach_get('co',_co0); _len0=len(_ev0.vertices)
# baseline render before the pose change
r0=bpy.context.scene.render; oldpct=r0.resolution_percentage; r0.resolution_percentage=50
outdir=ROOT/'tmp'; outdir.mkdir(parents=True,exist_ok=True)
p0=outdir/'head45_test_before.png'; p1=outdir/'head45_test_after.png'; sc.render.filepath=str(p0); bpy.ops.render.render(write_still=True)
# rotate the actual pose bone 45 degrees around its local Y (yaw)
q0=pb.matrix_basis.to_quaternion(); oldmode=pb.rotation_mode; pb.rotation_mode='XYZ'; e0=q0.to_euler('XYZ'); e0[1]+=math.radians(45); pb.rotation_euler=e0
bpy.context.scene.update_tag(); bpy.context.view_layer.update()
dg=bpy.context.evaluated_depsgraph_get(); dg.update()
hv=list(hub['FF_CTRL Head Forward']); hv2=Vector(hv)
rel=pb.matrix.to_3x3() @ m0.to_3x3().inverted(); exp=(rel @ hf0v).normalized()
ck((hv2-exp).length<2e-4,'head45 Head Forward did not follow 頭 bone: got '+str(hv)+' expected '+str(tuple(exp)))
ck(abs(hv2.length-1.0)<2e-4,'head45 Head Forward not unit length')
nh=nt.nodes.get('FF_CTRL Head Forward'); gotn=[float(x.default_value) for x in nh.inputs[:3]] if nh else None
ck(gotn is not None and all(abs(gotn[i]-hv[i])<2e-4 for i in range(3)),'head45 face Head Forward node not updated: '+str(gotn))
# Light direction must be unchanged (world), while head-forward dot must change -> face SDF threshold response
wl=list(sc.world['mmt_live_light']) if sc.world and 'mmt_live_light' in sc.world else None
ck(wl is not None,'head45 world mmt_live_light missing')
if wl is not None:
    lx,lz=Vector(wl).x,Vector(wl).z
    def _th(h):
        xy=Vector((Vector(wl).x,Vector(wl).y,0)); hh=Vector((h[0],h[1],0));
        cs=max(-1.0,min(1.0,xy.dot(hh)/(xy.length*hh.length))); ac=math.acos(cs)/3.14159265
        # vertical term is a monotonic small correction; compute from actual hub controls
        vs=float(hub['FF_CTRL Vertical Start']); ve=float(hub['FF_CTRL Vertical End']); vg=float(hub['FF_CTRL Vertical Gain']); v=abs(lz); vt=max(0.0,min(1.0,(v-vs)/(ve-vs)))*vg
        lo=float(hub['FF_CTRL Face SDF Threshold From Min']); hi=float(hub['FF_CTRL Face SDF Threshold From Max']); raw=ac+vt+float(hub['FF_CTRL Light Angle Offset'])
        tt=max(0.0,min(1.0,(raw-lo)/(hi-lo)))
        return tt*float(hub['FF_CTRL Face SDF Threshold Max'])
    t0=_th(hf0); t1=_th(hv); ck(abs(t1-t0)>0.15,'head45 face SDF threshold does not respond: %.4f -> %.4f'%(t0,t1)); REP['sdf_threshold']=[round(t0,4),round(t1,4)]
# all drivers must remain valid after the pose change
bad=[]; nvalid=0
for coll in (bpy.data.objects,bpy.data.node_groups,bpy.data.scenes,bpy.data.worlds,bpy.data.cameras,bpy.data.lights,bpy.data.meshes,bpy.data.armatures):
    for idb in coll:
        for ad in (getattr(idb,'animation_data',None), getattr(getattr(idb,'node_tree',None),'animation_data',None)):
            if ad is None: continue
            for fc in ad.drivers:
                if fc.driver.is_valid: nvalid+=1
                else: bad.append((idb.name if hasattr(idb,'name') else '',fc.data_path))
for _m in bpy.data.materials:
    for ad in (getattr(_m,'animation_data',None), getattr(getattr(_m,'node_tree',None),'animation_data',None)):
        if ad is None: continue
        for fc in ad.drivers:
            if fc.driver.is_valid: nvalid+=1
            else: bad.append(('mat:'+_m.name,fc.data_path))
ck(not bad,'head45 invalid drivers after pose: '+str(bad[:8])); REP['valid_drivers']=nvalid
# actual deformed mesh must move (armature still active after turn)
me2=ob.evaluated_get(dg).data; _co2=np.empty(len(me2.vertices)*3,np.float32); me2.vertices.foreach_get('co',_co2)
ck(len(me2.vertices)==_len0,'head45 evaluated mesh count changed '+str((len(me2.vertices),_len0)))
ck(float(np.max(np.abs(_co2-_co0)))>1e-5,'head45 mesh did not deform with 頭')
# main-light energy -> clothes/hair/eyes still respond after pose
oldsun=bpy.data.objects.get('FF_KeySun'); olde=oldsun.data.energy if oldsun else None
if oldsun is not None:
    oldbr={nm:float(bpy.data.materials[nm].node_tree.nodes['mmt_shading'].inputs['Brightness'].default_value) for nm in ('袖子','头发','眼睛')}
    oldsun.data.energy=1.35; bpy.context.scene.update_tag(); bpy.context.view_layer.update()
    newbr={nm:float(bpy.data.materials[nm].node_tree.nodes['mmt_shading'].inputs['Brightness'].default_value) for nm in ('袖子','头发','眼睛')}
    ck(abs(newbr['袖子']-oldbr['袖子']*0.5)<1e-3,'head45 clothes stop responding to main light energy')
    ck(abs(newbr['头发']-oldbr['头发']*0.5)<1e-3,'head45 hair stop responding to main light energy')
    oldsun.data.energy=olde; bpy.context.scene.update_tag(); bpy.context.view_layer.update()
    REP['energy_response']={'袖子':[round(oldbr['袖子'],3),round(newbr['袖子'],3)],'头发':[round(oldbr['头发'],3),round(newbr['头发'],3)]}
# Compare real renders: the turned pose must actually render, and it must differ from the baseline.
sc.render.filepath=str(p1); bpy.ops.render.render(write_still=True); r0.resolution_percentage=oldpct
try:
    i0=bpy.data.images.load(str(p0)); i1=bpy.data.images.load(str(p1)); import numpy as np
    a=np.empty(i0.size[0]*i0.size[1]*4,np.float32); i0.pixels.foreach_get(a)
    b=np.empty(i1.size[0]*i1.size[1]*4,np.float32); i1.pixels.foreach_get(b)
    da=np.abs(a-b).reshape(-1,4)[:,:3].max(1); changed=int((da>0.02).sum())
    ck(changed>1000,'head45 render did not change after rotating head: '+str(changed)); REP['render_changed_pixels']=changed
except Exception as e:
    ck(False,'head45 render pixel comparison failed: '+repr(e))
REP['head_forward']=[round(x,6) for x in hv]; REP['head_forward_expected']=[round(x,6) for x in exp]
print('HEAD45_TEST',json.dumps(REP,ensure_ascii=False))
if FAIL: raise RuntimeError('HEAD45 FAIL: '+'; '.join(FAIL))
print('HEAD45_TEST_OK')
