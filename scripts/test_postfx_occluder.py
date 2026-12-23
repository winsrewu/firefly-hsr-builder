"""Regression: a pure-color planar occluder in front of the character must shield it from every compositor post-effect (EyeThrough, EyeShadow, backgrounds)."""
import bpy, sys, json
from pathlib import Path
from mathutils import Matrix
import numpy as np
ROOT=Path(__file__).resolve().parents[1]
target=Path(sys.argv[sys.argv.index('--')+1]) if '--' in sys.argv else ROOT/'Firefly_HSR_Tune.blend'
FAIL=[]; REP={}
def ck(c,m):
    if not c: FAIL.append(m)
    return bool(c)
bpy.ops.wm.open_mainfile(filepath=str(target)); sc=bpy.context.scene; cam=sc.camera
ck(cam is not None and cam.data.type=='ORTHO','postfx occluder test needs the orthographic face camera')
ck(sc.render.use_compositing and sc.compositing_node_group is not None,'postfx occluder test needs active compositor')
if FAIL: raise RuntimeError('; '.join(FAIL))
# An emission plane facing the orthographic face camera, far enough in front of every character surface.
color=(0.12,0.55,0.33,1.0)
mat=bpy.data.materials.new('FF_TEST_SolidPlane'); mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
em=nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=color; em.inputs['Strength'].default_value=1.0; out=nt.nodes.new('ShaderNodeOutputMaterial'); nt.links.new(em.outputs[0],out.inputs['Surface'])
w=cam.data.ortho_scale*1.2; h=w*sc.render.resolution_y/sc.render.resolution_x
me=bpy.data.meshes.new('FF_TEST_SolidPlane_Mesh'); me.from_pydata([(-w,-h,0),(w,-h,0),(w,h,0),(-w,h,0)],[],[(0,1,2,3)]); me.materials.append(mat)
ob=bpy.data.objects.new('FF_TEST_SolidPlane',me); sc.collection.objects.link(ob)  # supported placement: scene-root collection, not the reserved FF | Firefly collection
ob.matrix_world=cam.matrix_world @ Matrix.Translation((0,0,-0.2)); ob.visible_shadow=False
bpy.context.view_layer.update()
ck(any(o.name==ob.name for o in sc.view_layers['ViewLayer'].objects),'solid plane is not in the main view layer')
outdir=ROOT/'tmp'; outdir.mkdir(parents=True,exist_ok=True)
rawfile=outdir/'postfx_solidplane_raw.png'; compfile=outdir/'postfx_solidplane_comp.png'
sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'
sc.render.use_compositing=False; sc.render.filepath=str(rawfile); bpy.ops.render.render(write_still=True)
sc.render.use_compositing=True; sc.render.filepath=str(compfile); bpy.ops.render.render(write_still=True)
def pixels(path):
    im=bpy.data.images.load(str(path), check_existing=False); a=np.empty(im.size[0]*im.size[1]*4,np.float32); im.pixels.foreach_get(a); return a.reshape(-1,4).copy()
a=pixels(rawfile); b=pixels(compfile)
ck(a.shape==b.shape and a.shape[0]>0,'postfx occluder render sizes differ')
d=np.abs(a-b).max(axis=1) if a.shape==b.shape else np.array([])
bad=int((d>0.01).sum()) if d.size else 0; maxd=float(d.max()) if d.size else -1.0
REP={'resolution':[sc.render.resolution_x,sc.render.resolution_y],'bad_pixels_over_0.01':bad,'max_diff':round(maxd,5),'raw_mean':[round(float(x),4) for x in a.mean(axis=0)]}
ck(bool((a[:,3]>0.99).all()),'raw solid-plane render is not fully opaque')
ck(bad==0,'compositor post-effects leak through opaque solid plane: bad pixels=%d max_diff=%.4f'%(bad,maxd))
print('POSTFX_OCCLUDER_TEST',json.dumps(REP,ensure_ascii=False))
if FAIL: raise RuntimeError('POSTFX_OCCLUDER_FAIL: '+ '; '.join(FAIL))
print('POSTFX_OCCLUDER_TEST_OK')
