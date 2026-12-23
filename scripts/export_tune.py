"""Export a finished Firefly_HSR_Tune.blend with either embedded or external assets.

Usage (inside Blender):
  ... --python scripts/export_tune.py -- --source <tune.blend> --out-dir <dir> --asset-mode embedded|external [--archive <zip>]
"""
from __future__ import annotations
import argparse, json, re, shutil, sys, zipfile
from pathlib import Path

def _safe_name(im, used):
    raw=(im.filepath or '').replace('\\','/').rsplit('/',1)[-1] or im.name
    stem=Path(raw).stem; suf=Path(raw).suffix or '.png'
    base=re.sub(r'[^0-9A-Za-z._-]+','_',stem).strip('_') or 'image'
    name=base+suf; i=2
    while name.lower() in used: name='%s_%d%s'%(base,i,suf); i+=1
    used.add(name.lower()); return name

def export(source: Path, outdir: Path, mode: str, archive: str | None):
    import bpy
    source=source.resolve(); outdir=outdir.resolve(); outdir.mkdir(parents=True,exist_ok=True)
    bpy.ops.wm.open_mainfile(filepath=str(source))
    if mode=='embedded':
        try: bpy.ops.file.pack_all()
        except Exception as e: print('PACK_NOTE',repr(e))
        dest=outdir/'Firefly_HSR_Tune.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True)
        record={'mode':'embedded','blend':dest.name,'assets':[]}
    else:
        textures=outdir/'textures'; textures.mkdir(parents=True,exist_ok=True); used=set(); assets=[]
        for im in list(bpy.data.images):
            if im.source in ('VIEWER','GENERATED') or im.type=='RENDER_RESULT': continue
            pf=im.packed_file
            if pf is None and not Path(bpy.path.abspath(im.filepath)).is_file(): continue
            fn=_safe_name(im,used); target=textures/fn
            if pf is not None: target.write_bytes(bytes(pf.data))
            else: shutil.copyfile(bpy.path.abspath(im.filepath),str(target))
            if pf is not None: im.unpack(method='REMOVE')
            im.filepath='//textures/'+fn
            assets.append({'image':im.name,'file':'textures/'+fn})
        dest=outdir/'Firefly_HSR_Tune.blend'; bpy.ops.wm.save_as_mainfile(filepath=str(dest),compress=True,relative_remap=False)
        record={'mode':'external','blend':dest.name,'assets':assets}
    (outdir/'export_manifest.json').write_text(json.dumps(record,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
    if archive:
        zpath=Path(archive).resolve(); zpath.parent.mkdir(parents=True,exist_ok=True)
        with zipfile.ZipFile(zpath,'w',zipfile.ZIP_DEFLATED,compresslevel=6) as z:
            for p in outdir.rglob('*'):
                if p.is_file(): z.write(p,p.relative_to(outdir).as_posix())
        print('EXPORT_ARCHIVE',str(zpath))
    print('EXPORT_OK',mode,str(dest),'assets',len(record['assets']))

def main():
    ap=argparse.ArgumentParser(); ap.add_argument('--source'); ap.add_argument('--out-dir',required=True); ap.add_argument('--asset-mode',choices=['embedded','external'],default='embedded'); ap.add_argument('--archive'); a=ap.parse_args(sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:])
    root=Path(__file__).resolve().parents[1]; src=Path(a.source).resolve() if a.source else root/'Firefly_HSR_Tune.blend'
    export(src,Path(a.out_dir),a.asset_mode,a.archive)
if __name__=='__main__': main()