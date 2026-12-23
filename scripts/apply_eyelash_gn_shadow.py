#  eyelash -> eye cast shadow via dynamic Geometry Nodes raycast.
# EEVEE shadow maps did not carry 眉毛/睫毛 geometry to 眼睛/眼白, and the actual eye MMT
# material ignores EEVEE shadowAttenuation.  So: for every eye receiver vertex, cast a
# ray to the live sun against ONLY the 眉毛 faces below z=1.515 (the eyelash islands;
# the two eyebrow islands at z 1.517..1.527 are excluded).  Store FF_LashRayShadow attr.
# Eye materials then MULTIPLY base color by that single cast-shadow state (tone .60,.58,.68).
# Direction is driven from FF_KeySun.rotation_euler with the same formulas as world mmt_live_light.
import bpy, os, sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
TONE=(.60,.585,.68,1.0)
TRANS={'眼睛','眼白'}; CASTER='眉毛'
def ensure_helper(sc):
 e=bpy.data.objects.get('FF_LashLightDirection')
 if e is None:
  e=bpy.data.objects.new('FF_LashLightDirection',None); sc.collection.objects.link(e)
 e.empty_display_size=.05; e.hide_render=True
 if e.animation_data:
  for fc in list(e.animation_data.drivers): e.driver_remove(fc.data_path,fc.array_index)
 sun=bpy.data.objects['FF_KeySun']
 for i,ex in enumerate(['500*sin(rz)*sin(rx)','-500*cos(rz)*sin(rx)','500*cos(rx)']):
  fc=e.driver_add('location',i); d=fc.driver; d.type='SCRIPTED'; rx=d.variables.new(); rx.name='rx'; rx.type='SINGLE_PROP'; rx.targets[0].id=sun; rx.targets[0].data_path='rotation_euler[0]'; rz=d.variables.new(); rz.name='rz'; rz.type='SINGLE_PROP'; rz.targets[0].id=sun; rz.targets[0].data_path='rotation_euler[2]'; d.expression=ex
 return e
def build_gn(e):
 old=bpy.data.node_groups.get('FF_EYE_LashRayShadow')
 if old: bpy.data.node_groups.remove(old)
 ng=bpy.data.node_groups.new('FF_EYE_LashRayShadow','GeometryNodeTree'); ng.interface.new_socket(name='Geometry',in_out='INPUT',socket_type='NodeSocketGeometry'); ng.interface.new_socket(name='Geometry',in_out='OUTPUT',socket_type='NodeSocketGeometry')
 N=ng.nodes; L=ng.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput'); gi.location=(-800,200); go.location=(900,200)
 oi=N.new('GeometryNodeObjectInfo'); oi.transform_space='ORIGINAL'; oi.inputs['Object'].default_value=e; oi.label='FF lash light dir helper location'; oi.location=(-800,-100)
 vs=N.new('ShaderNodeVectorMath'); vs.operation='NORMALIZE'; vs.label='to-light direction (= world mmt_live_light)'; vs.location=(-560,-100); L.new(oi.outputs['Location'],vs.inputs[0])
 pos=N.new('GeometryNodeInputPosition'); pos.location=(-800,-300); sca=N.new('ShaderNodeVectorMath'); sca.operation='SCALE'; sca.label='ray start offset .0005m'; sca.location=(-560,-300); L.new(vs.outputs[0],sca.inputs[0]); sca.inputs['Scale'].default_value=.0005; addv=N.new('ShaderNodeVectorMath'); addv.operation='ADD'; addv.location=(-300,-200); L.new(pos.outputs[0],addv.inputs[0]); L.new(sca.outputs[0],addv.inputs[1])
 la=N.new('GeometryNodeInputNamedAttribute'); la.label='FF_LASH_CASTER face mask (lash islands only)'; la.location=(-800,-500); la.inputs['Name'].default_value='FF_LASH_CASTER'
 sep=N.new('GeometryNodeSeparateGeometry'); sep.domain='FACE'; sep.location=(-300,-450); L.new(gi.outputs[0],sep.inputs['Geometry']); L.new(la.outputs[0],sep.inputs['Selection'])
 ray=N.new('GeometryNodeRaycast'); ray.label='eye vertex ray to sun against eyelash faces'; ray.location=(0,-200); L.new(sep.outputs['Selection'],ray.inputs['Target Geometry']); L.new(addv.outputs['Vector'],ray.inputs['Source Position']); L.new(vs.outputs[0],ray.inputs['Ray Direction']); ray.inputs['Ray Length'].default_value=.5
 ea=N.new('GeometryNodeInputNamedAttribute'); ea.label='FF_EYE_RECEIVER point mask'; ea.location=(-300,20); ea.inputs['Name'].default_value='FF_EYE_RECEIVER'
 st=N.new('GeometryNodeStoreNamedAttribute'); st.data_type='FLOAT'; st.domain='POINT'; st.label='store FF_LashRayShadow (1=lash blocks sun)'; st.location=(350,180); st.inputs['Name'].default_value='FF_LashRayShadow'; L.new(gi.outputs[0],st.inputs['Geometry']); L.new(ea.outputs[0],st.inputs['Selection']); L.new(ray.outputs['Is Hit'],st.inputs['Value'])
 ga=N.new('GeometryNodeInputNamedAttribute'); ga.inputs['Name'].default_value='FF_LashRayShadow'; ga.label='stored mask'; ga.location=(570,50)
 bl=N.new('GeometryNodeBlurAttribute'); bl.label='soften vertex-resolution lash mask (1 iteration)'; bl.location=(570,250); bl.data_type='FLOAT'; L.new(ga.outputs[0],bl.inputs['Value']); bl.inputs['Iterations'].default_value=1
 st2=N.new('GeometryNodeStoreNamedAttribute'); st2.data_type='FLOAT'; st2.domain='POINT'; st2.label='store blurred FF_LashRayShadow'; st2.location=(850,180); st2.inputs['Name'].default_value='FF_LashRayShadow'; L.new(st.outputs[0],st2.inputs['Geometry']); L.new(ea.outputs[0],st2.inputs['Selection']); L.new(bl.outputs[0],st2.inputs['Value']); L.new(st2.outputs[0],go.inputs[0])
 return ng
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); sc=bpy.context.scene; e=ensure_helper(sc); ng=build_gn(e); bpy.context.view_layer.update()
 objs=[o for o in bpy.data.objects if o.type=='MESH' and any(s.material and s.material.name in (TRANS|{CASTER}) for s in o.material_slots)]
 active_objs=[]
 for ob in objs:
  if ob.name=='FF_ET_BLOCK': continue  # shared-mesh helper: its EyeThrough filter excludes eye faces, so it must stay without lash modifier
  me=ob.data; mi_by={s.material.name:i for i,s in enumerate(ob.material_slots) if s.material}; recv={mi_by[n] for n in TRANS if n in mi_by}; cast=mi_by.get(CASTER); print('LASH_OBJ',fn,ob.name,'verts',len(me.vertices),'recv',len(recv),'cast',cast)
  if not recv or cast is None: continue
  evs={v for p in me.polygons if p.material_index in recv for v in p.vertices}; cf=[p for p in me.polygons if p.material_index==cast and p.center.z<1.515]
  if not evs or not cf:
   mod=ob.modifiers.get('FF_EyeLashRayShadow')
   if mod: ob.modifiers.remove(mod)
   for nm in ['FF_LASH_CASTER','FF_EYE_RECEIVER']:
    a=me.attributes.get(nm)
    if a: me.attributes.remove(a)
   print(' LASH_SKIP',fn,ob.name,'no receiver vertices or lash faces (cleanup)'); continue
  for nm,typ,dom in [('FF_LASH_CASTER','BOOLEAN','FACE'),('FF_EYE_RECEIVER','BOOLEAN','POINT')]:
   a=me.attributes.get(nm)
   if a: me.attributes.remove(a)
  ca=me.attributes.new('FF_LASH_CASTER','BOOLEAN','FACE'); ca.data.foreach_set('value',[bool(p.material_index==cast and p.center.z<1.515) for p in me.polygons])
  ra=me.attributes.new('FF_EYE_RECEIVER','BOOLEAN','POINT'); ra.data.foreach_set('value',[i in evs for i in range(len(me.vertices))])
  print(' LASH_ATTR',fn,ob.name,'casterfaces',len(cf),'receiververts',len(evs))
  mod=ob.modifiers.get('FF_EyeLashRayShadow') or ob.modifiers.new('FF_EyeLashRayShadow','NODES'); mod.node_group=ng
  ai=next((i for i,m in enumerate(ob.modifiers) if m.type=='ARMATURE'),-1); want=ai+1 if ai>=0 else 0; cur=list(ob.modifiers).index(mod)
  if cur!=want: ob.modifiers.move(cur,want)
  print(' LASH_MOD',fn,ob.name,[m.name for m in ob.modifiers]); active_objs.append(ob.name)
 for nm in ['眼睛','眼白']:
  nt=bpy.data.materials[nm].node_tree; N=nt.nodes; L=nt.links; sh=N['mmt_shading']; src=N['mmt_base_tex']
  at=N.get('FF_GN Lash Shadow Attr'); mx=N.get('FF_GN Lash Shadow Tint')
  if at is None: at=N.new('ShaderNodeAttribute'); at.name='FF_GN Lash Shadow Attr'; at.label='GN raycast eyelash cast shadow'; at.attribute_name='FF_LashRayShadow'; at.attribute_type='GEOMETRY'
  if mx is None: mx=N.new('ShaderNodeMixRGB'); mx.name='FF_GN Lash Shadow Tint'; mx.label='eyelash cast shadow → eye base tint'; mx.blend_type='MULTIPLY'
  mx.inputs[2].default_value=TONE
  for sock,srcsock in [(mx.inputs[0],at.outputs['Fac']),(mx.inputs[1],src.outputs['Color'])]:
   for l in list(sock.links): L.remove(l)
   L.new(srcsock,sock)
  for l in list(sh.inputs['Base Color'].links): L.remove(l)
  L.new(mx.outputs[0],sh.inputs['Base Color'])
  print(' LASH_MAT',fn,nm,'nodes',len(N),'links',len(L))
 bpy.context.view_layer.update(); dg=bpy.context.evaluated_depsgraph_get()
 for on in active_objs:
  ev=bpy.data.objects[on].evaluated_get(dg); aa=ev.data.attributes.get('FF_LashRayShadow'); print(' LASH_EVAL',fn,on,aa is not None,(sum(1 for x in aa.data if x.value>.5) if aa else None))
 sc['ff_eyelash_gn_shadow']='FF_EYE_LashRayShadow: eye vertices raycast to FF_KeySun direction vs lash faces (眉毛 min z<1.515); attr FF_LashRayShadow blurred 1 iter; eye base tinted by single cast shadow state .60,.585,.68; dynamic via FF_LashLightDirection helper'
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('LASH_SAVED',fn)