"""Extract the EyeShadow band from the user's own 流萤3.0.pmx import snapshot.

PMX material `眼睛1` has 112 faces in 3 connected islands: one 62-face chest element and
two 25-face eye-band islands (total 50 faces / 54 vertices).  The user's PMX is required
and is always present, so EyeShadow no longer depends on official source layout.
"""
import bpy, sys, json, numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def arg(a,k,d=None): return a[a.index(k)+1] if k in a else d
def main():
    a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
    src=Path(arg(a,'--source',str(ROOT/'source_import.blend'))).resolve(); out=Path(arg(a,'--out',str(ROOT/'tmp'/'eyeshadow_from_pmx.obj'))).resolve()
    bpy.ops.wm.open_mainfile(filepath=str(src)); ob=bpy.data.objects.get('流萤3.0_mesh') or bpy.data.objects.get('Firefly_Mesh'); assert ob is not None
    me=ob.data; i=next(k for k,s in enumerate(ob.material_slots) if s.material and s.material.name=='眼睛1'); fs=[p for p in me.polygons if p.material_index==i]
    par={}
    def find(x):
        while par[x]!=x: par[x]=par[par[x]]; x=par[x]
        return x
    for p in fs:
        for v in p.vertices: par.setdefault(v,v)
        r=find(p.vertices[0])
        for v in p.vertices[1:]: par[find(v)]=r
    groups={}
    for p in fs: groups.setdefault(find(p.vertices[0]),[]).append(p)
    comps=list(groups.values()); print('PMX_EYESHADOW_COMPS',[(len(c),len({v for p in c for v in p.vertices})) for c in comps])
    comps=sorted(comps,key=lambda c: float(np.mean([me.vertices[v].co.z for p in c for v in p.vertices])))[-2:]
    faceidx=sorted(p.index for c in comps for p in c); vi=sorted({v for c in comps for p in c for v in p.vertices})
    assert len(faceidx)==50 and len(vi)==54, (len(faceidx),len(vi))
    M=ob.matrix_world; R=M.to_3x3(); out.parent.mkdir(parents=True,exist_ok=True); lines=['# EyeShadow extracted from the user PMX material 眼睛1: two upper eye islands','o FF_EyeShadow_PMX','g FF_Firefly_EyeShadow']
    for v in vi:
        p=M@me.vertices[v].co; lines.append('v %.9g %.9g %.9g'%(p.x,p.z,-p.y))
    mp={v:i+1 for i,v in enumerate(vi)}; uv=me.uv_layers[0]; ci=0; outfaces=[]
    for fi in faceidx:
        p=me.polygons[fi]; toks=[]
        for li in p.loop_indices:
            ci+=1; t=uv.data[li].uv; n=(R@me.corner_normals[li].vector).normalized()
            lines.append('vt %.7g %.7g'%(t.x,t.y)); lines.append('vn %.7g %.7g %.7g'%(n.x,n.z,-n.y)); toks.append('%d/%d/%d'%(mp[me.loops[li].vertex_index],ci,ci))
        outfaces.append('f '+' '.join(toks))
    lines+=outfaces; out.write_text('\n'.join(lines)+'\n',encoding='utf-8',newline=''); print('PMX_EYESHADOW_OBJ',out,'verts',len(vi),'faces',len(faceidx))
    # Shape-key motion for these exact 54 vertices is lost in OBJ. Export the source vertex indices and key data for apply_eyeshadow.
    meta={'source_vertex_indices':vi,'shape_keys':[]}
    if me.shape_keys:
        for k in me.shape_keys.key_blocks:
            meta['shape_keys'].append({'name':k.name,'co':[[float(k.data[v].co.x),float(k.data[v].co.y),float(k.data[v].co.z)] for v in vi],'value':float(k.value),'slider_min':float(k.slider_min),'slider_max':float(k.slider_max),'relative_key':k.relative_key.name if k.relative_key else None})
    out.with_suffix('.json').write_text(json.dumps(meta,ensure_ascii=False),encoding='utf-8'); print('PMX_EYESHADOW_META',out.with_suffix('.json'),'shape_keys',len(meta['shape_keys']))
if __name__=='__main__': main()