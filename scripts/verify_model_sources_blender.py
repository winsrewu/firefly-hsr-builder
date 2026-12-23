import bpy, sys, numpy as np
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from ff_model_sources import select_models
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
recs=select_models(args or None)
if not recs:
    print('MODEL_SOURCE_VERIFY_SKIP no FBX input supplied/found'); raise SystemExit(0)
EXPECT={'body':(17657,22249),'face':(4106,4206),'face_mask':(114,56),'hair':(5015,6430)}
snaps=[]
for rec in recs:
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=rec['path'])
    meshes=sorted([o for o in bpy.data.objects if o.type=='MESH'],key=lambda o:o.name.lower())
    assert len(meshes)==4, [o.name for o in meshes]
    snap={}
    for o in meshes:
        me=o.data; key=o.name.lower(); assert key in EXPECT, key
        assert (len(me.vertices),len(me.polygons))==EXPECT[key], (key,len(me.vertices),len(me.polygons))
        P=np.array([(o.matrix_world@v.co)[:] for v in me.vertices],np.float32)
        F=np.array([list(p.vertices) for p in me.polygons],np.int32)
        C=np.empty(len(me.loops)*4,np.float32); me.color_attributes[0].data.foreach_get('color',C); C=C.reshape(-1,4)
        UV=np.array([me.uv_layers.active.data[li].uv[:] for li in range(len(me.loops))],np.float32)
        snap[key]=(P,F,UV,C)
    ar=next(o for o in bpy.data.objects if o.type=='ARMATURE'); assert len(ar.data.bones)==313
    snaps.append(snap); print('MODEL_SOURCE_VERIFY',rec['id'],'meshes=4','bones=313','shape_ok=True')
if len(snaps)>1:
    for key in EXPECT:
        for j,(x,y) in enumerate(zip(snaps[0][key],snaps[1][key])):
            assert np.array_equal(x,y), (key,j)
    print('MODEL_SOURCE_COMPAT_OK',len(recs),'identical_geometry_and_colors=True')
else:
    print('MODEL_SOURCE_COMPAT_OK 1 single_source_shape_checked')