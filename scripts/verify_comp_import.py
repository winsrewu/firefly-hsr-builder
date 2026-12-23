import bpy, os, sys, time, traceback
from mathutils import Vector
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
ASSET=os.path.join(BASE,'Firefly_HSR_Comp_Asset.blend')
OUT=os.path.join(BASE,'renders_comp'); os.makedirs(OUT,exist_ok=True)
def setup_scene(mode):
    sc=bpy.context.scene
    sc.render.resolution_x=960; sc.render.resolution_y=540; sc.render.resolution_percentage=100
    sc.render.fps=60; sc.render.fps_base=1.0001; sc.frame_set(1)
    sc.display_settings.display_device='Rec.2100-HLG'; sc.view_settings.view_transform='Standard'; sc.view_settings.look='None'; sc.view_settings.exposure=0.0; sc.view_settings.gamma=1.0
    sc.render.film_transparent=True; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGBA'; sc.render.image_settings.color_depth='8'
    sc.render.engine='BLENDER_EEVEE'
    try: sc.eevee.taa_render_samples=12
    except Exception: pass
    # find camera from appended/linked rig
    cams=[o for o in bpy.data.objects if o.type=='CAMERA' and o.name.startswith('FF_Comp_Camera')]; sc.camera=cams[0] if cams else None
    print('SETUP',mode,'camera',sc.camera.name if sc.camera else None,'fps',round(sc.render.fps/sc.render.fps_base,3),'res',sc.render.resolution_x,sc.render.resolution_y)
def check(mode):
    sc=bpy.context.scene
    chars=[c for c in bpy.data.collections if c.name.startswith('FF_HSR_CHARACTER')]; rigs=[c for c in bpy.data.collections if c.name.startswith('FF_HSR_COMP_RIG')]
    print('RESULT',mode,'chars',len(chars),'rigs',len(rigs),'objects',len(bpy.data.objects),'materials',len([m for m in bpy.data.materials if m.users>0]))
    names=[o.name for o in bpy.data.objects]; print(' HAS', {k:(k in names or any(n.startswith(k) for n in names)) for k in ['FF_Character_ROOT','Firefly_Mesh','Firefly_Rig','FF_Comp_Camera_27mm','FF_Comp_Focus_Head','FF_Comp_ContactShadow']})
    imgs=[im for im in bpy.data.images if im.source=='FILE']
    print(' IMAGES',[(im.name,bool(im.packed_file),im.users) for im in imgs[:4]],'... total',len(imgs),'packed',sum(1 for im in imgs if im.packed_file))
    # ensure character is visible in the render layer (for linked collections this is automatic)
    setup_scene(mode)
    if not sc.camera: raise RuntimeError('no camera after import')
    sc.render.filepath=os.path.join(OUT,'import_verify_'+mode+'.png'); t=time.time(); bpy.ops.render.render(write_still=True); print('RENDER',mode,round(time.time()-t,1),os.path.exists(sc.render.filepath),os.path.getsize(sc.render.filepath))
for mode in ['append','link']:
    try:
        bpy.ops.wm.read_homefile(use_empty=True)
        with bpy.data.libraries.load(ASSET,link=(mode=='link')) as (f,t):
            t.collections=['FF_HSR_CHARACTER','FF_HSR_COMP_RIG']
        for c in t.collections:
            if c is not None: bpy.context.scene.collection.children.link(c); print('LINKED_COLLECTION',mode,c.name,len(c.objects))
        check(mode)
    except Exception: traceback.print_exc(); print('FAILED',mode)