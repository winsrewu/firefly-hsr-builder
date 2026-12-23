import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); nt=bpy.data.materials['脸'].node_tree
 nt.nodes['FF_FACE Skin Tone Tint'].outputs[0].default_value=(.5666,.5090,.5546,1.0)
 if nt.nodes.get('FF_FACE Shadow Tone') is None:
  st=nt.nodes['FF_FACE ShadowTint (MMT)']; bx=nt.nodes['FF_FACE Base × ShadowTint']; mask=nt.nodes['V29 Face SDF Soft Hard Mask'].outputs['Result']
  tone=nt.nodes.new('ShaderNodeRGB'); tone.name='FF_FACE Shadow Tone'; tone.outputs[0].default_value=(1.22517,1.33354,1.36170,1.0)
  tm=nt.nodes.new('ShaderNodeMixRGB'); tm.blend_type='MULTIPLY'; tm.name='FF_FACE ShadowTint × Tone'; tm.inputs['Fac'].default_value=1.0; nt.links.new(st.outputs['Shadow Tint'],tm.inputs['Color1']); nt.links.new(tone.outputs[0],tm.inputs['Color2'])
  gm=nt.nodes.new('ShaderNodeMixRGB'); gm.blend_type='MIX'; gm.name='FF_FACE ShadowTint Tuned'; nt.links.new(tm.outputs['Color'],gm.inputs['Color1']); nt.links.new(st.outputs['Shadow Tint'],gm.inputs['Color2']); nt.links.new(mask,gm.inputs['Fac'])
  for l in list(bx.inputs['Color2'].links): nt.links.remove(l)
  nt.links.new(gm.outputs['Color'],bx.inputs['Color2'])
 print('FACE_TARGET_APPLIED',fn,'nodes',len(nt.nodes),'links',len(nt.links))
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)
