import bpy,os,sys,importlib
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register(); ms=importlib.import_module('miku_miku_toon.mmt_shading')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); mm.register(); sc=bpy.context.scene
    sc.view_settings.exposure=.45
    sun=bpy.data.objects['FF_KeySun']; sun.data.color=(1.0,.95,.88); sun.data.energy=3.2; sun.data.angle=0.2094395
    bpy.data.objects['FF_Fill_Area'].data.energy=15.0; bpy.data.objects['FF_Rim_Area'].data.energy=25.0
    try: ms._write_light(sc)
    except Exception as e: print('WL_ERR',e)
    sc.render.use_stamp=False
    print('V12_APPLIED',fn,'ev',sc.view_settings.exposure,'sun',tuple(sun.data.color),'fill',bpy.data.objects['FF_Fill_Area'].data.energy,'rim',bpy.data.objects['FF_Rim_Area'].data.energy)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True)
print('DONE')