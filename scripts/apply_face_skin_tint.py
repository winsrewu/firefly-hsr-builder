import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); nt=bpy.data.materials['脸'].node_tree; bx=nt.nodes['FF_FACE Base × ShadowTint']
 if nt.nodes.get('FF_FACE Skin Tone Tint') is None:
  tin=nt.nodes.new('ShaderNodeRGB'); tin.name='FF_FACE Skin Tone Tint'; tin.outputs[0].default_value=(.70,.62,.66,1.0)
  tm=nt.nodes.new('ShaderNodeMixRGB'); tm.blend_type='MULTIPLY'; tm.name='FF_FACE Base × SkinTint'; tm.inputs['Fac'].default_value=1.0
  src=bx.inputs['Color1'].links[0].from_socket if bx.inputs['Color1'].links else nt.nodes['FF_OFFICIAL Face_Color'].outputs['Color']
  nt.links.new(src,tm.inputs['Color1']); nt.links.new(tin.outputs[0],tm.inputs['Color2'])
  for l in list(bx.inputs['Color1'].links): nt.links.remove(l)
  nt.links.new(tm.outputs['Color'],bx.inputs['Color1'])
 st=nt.nodes['FF_FACE ShadowTint (MMT)']; st.inputs['Shadow Warmth'].default_value=1.0
 print('FACE_TINT_SAVED',fn,'nodes',len(nt.nodes),'links',len(nt.links))
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)
