import bpy,os,sys,importlib
from mathutils import Vector
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register(); st=importlib.import_module('miku_miku_toon.mmt_seethrough'); ms=importlib.import_module('miku_miku_toon.mmt_shading')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); mm.register(); sc=bpy.context.scene; ob=bpy.data.objects['Firefly_Mesh']; bpy.context.view_layer.objects.active=ob; ob.select_set(True)
    # V10: remove local highlight boost, use original texture directly; global hair material calibration only
    m=bpy.data.materials['头发']; nt=m.node_tree; g=nt.nodes['mmt_shading']; tex=nt.nodes['mmt_base_tex']; nt.links.new(tex.outputs['Color'],g.inputs['Base Color'])
    for n in ['V9 Hair Highlight Boost','V9 Hair Highlight Mask','V9 Hair Luminance']:
        nd=nt.nodes.get(n)
        if nd: nt.nodes.remove(nd)
    g.inputs['Brightness'].default_value=.85; g.inputs['Contrast'].default_value=.25; g.inputs['Specular Strength'].default_value=0.0
    # V10: reference-side key direction (viewer-left ~58deg) makes the Face SDF half-shadow visible
    d=Vector((-.72,-.38,.58)).normalized(); sun=bpy.data.objects['FF_KeySun']; sun.rotation_euler=d.to_track_quat('Z','Y').to_euler(); sun.data.energy=3.2; sun.data.angle=0.2094395
    sc.mmt_shadow_softness=.30; sc.mmt_shadow_threshold=.45; sc.mmt_shadow_face=True; sc.mmt_shadow_toon=True
    try: ms._write_light(sc)
    except Exception as e: print('WRITE_ERR',e)
    # V10: re-enable MMT Eye-through (was lost when stage compositor replaced MMT's compositor)
    try:
        res=bpy.ops.mikumikutoon.see_through(); print('V10_EYETHROUGH',fn,res,st.state(bpy.context))
    except Exception as e: print('V10_EYETHROUGH_ERR',fn,repr(e))
    try: ms._write_light(sc)
    except Exception as e: print('WRITE_ERR2',e)
    sc.view_settings.exposure=.8; sc.render.use_stamp=False
    ob['ff_v10']='removed local highlight boost; hair Brightness .85 Contrast .25; key dir (-.72,-.38,.58); shadow softness .30; Eye-through enabled'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('V10_SAVED',fn,st.state(bpy.context))
print('DONE')