# Firefly HSR QoL: deterministic best-effort node-tree auto layout.
# Run inside Blender (script from Text Editor or as a rebuild stage). It moves node locations only; no links/nodes are created/deleted.
# Layout: DAG layered (left-to-right), barycentric ordering to reduce crossings, separated columns/rows,
# plus frame-cluster awareness for the pre-existing MikuMikuToon / face frames.
import bpy, math
from collections import defaultdict, deque
GAPX=90.0; GAPY=34.0; FGAPX=110.0; FGAPY=55.0
def _layout(items, edges, w, h, orig, gapx, gapy):
    items=list(items); S=set(items); out=defaultdict(set); preds=defaultdict(set); indeg={i:0 for i in items}
    for u,v in edges:
        if u in S and v in S and u!=v and v not in out[u]: out[u].add(v); preds[v].add(u); indeg[v]+=1
    q=deque(i for i in items if indeg[i]==0); topo=[]; depth={i:0 for i in items}
    while q:
        u=q.popleft(); topo.append(u)
        for v in out[u]:
            depth[v]=max(depth[v],depth[u]+1); indeg[v]-=1
            if indeg[v]==0:q.append(v)
    if len(topo)!=len(items):
        # macro clusters can form cycles; fall back to best-effort: remaining nodes share the next layer (still no overlap)
        rem=[i for i in items if i not in set(topo)]; base=(max(depth.values()) if depth else -1)+1
        for i in rem: depth[i]=base
    L=max(depth.values()) if items else 0; layers=defaultdict(list)
    for i in items: layers[depth[i]].append(i)
    for k in layers: layers[k].sort(key=lambda i:(-orig.get(i,0.0),str(i)))
    for _ in range(4):
        ranks={i:j for k in layers for j,i in enumerate(layers[k])}
        for k in range(1,L+1): layers[k].sort(key=lambda i:(sum(ranks[p] for p in preds[i])/max(1,len(preds[i])),ranks[i]))
        for k in range(L-1,-1,-1): layers[k].sort(key=lambda i:(sum(ranks[s] for s in out[i])/max(1,len(out[i])),ranks[i]))
    xs={}; x=0.0; colw={}
    for k in range(L+1):
        colw[k]=max([w[i] for i in layers[k]]+[140.0]); xs[k]=x; x+=colw[k]+gapx
    rowmax=max([sum(h[i] for i in layers[k])+gapy*max(0,len(layers[k])-1) for k in range(L+1)]+[0.0])
    loc={}
    for k in range(L+1):
        tot=sum(h[i] for i in layers[k])+gapy*max(0,len(layers[k])-1); top=(rowmax-tot)/2.0
        for i in layers[k]:
            loc[i]=(xs[k]+(colw[k]-w[i])/2.0, -top); top+=h[i]+gapy
    return loc
def _norm(loc,w,h):
    if not loc:return loc,(0.0,0.0)
    minx=min(x for x,y in loc.values()); maxy=max(y for x,y in loc.values()); miny=min(y-h[i] for i,(x,y) in loc.items()); maxx=max(x+w[i] for i,(x,y) in loc.items())
    nl={i:(x-minx,y-maxy) for i,(x,y) in loc.items()}
    return nl,(maxx-minx,maxy-miny)
def layout_tree(tree):
    alln=list(tree.nodes)
    if len(alln)<2: return {'nodes':len(alln),'status':'tiny'}
    frames=[n for n in alln if n.type=='FRAME']; nodes=[n for n in alln if n.type!='FRAME']; byname={n.name:n for n in nodes}
    # map node name -> immediate frame if parented; any others treated as own unit
    fch={f.name:[] for f in frames}; owner={}
    for n in nodes:
        p=n.parent; fn=p.name if (p is not None and p.type=='FRAME' and p.name in fch) else None
        if fn: fch[fn].append(n.name); owner[n.name]=fn
        else: owner[n.name]=n.name
    # Node volume follows the number of displayed socket rows (inputs; also outputs, whichever is longer).
    # Some nodes also draw template-only fields (ImageTexture has only 1 input socket but 7 setting rows).
    def _est_h(n):
        rows=max(1,len(n.inputs),len(n.outputs))
        if n.bl_idname in ('ShaderNodeTexImage','ShaderNodeTexEnvironment'): rows=max(rows,8)
        elif n.bl_idname in ('ShaderNodeValToRGB','ShaderNodeRGBToBW'): rows=max(rows,7)
        return max(100.0,60.0+30.0*rows)
    w={n.name:max(120.0,float(n.width)) for n in nodes}; h={n.name:_est_h(n) for n in nodes}
    allnames={n.name for n in alln}; edges=[(l.from_node.name,l.to_node.name) for l in tree.links if l.from_node.name in allnames and l.to_node.name in allnames]
    # internal layouts per frame (links wholly inside frame)
    inner_edges=defaultdict(list)
    for u,v in edges:
        if owner.get(u)==owner.get(v) and owner[u] in fch: inner_edges[owner[u]].append((u,v))
    local={}; bsize={}; fvec={}
    for f in frames:
        names=fch[f.name]
        if names:
            es=inner_edges.get(f.name,[])
            r=_layout(names,es,{i:w[i] for i in names},{i:h[i] for i in names},{i:-(byname[i].location.y) for i in names},FGAPX,FGAPY)
            if r is None: return {'nodes':len(alln),'status':'cycle'}
            r,(bw,bh)=_norm(r,w,h); local.update(r); bsize[f.name]=(bw+20,bh+20)
        else: bsize[f.name]=(float(f.width),float(f.height))
    # macro units = top-level non-frame nodes + frames with children; frames without children stay at their original place and are not units
    fempty=[f.name for f in frames if not fch[f.name]]
    units=[n.name for n in nodes if n.name not in owner or owner[n.name]==n.name]+[f.name for f in frames if f.name not in fempty]
    uw={}; uh={}
    for u in units:
        if u in bsize: uw[u],uh[u]=bsize[u]
        else: uw[u],uh[u]=w[u],h[u]
    medges=set()
    for u,v in edges:
        ou,ov=owner.get(u,u),owner.get(v,v)
        if ou!=ov and ou in uw and ov in uw: medges.add((ou,ov))
    # original vertical order of units from original node y (less negative -> higher); frames use child average
    oy={}
    for u in units:
        if u in bsize:
            cs=fch[u]; oy[u]=sum(byname[c].location.y for c in cs)/len(cs) if cs else 0.0
        else: oy[u]=byname[u].location.y
    mr=_layout(units,list(medges),uw,uh,{u:-oy[u] for u in units},FGAPX,FGAPY)
    if mr is None: return {'nodes':len(alln),'status':'cycle'}
    for u,xy in mr.items():
        if u in bsize:
            for c in fch[u]:
                lx,ly=local[c]; byname[c].location=(xy[0]+lx,xy[1]+ly)
            f=next(f for f in frames if f.name==u); f.location=(xy[0]-20,xy[1]+36)
        else: byname[u].location=xy
    return {'nodes':len(alln),'frames':len(frames),'units':len(units)}
def iter_trees():
    for m in bpy.data.materials:
        if m.node_tree: yield 'material:'+m.name,m.node_tree
    for g in bpy.data.node_groups: yield 'group:'+g.name,g
    for w in bpy.data.worlds:
        if getattr(w,'node_tree',None): yield 'world:'+w.name,w.node_tree
def layout_all(verbose=True):
    out=[]
    for label,t in list(iter_trees()):
        r=layout_tree(t); out.append((label,r))
        if verbose: print('NODELAYOUT',label,r)
    return out
if __name__=='__main__':
    layout_all()