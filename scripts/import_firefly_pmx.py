"""Import a user-supplied 流萤3.0.pmx into a fresh Blender scene ( raw input stage).

Usage:
  blender -b --factory-startup --python scripts/import_firefly_pmx.py -- --pmx <path> --out <blend>
Never embeds or writes the PMX file; reads it only.
"""
import argparse, os, sys
from pathlib import Path

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--pmx',required=True); ap.add_argument('--out',required=True); ap.add_argument('--scale',type=float,default=0.08)
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]; a=ap.parse_args(argv)
    pmx=Path(a.pmx).resolve(); out=Path(a.out).resolve()
    if not pmx.is_file(): raise SystemExit('PMX not found: '+str(pmx))
    import bpy
    # Match the original source_import snapshot: start from the normal empty scene (keeps the default Material datablock), delete objects, then import.
    bpy.ops.wm.read_factory_settings(use_empty=False)
    bpy.ops.object.select_all(action='SELECT'); bpy.ops.object.delete(use_global=False)
    try: bpy.ops.preferences.addon_enable(module='bl_ext.blender_org.mmd_tools')
    except Exception as e: print('MMD_ADDON_ENABLE_NOTE',repr(e))
    if not hasattr(bpy.ops.mmd_tools,'import_model'): raise SystemExit('mmd_tools addon/operator unavailable; install MMD Tools first')
    res=bpy.ops.mmd_tools.import_model(filepath=str(pmx), scale=a.scale)
    print('PMX_IMPORT_RESULT',res)
    meshes=[o for o in bpy.data.objects if o.type=='MESH']
    if not meshes: raise SystemExit('PMX import produced no mesh')
    mainmesh=max(meshes,key=lambda o:len(o.data.vertices)); print('PMX_MAIN_MESH',mainmesh.name,len(mainmesh.data.vertices),len(mainmesh.data.polygons),'materials',len(mainmesh.material_slots),'shapes',len(mainmesh.data.shape_keys.key_blocks) if mainmesh.data.shape_keys else 0)
    out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True)
    print('PMX_SOURCE_SAVED',str(out)); print('PMX_IMPORT_OK')

if __name__=='__main__': main()