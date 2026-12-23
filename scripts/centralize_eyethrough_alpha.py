import bpy,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Tune.blend']
def build_yaw_group():
 old=bpy.data.node_groups.get('FF_EyeThrough_YawMask')
 if old: bpy.data.node_groups.remove(old)
 g=bpy.data.node_groups.new('FF_EyeThrough_YawMask','ShaderNodeTree'); g.use_fake_user=False
 g.interface.new_socket('Incoming',in_out='INPUT',socket_type='NodeSocketVector'); g.interface.new_socket('Front Gate',in_out='INPUT',socket_type='NodeSocketFloat'); g.interface.new_socket('EyeMask',in_out='OUTPUT',socket_type='NodeSocketFloat')
 N=g.nodes; L=g.links; gi=N.new('NodeGroupInput'); gi.location=(-800,0); go=N.new('NodeGroupOutput'); go.location=(800,0)
 sr=N.new('ShaderNodeSeparateXYZ'); sr.name='FF_Yaw_ViewXY'; L.new(gi.outputs['Incoming'],sr.inputs[0])
 def mk(op,nm):
  q=N.new('ShaderNodeMath'); q.name=nm; q.operation=op; return q
 xx=mk('MULTIPLY','FF_Yaw_X2'); L.new(sr.outputs['X'],xx.inputs[0]); L.new(sr.outputs['X'],xx.inputs[1]); yy=mk('MULTIPLY','FF_Yaw_Y2'); L.new(sr.outputs['Y'],yy.inputs[0]); L.new(sr.outputs['Y'],yy.inputs[1])
 ss=mk('ADD','FF_Yaw_XY2'); L.new(xx.outputs[0],ss.inputs[0]); L.new(yy.outputs[0],ss.inputs[1]); ll=mk('SQRT','FF_Yaw_XYLen'); L.new(ss.outputs[0],ll.inputs[0])
 ls=mk('MAXIMUM','FF_Yaw_XYLenSafe'); L.new(ll.outputs[0],ls.inputs[0]); ls.inputs[1].default_value=0.000001
 ny=mk('MULTIPLY','FF_Yaw_NegY'); L.new(sr.outputs['Y'],ny.inputs[0]); ny.inputs[1].default_value=-1.0
 co=mk('DIVIDE','FF_Yaw_CosYaw'); L.new(ny.outputs[0],co.inputs[0]); L.new(ls.outputs[0],co.inputs[1]); co.use_clamp=True
 sca=mk('MULTIPLY','FF_Yaw_Half80Scale'); L.new(co.outputs[0],sca.inputs[0]); sca.inputs[1].default_value=0.8
 fg=mk('MULTIPLY','FF_Yaw_FinalGate'); L.new(gi.outputs['Front Gate'],fg.inputs[0]); L.new(sca.outputs[0],fg.inputs[1]); L.new(fg.outputs[0],go.inputs['EyeMask'])
 return g
def build_alpha_group():
 old=bpy.data.node_groups.get('FF_EyeThrough_Alpha')
 if old: bpy.data.node_groups.remove(old)
 g=bpy.data.node_groups.new('FF_EyeThrough_Alpha','CompositorNodeTree')
 g.interface.new_socket('Eye Colour',in_out='INPUT',socket_type='NodeSocketColor'); g.interface.new_socket('Eye Mask',in_out='INPUT',socket_type='NodeSocketColor'); g.interface.new_socket('Strength',in_out='INPUT',socket_type='NodeSocketFloat'); g.interface.new_socket('Alpha',in_out='OUTPUT',socket_type='NodeSocketFloat')
 N=g.nodes; L=g.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput')
 se=N.new('CompositorNodeSeparateColor'); se.name='FF Alpha · EyeColour.Alpha'; L.new(gi.outputs['Eye Colour'],se.inputs[0])
 sm=N.new('CompositorNodeSeparateColor'); sm.name='FF Alpha · EyeMask.Red'; L.new(gi.outputs['Eye Mask'],sm.inputs[0])
 m1=N.new('ShaderNodeMath'); m1.name='FF Alpha · EyeA × EyeMask'; m1.operation='MULTIPLY'; L.new(se.outputs['Alpha'],m1.inputs[0]); L.new(sm.outputs['Red'],m1.inputs[1])
 m2=N.new('ShaderNodeMath'); m2.name='FF Alpha · × Strength'; m2.operation='MULTIPLY'; m2.use_clamp=True; L.new(m1.outputs[0],m2.inputs[0]); L.new(gi.outputs['Strength'],m2.inputs[1]); L.new(m2.outputs[0],go.inputs['Alpha'])
 return g
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if not os.path.exists(P): continue
 bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; cg=sc.compositing_node_group
 yg=build_yaw_group()
 mats=[m for m in bpy.data.materials if m.use_nodes and m.node_tree and any(n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name=='MMT_EyeMask' for n in m.node_tree.nodes)]
 for m in mats:
  nt=m.node_tree; N=nt.nodes; L=nt.links; av=next(n for n in N if n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name=='MMT_EyeMask')
  for n in list(N):
   if n.name.startswith('FF_Yaw_') or (n.bl_idname=='ShaderNodeGroup' and n.node_tree and n.node_tree.name=='FF_EyeThrough_YawMask'): N.remove(n)
  gn=N.new('ShaderNodeGroup'); gn.name='FF EyeThrough YawMask'; gn.node_tree=yg; L.new(N['MMT_Front_Geo'].outputs['Incoming'],gn.inputs['Incoming']); L.new(N['MMT_Front_Gate'].outputs[0],gn.inputs['Front Gate'])
  for l in list(av.inputs['Value'].links): L.remove(l)
  L.new(gn.outputs['EyeMask'],av.inputs['Value'])
 # comp alpha group
 ag=build_alpha_group(); er=cg.nodes.get('FF EyeThrough · Eye Layer'); mix=cg.nodes.get('FF EyeThrough · eye over main (no hair occlusion)'); val=cg.nodes.get('FF EyeThrough Strength')
 if er is None or mix is None or val is None: print('SKIP_COMP_ALPHA',os.path.basename(P)); continue
 oldnodes=[cg.nodes.get(n) for n in ['FF EyeThrough · EyeColour Alpha','FF EyeThrough · EyeMask (angle gate)','FF EyeThrough · alpha = EyeA × EyeMask','FF EyeThrough · × Strength']]
 targets=[]
 for on in oldnodes:
  if on is not None:
   # capture factor target from the × Strength node if present
   if on.name=='FF EyeThrough · × Strength': targets=[l.to_socket for l in on.outputs[0].links]
   cg.nodes.remove(on)
 gn=cg.nodes.new('CompositorNodeGroup'); gn.name='FF EyeThrough Alpha'; gn.node_tree=ag
 cg.links.new(er.outputs['MMT_EyeColour'],gn.inputs['Eye Colour']); cg.links.new(er.outputs['MMT_EyeMask'],gn.inputs['Eye Mask']); cg.links.new(val.outputs[0],gn.inputs['Strength'])
 if not targets: print('NO_TARGET',os.path.basename(P))
 else:
  for ts in targets: cg.links.new(gn.outputs['Alpha'],ts)
 print('ALPHA_GROUPED',os.path.basename(P),'mats',len(mats),'compnodes',len(cg.nodes))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
