import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
FACE_TINT=(.78371057,.74881043,.71257291); FACE_TONE=(1.17092508,1.18061183,1.20839009); HAIR_HUE=(1.02435634,1.0400114,1.08177419); HAIR_TONE=(.99883803,.87432456,.75446912)
def add_driver(nt,path,expr,eye_brightness_hub=None):
 old=[fc for fc in (nt.animation_data.drivers if nt.animation_data else []) if fc.data_path==path]
 for fc in old: nt.animation_data.drivers.remove(fc)
 fc=nt.driver_add(path); d=fc.driver; d.type='SCRIPTED'; d.expression=expr; v=d.variables.new(); v.name='e'; v.type='SINGLE_PROP'; v.targets[0].id=bpy.data.objects['FF_KeySun']; v.targets[0].data_path='data.energy'
 if eye_brightness_hub is not None:
  vb=d.variables.new(); vb.name='b'; vb.type='SINGLE_PROP'; vb.targets[0].id_type='OBJECT'; vb.targets[0].id=eye_brightness_hub; vb.targets[0].data_path='["FF_CTRL Eye Region Brightness"]'
 print(' DRIVER',nt.name,path,expr)
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); sc=bpy.context.scene; fnt=bpy.data.materials['脸'].node_tree; hnt=bpy.data.materials['头发'].node_tree
 hub=bpy.data.objects.get('FF_PARAM_HUB')
 if hub is None: raise RuntimeError('FF_PARAM_HUB missing before eye brightness control')
 EB='FF_CTRL Eye Region Brightness'
 if EB not in hub.keys(): hub[EB]=0.8
 hub.id_properties_ui(EB).update(description='Brightness multiplier for 眼睛 / 眼白 / 眉毛 / 表情 (0.8 default, 0.5 = half); stacks with main-light energy response',min=0.0,max=2.0,soft_min=0.5,soft_max=1.5)
 # face new target
 fnt.nodes['FF_FACE Skin Tone Tint'].outputs[0].default_value=(*FACE_TINT,1.0); fnt.nodes['FF_FACE Shadow Tone'].outputs[0].default_value=(*FACE_TONE,1.0)
 # hair new hue and shadow tone nodes
 sh=hnt.nodes['mmt_shading']; sh.inputs['Hue'].default_value=(*HAIR_HUE,1.0)
 if hnt.nodes.get('FF_HAIR Shadow Mask Lit') is None:
  src=sh.inputs['Base Color'].links[0].from_socket
  mr=hnt.nodes.new('ShaderNodeMapRange'); mr.name='FF_HAIR Shadow Mask Lit'; mr.interpolation_type='SMOOTHSTEP'; mr.clamp=True; mr.inputs['From Min'].default_value=-.13; mr.inputs['From Max'].default_value=-.07; mr.inputs['To Min'].default_value=0.; mr.inputs['To Max'].default_value=1.; hnt.links.new(hnt.nodes['FF_REFL Hair N·L'].outputs['Value'],mr.inputs['Value'])
  sm=hnt.nodes.new('ShaderNodeMath'); sm.operation='SUBTRACT'; sm.name='FF_HAIR Shadow Mask'; sm.inputs[0].default_value=1.; hnt.links.new(mr.outputs['Result'],sm.inputs[1])
  tr=hnt.nodes.new('ShaderNodeRGB'); tr.name='FF_HAIR Shadow Tone'; tr.outputs[0].default_value=(*HAIR_TONE,1.)
  te=hnt.nodes.new('ShaderNodeMixRGB'); te.blend_type='MIX'; te.name='FF_HAIR Shadow Tone Effective'; te.inputs['Color1'].default_value=(1,1,1,1); hnt.links.new(tr.outputs[0],te.inputs['Color2']); hnt.links.new(sm.outputs[0],te.inputs['Fac'])
  mul=hnt.nodes.new('ShaderNodeMixRGB'); mul.blend_type='MULTIPLY'; mul.name='FF_HAIR Base × ShadowTone'; mul.inputs['Fac'].default_value=1.0; hnt.links.new(src,mul.inputs['Color1']); hnt.links.new(te.outputs['Color'],mul.inputs['Color2'])
  hnt.links.remove(sh.inputs['Base Color'].links[0]); hnt.links.new(mul.outputs['Color'],sh.inputs['Base Color'])
 # eyes: Use Face SDF via same mmt_face_sdf texture
 for nm in ['眼睛','眼白','眉毛','表情']:
  ent=bpy.data.materials[nm].node_tree; esh=ent.nodes['mmt_shading']; esh.inputs['Use Face SDF'].default_value=1.0
  if ent.nodes.get('FF_EYE Face SDF') is None:
   tex=ent.nodes.new('ShaderNodeTexImage'); tex.name='FF_EYE Face SDF'; tex.image=bpy.data.images['FF_HSR_FaceMap_W168_SDF_RG']; tex.interpolation='Linear'
   tc=ent.nodes.new('ShaderNodeTexCoord'); tc.name='FF_EYE Face SDF UV'
   ent.links.new(tc.outputs['UV'],tex.inputs['Vector']); ent.links.new(tex.outputs['Color'],esh.inputs['Face SDF'])
 # main light intensity drivers
 fem=fnt.nodes['V23 Face Emission (SDF only)']; fi=next(i for i,s in enumerate(fem.inputs) if s.name=='Strength')
 add_driver(fnt,'nodes["V23 Face Emission (SDF only)"].inputs['+str(fi)+'].default_value','e / 2.7')
 hi=next(i for i,s in enumerate(sh.inputs) if s.name=='Brightness'); add_driver(hnt,'nodes["mmt_shading"].inputs['+str(hi)+'].default_value','0.85 * e / 2.7')
 for nm in ['眼睛','眼白','眉毛','表情']:
  ent=bpy.data.materials[nm].node_tree; esh=ent.nodes['mmt_shading']; bi=next(i for i,s in enumerate(esh.inputs) if s.name=='Brightness'); add_driver(ent,'nodes["mmt_shading"].inputs['+str(bi)+'].default_value','e / 2.7 * b',hub)
 sc['ff_main_light_strength']='drivers: face V23 Emission Strength=e/2.7; hair mmt_shading.Brightness=.85*e/2.7; eye mats Brightness=e/2.7*b (b=FF_CTRL Eye Region Brightness); clothes/body-accessory mmt_shading.Brightness=b*e/2.7; e=FF_KeySun.data.energy; current 2.7 strong baseline'
 print('FINAL_TARGET_SAVE',fn,'face',len(fnt.nodes),len(fnt.links),'hair',len(hnt.nodes),len(hnt.links),'eyes',[(nm,len(bpy.data.materials[nm].node_tree.nodes),len(bpy.data.materials[nm].node_tree.links)) for nm in ['眼睛','眼白','眉毛','表情']])
 bpy.context.view_layer.update(); print(' DRIVERVAL',fem.inputs[fi].default_value,sh.inputs[hi].default_value)
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)
