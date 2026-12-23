import bpy,os,sys,bmesh
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(B,'refs_v7')); from miku_miku_toon import mmt_compat
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
EYE={'眼睛','眼白','眉毛','表情'}; HAIR={'头发'}
def apply(path):
 bpy.ops.wm.open_mainfile(filepath=path); sc=bpy.context.scene; cg=sc.compositing_node_group
 if cg is None: print('SKIP_NO_COMP',os.path.basename(path)); return
 mainvl=next((v for v in sc.view_layers if v.name!='FF_EyeThrough'),None)
 if mainvl is None: print('SKIP_NO_MAINVL',os.path.basename(path)); return
 # remove previous helper layer + duplicates
 for v in list(sc.view_layers):
  if v.name=='FF_EyeThrough': sc.view_layers.remove(v)
 old=bpy.data.collections.get('FF | EYE_THROUGH')
 if old:
  for o in list(old.objects): bpy.data.objects.remove(o,do_unlink=True)
  bpy.data.collections.remove(old)
 for o in [o for o in bpy.data.objects if o.name.startswith('FF_ET_')]: bpy.data.objects.remove(o,do_unlink=True)
 src=bpy.data.objects['Firefly_Mesh']; eyei={i for i,s in enumerate(src.material_slots) if s.material and s.material.name in EYE}; blocki={i for i,s in enumerate(src.material_slots) if s.material and s.material.name not in EYE and s.material.name not in HAIR}
 coll=bpy.data.collections.new('FF | EYE_THROUGH'); sc.collection.children.link(coll)
 def build_filter(gname, inds):
  old=bpy.data.node_groups.get(gname)
  if old is not None: bpy.data.node_groups.remove(old)
  ng=bpy.data.node_groups.new(gname,'GeometryNodeTree')
  ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry')
  ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
  gi=ng.nodes.new('NodeGroupInput'); go=ng.nodes.new('NodeGroupOutput')
  sep=ng.nodes.new('GeometryNodeSeparateGeometry'); sep.domain='FACE'; ng.links.new(gi.outputs[0],sep.inputs['Geometry'])
  sel=None
  for i in sorted(inds):
   mat=src.material_slots[i].material if i<len(src.material_slots) else None
   if mat is None: continue
   ms=ng.nodes.new('GeometryNodeMaterialSelection'); ms.inputs['Material'].default_value=mat
   if sel is None: sel=ms.outputs[0]
   else:
    bm=ng.nodes.new('FunctionNodeBooleanMath'); bm.operation='OR'; ng.links.new(sel,bm.inputs[0]); ng.links.new(ms.outputs[0],bm.inputs[1]); sel=bm.outputs[0]
  if sel is None: raise RuntimeError('no materials for '+gname)
  ng.links.new(sel,sep.inputs['Selection']); ng.links.new(sep.outputs['Selection'],go.inputs[0])
  return ng
 def dup(nm,keep):
  # Use the SAME mesh data as Firefly_Mesh. Geometry Nodes filters the faces for this view layer only,
  # so shape-key values and edit-mode vertex/face changes stay live in both eye-through helpers.
  ob=src.copy(); ob.data=src.data; ob.name=nm; coll.objects.link(ob)
  ng=build_filter('FF_EyeThrough_LiveMask_'+nm, keep)
  mod=ob.modifiers.new('FF_EyeThrough_LiveMask','NODES'); mod.node_group=ng
  ob.modifiers.move(len(ob.modifiers)-1,0)
  return ob
 eob=dup('FF_ET_EYE',eyei); bob=dup('FF_ET_BLOCK',blocki); bob.is_holdout=True; eob.is_holdout=False
 # helper duplicates must not rebuild MMT outline shell on cut faces (close-up extra edge ring)
 for _ob in (eob,bob):
  for _m in list(_ob.modifiers):
   if _m.type=='SOLIDIFY' or 'outline' in _m.name.lower(): _ob.modifiers.remove(_m)
 vl=sc.view_layers.new('FF_EyeThrough'); vl.use=True
 for a in mainvl.aovs:
  it=vl.aovs.add(); it.name=a.name; it.type=a.type
 for lc in mainvl.layer_collection.children: lc.exclude=(lc.name=='FF | EYE_THROUGH')
 for lc in vl.layer_collection.children: lc.exclude=(lc.name!='FF | EYE_THROUGH')
 # rebuild compositor eye-through around new view layer
 for n in list(cg.nodes):
  if n.name.startswith('FF EyeThrough') or n.name=='MikuMikuToon See Through': cg.nodes.remove(n)
 rl=cg.nodes.get('Render Layers'); go=next((n for n in cg.nodes if n.type=='GROUP_OUTPUT'),None)
 if rl is None or go is None: print('SKIP_NO_RL',os.path.basename(path)); return
 rl.scene=sc; rl.layer=mainvl.name
 er=cg.nodes.new('CompositorNodeRLayers'); er.name='FF EyeThrough · Eye Layer'; er.scene=sc; er.layer='FF_EyeThrough'
 def sep(sock,nm):
  n=cg.nodes.new('CompositorNodeSeparateColor'); n.name=nm; cg.links.new(sock,n.inputs[0]); return n
 sec=sep(er.outputs['MMT_EyeColour'],'FF EyeThrough · EyeColour Alpha'); sm=sep(er.outputs['MMT_EyeMask'],'FF EyeThrough · EyeMask (angle gate)')
 val=cg.nodes.new('ShaderNodeValue'); val.name='FF EyeThrough Strength'; val.outputs[0].default_value=1.0
 m1=cg.nodes.new('ShaderNodeMath'); m1.name='FF EyeThrough · alpha = EyeA × EyeMask'; m1.operation='MULTIPLY'; cg.links.new(sec.outputs['Alpha'],m1.inputs[0]); cg.links.new(sm.outputs['Red'],m1.inputs[1])
 m2=cg.nodes.new('ShaderNodeMath'); m2.name='FF EyeThrough · × Strength'; m2.operation='MULTIPLY'; m2.use_clamp=True; cg.links.new(m1.outputs[0],m2.inputs[0]); cg.links.new(val.outputs[0],m2.inputs[1])
 mix,xa,xb,xo=mmt_compat.mix_node(cg,'MIX',1.0); mix.name='FF EyeThrough · eye over main (no hair occlusion)'; fac=mmt_compat.factor_socket(mix) or mix.inputs[0]; cg.links.new(m2.outputs[0],fac); cg.links.new(rl.outputs['Image'],xa); cg.links.new(er.outputs['MMT_EyeColour'],xb)
 w=sc.world.node_tree.nodes.get('Background'); bgc=tuple(w.inputs['Color'].default_value); bs=w.inputs['Strength'].default_value; bg=(bgc[0]*bs,bgc[1]*bs,bgc[2]*bs,1.0)
 ao=cg.nodes.new('CompositorNodeAlphaOver'); ao.name='FF EyeThrough · bg restore'; ao.inputs['Background'].default_value=bg; cg.links.new(xo,ao.inputs['Foreground']); cg.links.new(ao.outputs['Image'],go.inputs['Image'])
 sc.render.film_transparent=True; sc.render.use_compositing=True; sc.render.use_stamp=False
 sc['ff_eyethrough_occlusion']='FF_EyeThrough viewlayer: eye-only(眼睛/眼白/眉毛/表情) + non-hair holdout blockers, hair excluded. Eye AOV alpha × EyeMask × Strength; background restored by AlphaOver. No hair occlusion of EyeColour.'
 print('OCCLUSION_APPLIED',os.path.basename(path),'eyeFaces',len(eob.data.polygons),'blockFaces',len(bob.data.polygons),'vl',[v.name for v in sc.view_layers])
 bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if os.path.exists(P): apply(P)