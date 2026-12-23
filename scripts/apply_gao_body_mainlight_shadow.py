import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
def build_group():
 old=bpy.data.node_groups.get('FF_GAO_BodyMainLightShadow')
 if old: bpy.data.node_groups.remove(old)
 g=bpy.data.node_groups.new('FF_GAO_BodyMainLightShadow','ShaderNodeTree')
 g.interface.new_socket('NoL01',in_out='INPUT',socket_type='NodeSocketFloat'); g.interface.new_socket('G',in_out='INPUT',socket_type='NodeSocketFloat'); g.interface.new_socket('RampU',in_out='OUTPUT',socket_type='NodeSocketFloat'); g.interface.new_socket('MainShadow',in_out='OUTPUT',socket_type='NodeSocketFloat')
 N=g.nodes; L=g.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput')
 def math(op,nm,a=None,b=None,c=None):
  n=N.new('ShaderNodeMath'); n.operation=op; n.name=nm
  for i,v in enumerate([a,b,c]):
   if v is None: continue
   if hasattr(v,'is_output'): L.new(v,n.inputs[i])
   else: n.inputs[i].default_value=v
  return n
 at=N.new('ShaderNodeAttribute'); at.name='FF_GAO Live Light'; at.attribute_name='mmt_live_light'; at.attribute_type='VIEW_LAYER'
 vn=N.new('ShaderNodeVectorMath'); vn.operation='NORMALIZE'; vn.name='FF_GAO Light Dir'; L.new(at.outputs['Vector'],vn.inputs[0])
 d=N.new('ShaderNodeBsdfDiffuse'); d.name='FF_GAO Shadow Catcher'; d.inputs['Color'].default_value=(1,1,1,1); L.new(vn.outputs['Vector'],d.inputs['Normal'])
 sr=N.new('ShaderNodeShaderToRGB'); sr.name='FF_GAO Shadow To RGB'; L.new(d.outputs[0],sr.inputs[0])
 bw=N.new('ShaderNodeRGBToBW'); bw.name='FF_GAO Atten Raw'; L.new(sr.outputs['Color'],bw.inputs[0])
 att=N.new('ShaderNodeMapRange'); att.name='FF_GAO ShadowAttenuation'; att.interpolation_type='SMOOTHSTEP'; att.clamp=True; L.new(bw.outputs['Val'],att.inputs['Value']); att.inputs['From Min'].default_value=.80; att.inputs['From Max'].default_value=.99; att.inputs['To Min'].default_value=0.0; att.inputs['To Max'].default_value=1.0
 a=math('SUBTRACT','FF_GAO 1-G-soft',.9,gi.outputs['G']); b=math('SUBTRACT','FF_GAO 1-G+soft',1.1,gi.outputs['G'])
 ss=N.new('ShaderNodeMapRange'); ss.name='FF_GAO BodyShadow'; ss.interpolation_type='SMOOTHSTEP'; ss.clamp=True; L.new(gi.outputs['NoL01'],ss.inputs['Value']); L.new(a.outputs[0],ss.inputs['From Min']); L.new(b.outputs[0],ss.inputs['From Max']); ss.inputs['To Min'].default_value=0.0; ss.inputs['To Max'].default_value=1.0
 mb=math('MULTIPLY','FF_GAO shadow*atten',ss.outputs['Result'],att.outputs['Result']); oma=math('SUBTRACT','FF_GAO 1-atten',1.0,att.outputs['Result']); om2=math('MULTIPLY','FF_GAO .2*(1-atten)',oma.outputs[0],.2); core=math('ADD','FF_GAO lerp.20',mb.outputs[0],om2.outputs[0])
 gt=math('GREATER_THAN','FF_GAO step.05',gi.outputs['G'],.05); c1=math('MULTIPLY','FF_GAO afterstep.05',core.outputs[0],gt.outputs[0])
 lt=math('LESS_THAN','FF_GAO step.95',gi.outputs['G'],.95); oml=math('SUBTRACT','FF_GAO 1-step95',1.0,lt.outputs[0]); c2a=math('MULTIPLY','FF_GAO core*step95',c1.outputs[0],lt.outputs[0]); c2=math('ADD','FF_GAO final shadow',c2a.outputs[0],oml.outputs[0])
 ru=math('MULTIPLY_ADD','FF_GAO RampU offset .75',c2.outputs[0],.25,.75); L.new(ru.outputs[0],go.inputs['RampU']); L.new(c2.outputs[0],go.inputs['MainShadow'])
 return g
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); g=build_group()
 # shared group: remove old FF_CAST suffix layer, restore direct toon->emission
 sg=bpy.data.node_groups['MikuMikuToon_Shading']; SN=sg.nodes; SL=sg.links
 for n in list(SN):
  if n.name.startswith('FF_CAST '): SN.remove(n)
 toon=SN['MMT_Toon_Shadow_Stage']; em=SN['Emission']
 for l in list(em.inputs['Color'].links): SL.remove(l)
 SL.new(toon.outputs['Color'],em.inputs['Color'])
 # all body mats: new Ramp U
 mats=[m for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('FF_OFFICIAL Ramp UV') and m.node_tree.nodes.get('FF_OFFICIAL LightMap RGB')]
 for m in mats:
  nt=m.node_tree; nn=nt.nodes; ll=nt.links; gg=nn.get('FF_GAO BodyMainLightShadow')
  if gg is None: gg=nn.new('ShaderNodeGroup'); gg.name='FF_GAO BodyMainLightShadow'
  gg.node_tree=g; ll.new(nn['FF_OFFICIAL NoL01'].outputs[0],gg.inputs['NoL01']); ll.new(nn['FF_OFFICIAL LightMap RGB'].outputs['Green'],gg.inputs['G'])
  ruv=nn['FF_OFFICIAL Ramp UV']
  for l in list(ruv.inputs['X'].links): ll.remove(l)
  ll.new(gg.outputs['RampU'],ruv.inputs['X'])
 print('GAO_APPLIED',fn,'body mats',len(mats),'shared nodes',len(SN))
 for ui in ['Avatar_Firefly_00_Hair_Cool_Ramp.png','Avatar_Firefly_00_Hair_Warm_Ramp.png']:
  im=bpy.data.images.get(ui)
  if im: im.colorspace_settings.name='sRGB'
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)