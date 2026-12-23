import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); 
 # HAIR
 nt=bpy.data.materials['头发'].node_tree
 if nt.nodes.get('FF_REFL Hair Gated Highlight Mask') is None:
  at=nt.nodes.new('ShaderNodeAttribute'); at.attribute_name='mmt_live_light'; at.attribute_type='VIEW_LAYER'; at.name='FF_REFL Hair Live Light'
  nl=nt.nodes.new('ShaderNodeVectorMath'); nl.operation='NORMALIZE'; nl.name='FF_REFL Hair Normalize Light'; nt.links.new(at.outputs['Vector'],nl.inputs[0])
  ng=nt.nodes.new('ShaderNodeNewGeometry'); ng.name='FF_REFL Hair Normal'
  dot=nt.nodes.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; dot.name='FF_REFL Hair N·L'; nt.links.new(nl.outputs['Vector'],dot.inputs[0]); nt.links.new(ng.outputs['Normal'],dot.inputs[1])
  mr=nt.nodes.new('ShaderNodeMapRange'); mr.name='FF_REFL Hair MainLight Gate'; mr.interpolation_type='SMOOTHSTEP'; mr.clamp=True; mr.inputs['From Min'].default_value=0.0; mr.inputs['From Max'].default_value=0.05; mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0; nt.links.new(dot.outputs['Value'],mr.inputs['Value'])
  gm=nt.nodes.new('ShaderNodeMath'); gm.operation='MULTIPLY'; gm.name='FF_REFL Hair Gated Highlight Mask'; nt.links.new(nt.nodes['V12 Hair Highlight Mask'].outputs[0],gm.inputs[0]); nt.links.new(mr.outputs['Result'],gm.inputs[1])
  bh=nt.nodes['V12 Hair Base + official Highlight']
  for l in list(bh.inputs['Fac'].links): nt.links.remove(l)
  nt.links.new(gm.outputs[0],bh.inputs['Fac'])
 # SKIRT reflection glow gate
 st=bpy.data.materials['裙子'].node_tree
 if st.nodes.get('FF_REFL Skirt Glow Gate Mix') is None:
  mr=st.nodes.new('ShaderNodeMapRange'); mr.name='FF_REFL Skirt MainLight Gate'; mr.interpolation_type='SMOOTHSTEP'; mr.clamp=True; mr.inputs['From Min'].default_value=0.0; mr.inputs['From Max'].default_value=0.05; mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0; st.links.new(st.nodes['FF_OFFICIAL N·L'].outputs['Value'],mr.inputs['Value'])
  mx=st.nodes.new('ShaderNodeMixRGB'); mx.name='FF_REFL Skirt Glow Gate Mix'; mx.blend_type='MIX'; mx.inputs['Color1'].default_value=(0,0,0,1); st.links.new(st.nodes['FF_OFFICIAL BodyColor × alpha'].outputs['Color'],mx.inputs['Color2']); st.links.new(mr.outputs['Result'],mx.inputs['Fac'])
  em=st.nodes['FF_OFFICIAL Body glow emission']
  for l in list(em.inputs['Color'].links): st.links.remove(l)
  st.links.new(mx.outputs['Color'],em.inputs['Color'])
 # marker flags
 bpy.context.scene['ff_reflection_light_gate']='Main-light N·L smoothstep(0..0.05) gates 头发 HairLightMap B highlight and 裙子 Body_Color_A_L droplet glow; 背饰铃铛 glow stays always on'
 print('REFLGATE_APPLIED',fn)
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)
