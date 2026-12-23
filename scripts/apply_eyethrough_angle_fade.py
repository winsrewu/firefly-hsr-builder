import bpy,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Tune.blend']
def apply(path):
 bpy.ops.wm.open_mainfile(filepath=path); sc=bpy.context.scene
 mats=[m for m in bpy.data.materials if m.use_nodes and m.node_tree and any(n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name=='MMT_EyeMask' for n in m.node_tree.nodes)]
 for m in mats:
  nt=m.node_tree; N=nt.nodes; L=nt.links
  for n in list(N):
   if n.name.startswith('FF_Yaw_'): N.remove(n)
  aov=next(n for n in N if n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name=='MMT_EyeMask'); gate=N.get('MMT_Front_Gate'); geo=N.get('MMT_Front_Geo')
  if gate is None or geo is None: print('SKIP_NO_GATE',m.name); continue
  def mk(op,nm):
   q=N.new('ShaderNodeMath'); q.name=nm; q.operation=op; return q
  sep=N.new('ShaderNodeSeparateXYZ'); sep.name='FF_Yaw_ViewXY'; L.new(geo.outputs['Incoming'],sep.inputs[0])
  xx=mk('MULTIPLY','FF_Yaw_X2'); L.new(sep.outputs['X'],xx.inputs[0]); L.new(sep.outputs['X'],xx.inputs[1])
  yy=mk('MULTIPLY','FF_Yaw_Y2'); L.new(sep.outputs['Y'],yy.inputs[0]); L.new(sep.outputs['Y'],yy.inputs[1])
  ss=mk('ADD','FF_Yaw_XY2'); L.new(xx.outputs[0],ss.inputs[0]); L.new(yy.outputs[0],ss.inputs[1])
  ll=mk('SQRT','FF_Yaw_XYLen'); L.new(ss.outputs[0],ll.inputs[0])
  ls=mk('MAXIMUM','FF_Yaw_XYLenSafe'); L.new(ll.outputs[0],ls.inputs[0]); ls.inputs[1].default_value=0.000001
  ny=mk('MULTIPLY','FF_Yaw_NegY'); L.new(sep.outputs['Y'],ny.inputs[0]); ny.inputs[1].default_value=-1.0
  co=mk('DIVIDE','FF_Yaw_CosYaw'); L.new(ny.outputs[0],co.inputs[0]); L.new(ls.outputs[0],co.inputs[1]); co.use_clamp=True
  sca=mk('MULTIPLY','FF_Yaw_Half80Scale'); L.new(co.outputs[0],sca.inputs[0]); sca.inputs[1].default_value=0.8
  fg=mk('MULTIPLY','FF_Yaw_FinalGate'); L.new(gate.outputs[0],fg.inputs[0]); L.new(sca.outputs[0],fg.inputs[1])
  for l in list(aov.inputs['Value'].links): L.remove(l)
  L.new(fg.outputs[0],aov.inputs['Value'])
 sc['ff_eyethrough_angle_fade']='alpha *= 0.8*max(0,cos yaw); yaw from Geometry.Incoming world view vector (-Incoming.y / len(Incoming.xy)); via MMT_EyeMask Value'; sc['ff_eyethrough_yaw_pivot']='view-vector relative; no driver; V25 .80 cos yaw cap (0=.80,30=.693,60=.4,90=0)'
 print('ANGLEFADE_APPLIED',os.path.basename(path),'mats',[m.name for m in mats])
 bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if os.path.exists(P): apply(P)
