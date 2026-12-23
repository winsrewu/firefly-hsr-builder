import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); nt=bpy.data.materials['脸'].node_tree; hub=bpy.data.objects.get('FF_PARAM_HUB')
 if nt.nodes.get('FF_FACE Base × ShadowTint') is None:
  st=nt.nodes.new('ShaderNodeGroup'); st.node_tree=bpy.data.node_groups['MMT_Sub_ShadowTint']; st.name='FF_FACE ShadowTint (MMT)'
  mask=nt.nodes['V29 Face SDF Soft Hard Mask']
  nt.links.new(mask.outputs['Result'],st.inputs['Step Low']); nt.links.new(mask.outputs['Result'],st.inputs['Step High'])
  st.inputs['Shadow Mask'].default_value=1.0; st.inputs['Shadow Warmth'].default_value=.28; st.inputs['Shadow SSS'].default_value=.25
  bx=nt.nodes.new('ShaderNodeMixRGB'); bx.name='FF_FACE Base × ShadowTint'; bx.blend_type='MULTIPLY'; bx.inputs['Fac'].default_value=1.0
  nt.links.new(nt.nodes['FF_OFFICIAL Face_Color'].outputs['Color'],bx.inputs['Color1']); nt.links.new(st.outputs['Shadow Tint'],bx.inputs['Color2'])
  ao=nt.nodes['V24 Face AO Multiply']
  for l in list(ao.inputs['Color1'].links): nt.links.remove(l)
  nt.links.new(bx.outputs['Color'],ao.inputs['Color1'])
  for nm in ['V28 Face SDF Dynamic Mix','FF_CTRL Face Lit Colour','FF_CTRL Face Shadow Colour']:
   n=nt.nodes.get(nm)
   if n: nt.nodes.remove(n)
  if hub:
   for k in ['FF_CTRL Face Lit Colour','FF_CTRL Face Shadow Colour']:
    if k in hub.keys(): del hub[k]
  bpy.context.scene['ff_face_shading']='base=FF_OFFICIAL Face_Color.Color; MMT_Sub_ShadowTint(StepLow/High=V29 mask, ShadowMask1, Warmth.28, SSS.25); tint×base -> AO -> Emission; flat FF_CTRL Lit/Shadow colours removed'
  bpy.context.scene['ff_face_shadow_tint']='MMT_Sub_ShadowTint tint applied multiplicatively: lit(step=1)->white (base untouched), shadow(step=0)->shadow tint'
 if fn=='Firefly_HSR_Tune.blend':
  t=bpy.data.texts.get('FF_TUNE_RESET.py')
  if t:
   s=t.as_string(); s=s.replace(" 'FF_CTRL Face Lit Colour': [0.65, 0.55, 0.58, 1.0],\n",'').replace(" 'FF_CTRL Face Shadow Colour': [0.50, 0.40, 0.43, 1.0],\n",''); t.clear(); t.write(s)
 print('FACE_TINT_APPLIED',fn,'face_nodes',len(nt.nodes),'face_links',len(nt.links),'hubkeys',len([k for k in hub.keys() if k.startswith('FF_CTRL ')]) if hub else None)
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)
