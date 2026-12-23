"""Rebuild Firefly_HSR_Tune.blend from a finished  Lookdev + canonical Tune UI text.

The final Lookdev and current Tune differ only by camera objects, render resolution and two text datablocks/flags.
Run in Blender:  ... --python scripts/finalize_tune.py -- [--lookdev <blend>] [--out <blend>] [--texts <json>]
"""
import argparse, json, os, sys
from pathlib import Path
from mathutils import Vector

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--lookdev'); ap.add_argument('--out'); ap.add_argument('--texts'); a=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else [])
    import bpy
    root=Path(__file__).resolve().parents[1]
    lookdev=Path(a.lookdev).resolve() if a.lookdev else root/'Firefly_HSR_Lookdev.blend'
    out=Path(a.out).resolve() if a.out else root/'Firefly_HSR_Tune.blend'
    texts=Path(a.texts).resolve() if a.texts else Path(__file__).with_name('tune_texts.json')
    bpy.ops.wm.open_mainfile(filepath=str(lookdev)); sc=bpy.context.scene
    for n in ('FF_TUNE_CAM_FACE','FF_TUNE_CAM_FULL'):
        o=bpy.data.objects.get(n)
        if o is not None: bpy.data.objects.remove(o,do_unlink=True)
    for m in list(sc.timeline_markers):
        if m.name.startswith('TUNE_'): sc.timeline_markers.remove(m)
    c=bpy.data.collections.get('FF | TUNE') or bpy.data.collections.new('FF | TUNE')
    if c.name not in sc.collection.children: sc.collection.children.link(c)
    def cam(name,scale,loc,target):
        cd=bpy.data.cameras.new(name); cd.type='ORTHO'; cd.ortho_scale=scale
        o=bpy.data.objects.new(name,cd); c.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-Vector(loc)).to_track_quat('-Z','Y').to_euler(); return o
    face=cam('FF_TUNE_CAM_FACE',.46,(.34,-3,1.58),(.04,0,1.555)); full=cam('FF_TUNE_CAM_FULL',2.05,(.34,-4,1.04),(.04,0,.92))
    sc.camera=face; sc.frame_set(1); sc.render.resolution_x=840; sc.render.resolution_y=640; sc.render.resolution_percentage=100
    sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'
    sc['ff_tune_file']=' official-maps tuning copy, 2026-12-22'; sc['ff_tune_base']='official  after apply_official_textures'; sc['ff_tune_cameras']='FF_TUNE_CAM_FACE (840x640, frame1) / FF_TUNE_CAM_FULL (660x800, frame2)'; sc['ff_hair_obj_swap_branch']='CHOSEN FBX Hair: FF_AvatarHair_Chosen; old hair hidden; current 头发 material; vertexColor.a -> FF_AvatarHair_OutlineAlpha -> FF_AvatarHair_Outline thickness'
    tdata=json.loads(texts.read_text(encoding='utf-8'))
    for name,txt in tdata.items():
        t=bpy.data.texts.get(name) or bpy.data.texts.new(name); t.clear(); t.write(txt)
    for o in bpy.context.view_layer.objects: o.select_set(False)
    ob=bpy.data.objects.get('Firefly_Mesh')
    if ob: ob.select_set(True); bpy.context.view_layer.objects.active=ob
    out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    print('TUNE_FINALIZE_OK',str(out),'cams',len(c.objects),'texts',len(tdata))
if __name__=='__main__': main()