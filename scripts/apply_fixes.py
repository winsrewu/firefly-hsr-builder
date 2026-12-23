import bpy,bmesh,sys,os,importlib
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
path=argv[0] if argv else os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),'Firefly_HSR_Toon.blend')
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register()
bpy.ops.wm.open_mainfile(filepath=path); mm.register(); sc=bpy.context.scene; ob=bpy.data.objects['Firefly_Mesh']; me=ob.data
mi=next(i for i,s in enumerate(ob.material_slots) if s.material and s.material.name=='眼睛1')
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); fs=[f for f in bm.faces if f.material_index==mi and f.calc_center_median().z>1.4]; bmesh.ops.delete(bm,geom=fs,context='FACES'); bm.to_mesh(me); bm.free(); me.update(); print('V8_EYE_BAND_DELETED',len(fs))
for mod in ob.modifiers:
    if mod.type=='SOLIDIFY': mod.thickness=0.00085; print('V8_OUTLINE_THICKNESS',mod.thickness)
m=bpy.data.materials.get('脖饰'); g=next((n for n in m.node_tree.nodes if n.type=='GROUP' and n.node_tree and n.node_tree.name=='MikuMikuToon_Shading'),None)
if g: g.inputs['Shadow SSS'].default_value=0.0; print('V8_COLLAR_SSS_OFF')
try: sc.mmt_shadow_softness=0.25
except Exception as e: print('V8_SOFT_ERR',e)
try: sc.eevee.shadow_ray_count=4; sc.eevee.shadow_step_count=12
except Exception as e: print('V8_RAY_ERR',e)
sc.view_settings.exposure=0.8; sc.render.use_stamp=False
ob['ff_v8']='Eye white band faces removed (50); outline 0.00085; 脖饰 Shadow SSS 0; mmt_shadow_softness 0.25; shadow rays 4/12.'
bpy.ops.wm.save_as_mainfile(filepath=path,compress=True); print('V8_SAVED',path)