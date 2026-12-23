import bpy,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if not os.path.exists(P): continue
 bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; nt=bpy.data.materials['脸'].node_tree
 for dead in ['FF Face Threshold Linear Map','FF_CTRL Face SDF Threshold From Max','FF_CTRL Face SDF Threshold From Min','FF_CTRL Vertical Start','FF_CTRL Vertical End','FF_CTRL Vertical Gain','V28 Abs Light Z','V28 Vertical Term']:
  n=nt.nodes.get(dead)
  if n is not None: nt.nodes.remove(n)
 th=nt.nodes['V28 Face SDF Threshold + Offset']; lo=nt.nodes['V29 Face SDF Low']; hi=nt.nodes['V29 Face SDF High']
 cl=nt.nodes.get('FF Face Threshold Max Clamp')
 if cl is None:
  cl=nt.nodes.new('ShaderNodeClamp'); cl.name='FF Face Threshold Max Clamp'; cl.label='Face SDF Threshold Max (nose light)'; cl.inputs['Min'].default_value=0.0
 val=nt.nodes.get('FF_CTRL Face SDF Threshold Max')
 if val is None:
  val=nt.nodes.new('ShaderNodeValue'); val.name='FF_CTRL Face SDF Threshold Max'; val.label='Face SDF Threshold Max'; val.outputs[0].default_value=0.90
 for l in list(cl.inputs['Value'].links)+list(cl.inputs['Max'].links): nt.links.remove(l)
 nt.links.new(th.outputs[0],cl.inputs['Value']); nt.links.new(val.outputs[0],cl.inputs['Max'])
 for l in list(lo.inputs[0].links)+list(hi.inputs[0].links): nt.links.remove(l)
 nt.links.new(cl.outputs['Result'],lo.inputs[0]); nt.links.new(cl.outputs['Result'],hi.inputs[0])
 sc['ff_face_threshold_max']='0.90'; sc['ff_face_threshold_max_note']='Clamp Face SDF threshold to max. Node FF Face Threshold Max Clamp, Max from FF_CTRL Face SDF Threshold Max'
 print('FACE_THRESHOLD_CLAMP_APPLIED',os.path.basename(P),'nodes',len(nt.nodes),'links',len(nt.links))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
