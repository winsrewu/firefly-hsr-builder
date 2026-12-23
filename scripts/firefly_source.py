"""Firefly 3.0 post-processing input adapters and asset-tree tools.

Vocabulary (stable, does not depend on the user's folder name):
  asset-tree : loose Mesh/*.obj + Material/*.json + Texture2D/*.png + Animator/*.fbx
  fbx-bundle : one or more assembled FBX model files
  pmx-base   : the user's required 流萤3.0.pmx (never copied or embedded)

Run inside Blender for the bpy-dependent commands:
  blender -b --factory-startup --python scripts/firefly_source.py -- inventory --asset-tree <dir>
  ... -- probe --input <asset-tree or fbx>
  ... -- assemble --asset-tree <dir> --out <blend>
  ... -- eyeshadow --asset-tree <dir> --out <obj> --metadata <json>

Implemented commands only READ the user's data and WRITE into the requested output path.
"""
from __future__ import annotations
import argparse, json, os, sys
from collections import OrderedDict
from pathlib import Path

# The names below are source roles, not folder names.
BODY = 'Body'; FACE = 'Face'; FACE_MASK = 'Face_Mask'; HAIR = 'Hair'; SHAPER = 'Shaper'; WEAPON = 'Weapon'
PARTS = (BODY, FACE, FACE_MASK, HAIR, SHAPER, WEAPON)
# Firefly_00 official material slots mapped from Mesh/*.obj group order.
BODY_GROUP_MATERIALS = ['Firefly_00_Mat_Body1_D', 'Firefly_00_Mat_Body1_S', 'Firefly_00_Mat_Body2_Trans']
FACE_MAIN_MATERIAL = 'Firefly_00_Mat_Face'
FACE_EYESHADOW_MATERIAL = 'FF_Firefly_EyeShadow'
FACE_MASK_MATERIAL = 'FF_Firefly_FaceMask'
HAIR_MATERIAL = 'Firefly_00_Mat_Hair'
# Geometry signatures used to recognise roles in arbitrary assembled FBX files.
ROLE_BY_SIGNATURE = {(17657, 22249): BODY, (4106, 4206): FACE, (114, 56): FACE_MASK, (5015, 6430): HAIR, (3581, 2956): SHAPER, (4738, 4044): WEAPON}

def _norm(name): return ''.join(ch for ch in name.lower() if ch.isalnum())
def _role_from_name(name):
    n = _norm(name)
    if 'facemask' in n: return FACE_MASK
    if 'eyeshadow' in n: return 'EyeShadow'
    if 'body' in n: return BODY
    if 'face' in n: return FACE
    if 'hair' in n: return HAIR
    if 'shaper' in n: return SHAPER
    if 'weapon' in n: return WEAPON
    return None

def read_obj_groups(path: Path):
    """Return ({group: {'faces':int,'vertices':int}}, [group per face])."""
    groups = OrderedDict(); seq = []; current = None; verts = {}
    for lineno, raw in enumerate(path.read_text(encoding='utf-8', errors='replace').splitlines(), 1):
        if raw.startswith('g '):
            current = raw[2:].strip(); groups.setdefault(current, {'faces': 0, 'vertices': set()})
        elif raw.startswith('f '):
            if current is None: raise ValueError('%s:%d face before group' % (path, lineno))
            idx = [int(tok.split('/')[0]) - 1 for tok in raw.split()[1:]]
            groups[current]['faces'] += 1; groups[current]['vertices'].update(idx); seq.append(current)
    for g in list(groups): groups[g]['vertices'] = len(groups[g]['vertices'])
    return groups, seq

def describe_asset_tree(tree: Path):
    tree = Path(tree); mesh_dir = tree / 'Mesh'
    if not mesh_dir.is_dir(): raise FileNotFoundError('asset tree missing Mesh/: %s' % tree)
    out = {'kind': 'asset-tree', 'path': str(tree), 'counts': {d: sum(1 for _ in (tree/d).rglob('*') if _.is_file()) for d in ('Animator','Material','Mesh','Texture2D') if (tree/d).is_dir()}, 'parts': {}}
    for part in PARTS:
        path = mesh_dir / (part + '.obj')
        if path.is_file():
            groups, seq = read_obj_groups(path)
            out['parts'][part] = {'obj': 'Mesh/%s.obj' % part, 'faces': len(seq), 'groups': groups}
    fg = out['parts'].get(FACE, {}).get('groups', {})
    es = [g for g in fg if g not in ('Face', 'Face_0') and fg[g]['faces'] > 0]
    out['eyeshadow'] = {'found': bool(es), 'groups': es, 'faces': sum(fg[g]['faces'] for g in es), 'verts': sum(fg[g]['vertices'] for g in es), 'note': 'Face material submesh (not a separate Unity mesh)'}
    return out

def _require_bpy():
    try: import bpy
    except ImportError as e: raise SystemExit('This command needs Blender: blender -b --factory-startup --python ...') from e
    return bpy

def describe_fbx(path: Path):
    bpy = _require_bpy(); bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=str(path))
    out = {'kind': 'fbx-bundle', 'path': str(path), 'objects': [], 'roles': {}, 'eyeshadow': {'found': False}}
    for o in bpy.data.objects:
        if o.type != 'MESH': continue
        me = o.data; mats = [s.material.name if s.material else None for s in o.material_slots]
        entry = {'name': o.name, 'verts': len(me.vertices), 'faces': len(me.polygons), 'material_slots': mats, 'custom_normals': me.has_custom_normals}
        out['objects'].append(entry); role = _role_from_name(o.name) or ROLE_BY_SIGNATURE.get((len(me.vertices), len(me.polygons)))
        if role: out['roles'].setdefault(role, []).append(o.name)
        if mats:
            for i, mn in enumerate(mats):
                if mn and 'eyeshadow' in _norm(mn):
                    n = sum(1 for p in me.polygons if p.material_index == i)
                    out['eyeshadow'] = {'found': True, 'object': o.name, 'material': mn, 'faces': n, 'verts': len({v for p in me.polygons if p.material_index == i for v in p.vertices})}
    return out

def probe(path):
    p=Path(path); return describe_asset_tree(p) if p.is_dir() else describe_fbx(p)

def cmd_inventory(args):
    return describe_asset_tree(Path(args.asset_tree))
def cmd_probe(args):
    return probe(args.input)

def _mat(name, color=None):
    bpy=_require_bpy(); m=bpy.data.materials.get(name) or bpy.data.materials.new(name); m['ff_source_role']=name
    if color is not None: m.diffuse_color=color
    return m

def cmd_assemble(args):
    bpy=_require_bpy(); tree=Path(args.asset_tree); mesh_dir=tree/'Mesh'; fbx=tree/'Animator'/'Art_Firefly_00'/'Art_Firefly_00.fbx'
    if not fbx.is_file(): raise FileNotFoundError(fbx)
    bpy.ops.wm.read_factory_settings(use_empty=True); bpy.ops.wm.fbx_import(filepath=str(fbx))
    # Body/Hair already carry Art FBX slots; verify they agree with Mesh/*.obj group order.
    for nm in (BODY, HAIR):
        groups, seq = read_obj_groups(mesh_dir/(nm+'.obj')); o=bpy.data.objects.get(nm)
        if o is None or len(seq)!=len(o.data.polygons): raise RuntimeError('FBX/OBJ mismatch '+nm)
    o=bpy.data.objects[FACE]; groups,seq=read_obj_groups(mesh_dir/'Face.obj')
    if len(seq)!=len(o.data.polygons): raise RuntimeError('FBX/OBJ mismatch Face')
    names=[g for g in groups if groups[g]['faces']>0]
    if names != ['Face_0','Face_1']: raise RuntimeError('unexpected Face groups: '+repr(names))
    fm=_mat(FACE_MAIN_MATERIAL); em=_mat(FACE_EYESHADOW_MATERIAL, (0.8881128,0.8666667,0.9137255,1))
    o.data.materials.clear(); o.data.materials.append(fm); o.data.materials.append(em)
    for i,g in enumerate(seq): o.data.polygons[i].material_index=0 if g=='Face_0' else 1
    om=bpy.data.objects[FACE_MASK]; groups,seq=read_obj_groups(mesh_dir/'Face_Mask.obj'); mm=_mat(FACE_MASK_MATERIAL)
    om.data.materials.clear(); om.data.materials.append(mm)
    for p in om.data.polygons: p.material_index=0
    sc=bpy.context.scene; sc['ff_source_model']='Firefly_00 asset-tree -> loose asset tree source'; sc['ff_source_role_note']='Face_1 is the 50-face EyeShadow submesh; no production PMX is modified by this source assembly.'
    out=Path(args.out); out.parent.mkdir(parents=True,exist_ok=True); bpy.ops.wm.save_as_mainfile(filepath=str(out),compress=True); return {'output':str(out)}

def cmd_eyeshadow(args):
    tree=Path(args.asset_tree); fpath=tree/'Mesh'/'Face.obj'; lines=fpath.read_text(encoding='utf-8').splitlines()
    vs=[]; vts=[]; vns=[]; faces=[]; cur=None
    for l in lines:
        if l.startswith('v '): vs.append(l)
        elif l.startswith('vt '): vts.append(l)
        elif l.startswith('vn '): vns.append(l)
        elif l.startswith('g '): cur=l[2:].strip()
        elif l.startswith('f ') and cur=='Face_1': faces.append([tuple(int(x)-1 for x in t.split('/')[:3]) for t in l.split()[1:]])
    if not faces: raise RuntimeError('no Face_1 EyeShadow group')
    vi=sorted({a for t in faces for a,_,_ in t}); ti=sorted({b for t in faces for _,b,_ in t}); ni=sorted({c for t in faces for _,_,c in t})
    mi={v:i+1 for i,v in enumerate(vi)}; mt={v:i+1 for i,v in enumerate(ti)}; mn={v:i+1 for i,v in enumerate(ni)}
    out=['# Firefly_00 EyeShadow submesh from Mesh/Face.obj group Face_1','g FF_Firefly_EyeShadow']+[vs[i] for i in vi]+[vts[i] for i in ti]+[vns[i] for i in ni]+['usemtl FF_Firefly_EyeShadow']
    out += ['f '+' '.join('%d/%d/%d'%(mi[a],mt[b],mn[c]) for a,b,c in t) for t in faces]
    op=Path(args.out); op.parent.mkdir(parents=True,exist_ok=True); op.write_text('\n'.join(out)+'\n',encoding='utf-8',newline='')
    if args.metadata:
        Path(args.metadata).write_text(json.dumps({'faces':len(faces),'vertices':len(vi),'uvs':len(ti),'normals':len(ni),'source':'Mesh/Face.obj group Face_1'},indent=2)+'\n',encoding='utf-8')
    return {'output':str(op),'faces':len(faces),'vertices':len(vi)}

def main():
    ap=argparse.ArgumentParser(description=__doc__,formatter_class=argparse.RawDescriptionHelpFormatter)
    sub=ap.add_subparsers(dest='command',required=True)
    p=sub.add_parser('inventory'); p.add_argument('--asset-tree',required=True); p.add_argument('--out'); p.set_defaults(func=cmd_inventory)
    p=sub.add_parser('probe'); p.add_argument('--input',required=True); p.add_argument('--out'); p.set_defaults(func=cmd_probe)
    p=sub.add_parser('assemble'); p.add_argument('--asset-tree',required=True); p.add_argument('--out',required=True); p.set_defaults(func=cmd_assemble)
    p=sub.add_parser('eyeshadow'); p.add_argument('--asset-tree',required=True); p.add_argument('--out',required=True); p.add_argument('--metadata'); p.set_defaults(func=cmd_eyeshadow)
    argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else sys.argv[1:]
    args=ap.parse_args(argv); result=args.func(args); text=json.dumps(result,ensure_ascii=False,indent=2); print(text)
    if getattr(args,'out',None) and args.command in ('inventory','probe'): Path(args.out).write_text(text+'\n',encoding='utf-8')

if __name__=='__main__': main()