#!/usr/bin/env python3
"""Optional FBX source-input selector for the  build.

Two FBX exports or asset-tree folders can be supplied (repeatable). This module deliberately
does NOT store or print content fingerprints/digests; acceptance is by explicit
path only.  Geometry compatibility can be checked in memory by
verify_model_sources_blender.py and is not persisted.
"""
from __future__ import annotations
import argparse, json, os, sys
from pathlib import Path

# Byte sizes only (no content fingerprint).  Used for packed-image sanity checks.
ART_TEXTURE_BYTES = {
    'Avatar_Firefly_00_Body_Color_A_L.png': 3550461,
    'Avatar_Firefly_00_Body_Cool_Ramp.png': 613,
    'Avatar_Firefly_00_Body_LightMap_L.png': 2174402,
    'Avatar_Firefly_00_Body_Warm_Ramp.png': 748,
    'Avatar_Firefly_00_Hair_Color.png': 1061822,
    'Avatar_Firefly_00_Hair_Cool_Ramp.png': 179,
    'Avatar_Firefly_00_Hair_LightMap.png': 617338,
    'Avatar_Firefly_00_Hair_Warm_Ramp.png': 229,
}

def _expand(arg):
    p=Path(str(arg)).expanduser()
    if p.is_dir():
        fs=sorted(p.glob('*.fbx'))
        if len(fs)==1: return fs[0]
        if not fs: raise FileNotFoundError('no .fbx in directory '+str(p))
        raise ValueError('directory has multiple .fbx; pass the file explicitly: '+str(p))
    return p

def _asset_tree_dir(p):
    """An asset-tree is recognised by layout, never by its directory name."""
    return p.is_dir() and (p/'Mesh').is_dir() and (p/'Texture2D').is_dir() and ((p/'Mesh'/'Face.obj').is_file() or any((p/'Mesh').glob('*.obj')))

def select_models(args=None):
    raw=[]
    if args: raw=list(args)
    elif os.environ.get('FF_MODEL_FBX'): raw=[s for s in os.environ['FF_MODEL_FBX'].split(os.pathsep) if s]
    out=[]; seen=set()
    for a in raw:
        p=Path(str(a)).expanduser()
        if _asset_tree_dir(p):
            key='tree:'+str(p.resolve()).lower()
            if key in seen: continue
            seen.add(key); out.append({'id':'input_%d'%(len(out)+1),'path':str(p.resolve()),'filename':p.name,'accepted':True,'kind':'asset-tree'}); continue
        p=_expand(a)
        if not p.is_file(): raise FileNotFoundError('source FBX path missing: '+str(p))
        if p.suffix.lower()!='.fbx': raise ValueError('not an FBX or asset-tree: '+str(p))
        key=str(p.resolve()).lower()
        if key in seen: continue
        seen.add(key); out.append({'id':'input_%d'%(len(out)+1),'path':str(p.resolve()),'filename':p.name,'accepted':True,'kind':'fbx'})
    return out
def main(argv=None):
    ap=argparse.ArgumentParser(description='Accept one or both Firefly FBX source inputs (path or directory; repeatable)')
    ap.add_argument('paths',nargs='*')
    a=ap.parse_args(argv)
    try:
        rec=select_models(a.paths or None)
        print(json.dumps(rec,ensure_ascii=True,indent=2)); return 0 if rec else 2
    except Exception as e:
        print('MODEL_SOURCE_ERROR',str(e),file=sys.stderr); return 1

if __name__=='__main__': raise SystemExit(main())