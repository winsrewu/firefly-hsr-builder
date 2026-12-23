import bpy,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if not os.path.exists(P): continue
 bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; nt=bpy.data.materials['脸'].node_tree
 old=nt.nodes.get('FF Face Threshold Max Clamp')
 if old is not None: nt.nodes.remove(old)
 th=nt.nodes['V28 Face SDF Threshold + Offset']; lo=nt.nodes['V29 Face SDF Low']; hi=nt.nodes['V29 Face SDF High']
 mp=nt.nodes.get('FF Face Threshold Linear Map')
 if mp is not None: nt.nodes.remove(mp)
 mp=nt.nodes.new('ShaderNodeMapRange'); mp.name='FF Face Threshold Linear Map'; mp.label='Face SDF threshold linear remap From Min..From Max -> 0..Max'; mp.interpolation_type='LINEAR'; mp.clamp=True
 mp.inputs['From Min'].default_value=0.15; mp.inputs['From Max'].default_value=1.0; mp.inputs['To Min'].default_value=0.0; mp.inputs['To Max'].default_value=0.90
 val=nt.nodes.get('FF_CTRL Face SDF Threshold Max')
 if val is None:
  val=nt.nodes.new('ShaderNodeValue'); val.name='FF_CTRL Face SDF Threshold Max'; val.label='Face SDF Threshold Max'; val.outputs[0].default_value=0.90
 frommax=nt.nodes.get('FF_CTRL Face SDF Threshold From Max')
 if frommax is None:
  frommax=nt.nodes.new('ShaderNodeValue'); frommax.name='FF_CTRL Face SDF Threshold From Max'; frommax.label='Face SDF Threshold From Max'; frommax.outputs[0].default_value=1.0
 frommin=nt.nodes.get('FF_CTRL Face SDF Threshold From Min')
 if frommin is None:
  frommin=nt.nodes.new('ShaderNodeValue'); frommin.name='FF_CTRL Face SDF Threshold From Min'; frommin.label='Face SDF Threshold From Min'; frommin.outputs[0].default_value=0.15
 nt.links.new(th.outputs[0],mp.inputs['Value']); nt.links.new(val.outputs[0],mp.inputs['To Max']); nt.links.new(frommax.outputs[0],mp.inputs['From Max']); nt.links.new(frommin.outputs[0],mp.inputs['From Min'])
 for l in list(lo.inputs[0].links)+list(hi.inputs[0].links): nt.links.remove(l)
 nt.links.new(mp.outputs['Result'],lo.inputs[0]); nt.links.new(mp.outputs['Result'],hi.inputs[0])
 sc['ff_face_threshold_max']='0.90'; sc['ff_face_threshold_max_note']='Linear remap: clamp input threshold to From Min..From Max, then map to 0..FF_CTRL Face SDF Threshold Max (defaults From Min=0.0, From Max=1.0, To Max=0.90). Node FF Face Threshold Linear Map'
 print('LINEAR_REMAP_APPLIED',os.path.basename(P),'nodes',len(nt.nodes),'links',len(nt.links))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
