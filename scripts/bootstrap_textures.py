"""Populate working textures/ from the user's own source folders (textures are never shipped).

Copies: (1) images next to the 3.0 PMX, (2) asset-tree Texture2D images,
(3) optional extra texture directories (looks for W_168_Miss_FaceMap_00.png).
No texture is synthesized here.
"""
from __future__ import annotations
import argparse, shutil
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
IMG={'.png','.jpg','.jpeg','.tga','.bmp','.dds'}
OFFICIAL=['Avatar_Firefly_00_Body_Color_A_L.png','Avatar_Firefly_00_Body_Cool_Ramp.png','Avatar_Firefly_00_Body_LightMap_L.png','Avatar_Firefly_00_Body_Warm_Ramp.png','Avatar_Firefly_00_Face_Color.png','Avatar_Firefly_00_Hair_Color.png','Avatar_Firefly_00_Hair_Cool_Ramp.png','Avatar_Firefly_00_Hair_LightMap.png','Avatar_Firefly_00_Hair_Warm_Ramp.png']
PMX=['mc1.png','mc3.png','toon2.png','toon3.png','头发.png','脸.png','衣服.png','表情.png']
EXTRA=['W_168_Miss_FaceMap_00.png']

def _copy(src,dst,label,report):
    dst.parent.mkdir(parents=True,exist_ok=True); shutil.copyfile(src,dst); report.append((label,dst.name))

def bootstrap(pmx, sources, extras=()):
    T=ROOT/'textures'; T.mkdir(exist_ok=True); report=[]
    pmx=Path(pmx).expanduser().resolve()
    for p in sorted(pmx.parent.iterdir()):
        if p.is_file() and p.suffix.lower() in IMG: _copy(p,T/p.name,'pmx-dir',report)
    for src in sources or []:
        src=Path(src); tt=src/'Texture2D' if src.is_dir() else None
        if tt and tt.is_dir():
            for p in sorted(tt.iterdir()):
                if p.is_file() and p.suffix.lower() in IMG: _copy(p,T/p.name,'asset-tree',report)
    for ex in extras or []:
        ex=Path(ex).expanduser().resolve()
        cand=[ex] if ex.is_file() else sorted(ex.rglob('*')) if ex.is_dir() else []
        for p in cand:
            if p.is_file() and p.suffix.lower() in IMG: _copy(p,T/p.name,'extra',report)
    missing=[n for n in OFFICIAL+PMX+EXTRA if not (T/n).is_file()]
    if missing: raise SystemExit('bootstrap textures missing: '+repr(missing)+' (give PMX folder, asset-tree, and --extra-texture with W_168_Miss_FaceMap_00.png)')
    print('TEXTURE_BOOTSTRAP',len(report),'copied; required present')
    return report

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--pmx',required=True); ap.add_argument('--source',action='append',default=[]); ap.add_argument('--extra-texture',action='append',default=[]); a=ap.parse_args()
    bootstrap(a.pmx,a.source,a.extra_texture)
if __name__=='__main__': main()