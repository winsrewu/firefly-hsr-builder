"""Warm fill + eye-through setup stage."""
import bpy, os, sys, importlib
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'refs_v7'))
mm=importlib.import_module('miku_miku_toon'); mm.register(); ms=importlib.import_module('miku_miku_toon.mmt_shading')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); mm.register(); sc=bpy.context.scene
    fill=bpy.data.objects['FF_Fill_Area']; fill.data.color=(1.0,.86,.78); print('FILL_WARM',fn,tuple(fill.data.color))
    sc.mmt_see_through=1.0; sc.mmt_see_fringe=0.0; print('SEE',fn,sc.mmt_see_through,sc.mmt_see_fringe)
    ms._write_light(sc); sc.render.use_stamp=False
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('WARM_FILL_SAVED',fn)
print('WARM_FILL_EYE_THROUGH_DONE')
