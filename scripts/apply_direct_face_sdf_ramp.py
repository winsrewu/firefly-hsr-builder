import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); sc=bpy.context.scene; nt=bpy.data.materials['脸'].node_tree; sh=nt.nodes['mmt_shading']; base=nt.nodes['mmt_base_tex']; fmap=nt.nodes['mmt_face_sdf']
    if nt.nodes.get('V19 Face SDF Shadow Ramp'): print('EXISTS',fn); continue
    sep=nt.nodes.new('ShaderNodeSeparateColor'); sep.name='V19 Facemap RGB Split'; nt.links.new(fmap.outputs['Color'],sep.inputs[0])
    at=nt.nodes.new('ShaderNodeAttribute'); at.name='V19 Live Light'; at.attribute_name='mmt_live_light'; at.attribute_type='GEOMETRY'
    sx=nt.nodes.new('ShaderNodeSeparateXYZ'); sx.name='V19 Live Light X'; nt.links.new(at.outputs['Vector'],sx.inputs[0])
    gt=nt.nodes.new('ShaderNodeMath'); gt.name='V19 Light From Right'; gt.operation='GREATER_THAN'; nt.links.new(sx.outputs['X'],gt.inputs[0]); gt.inputs[1].default_value=0.0
    sb=nt.nodes.new('ShaderNodeMath'); sb.name='V19 RminusG'; sb.operation='SUBTRACT'; nt.links.new(sep.outputs['Red'],sb.inputs[0]); nt.links.new(sep.outputs['Green'],sb.inputs[1])
    mm=nt.nodes.new('ShaderNodeMath'); mm.name='V19 Channel Pick Mul'; mm.operation='MULTIPLY'; nt.links.new(sb.outputs[0],mm.inputs[0]); nt.links.new(gt.outputs[0],mm.inputs[1])
    ad=nt.nodes.new('ShaderNodeMath'); ad.name='V19 SDF Selected Channel'; ad.operation='ADD'; nt.links.new(mm.outputs[0],ad.inputs[0]); nt.links.new(sep.outputs['Green'],ad.inputs[1])
    ramp=nt.nodes.new('ShaderNodeValToRGB'); ramp.name='V19 Face SDF Shadow Ramp'; nt.links.new(ad.outputs[0],ramp.inputs['Fac']); E=ramp.color_ramp.elements; E[0].position=.48; E[0].color=(.80,.73,.75,1); E[1].position=.58; E[1].color=(1,1,1,1)
    mul=nt.nodes.new('ShaderNodeMixRGB'); mul.name='V19 Face Base x SDF Ramp'; mul.blend_type='MULTIPLY'; mul.inputs['Fac'].default_value=1.0; nt.links.new(base.outputs['Color'],mul.inputs['Color1']); nt.links.new(ramp.outputs['Color'],mul.inputs['Color2']); nt.links.new(mul.outputs['Color'],sh.inputs['Base Color'])
    sh.inputs['Contrast'].default_value=.55; sh.inputs['Shadow SSS'].default_value=.12; print('ADDED',fn)
    sc.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')