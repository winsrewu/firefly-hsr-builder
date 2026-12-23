import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree
    if nt.nodes.get('V28 Face SDF Dynamic Mask'): print('EXIST',fn); continue
    at=nt.nodes['V19 Live Light']; vm=nt.nodes.new('ShaderNodeVectorMath'); vm.name='V28 Light XY Vector'; vm.operation='MULTIPLY'; nt.links.new(at.outputs['Vector'],vm.inputs[0]); vm.inputs[1].default_value=(1,1,0)
    lg=nt.nodes.new('ShaderNodeVectorMath'); lg.name='V28 Light XY Length'; lg.operation='LENGTH'; nt.links.new(vm.outputs['Vector'],lg.inputs[0])
    dp=nt.nodes.new('ShaderNodeVectorMath'); dp.name='V28 Dot HeadForward'; dp.operation='DOT_PRODUCT'; nt.links.new(vm.outputs['Vector'],dp.inputs[0]); dp.inputs[1].default_value=(0,-1,0)
    co=nt.nodes.new('ShaderNodeMath'); co.name='V28 Cos Light Forward'; co.operation='DIVIDE'; nt.links.new(dp.outputs['Value'],co.inputs[0]); nt.links.new(lg.outputs['Value'],co.inputs[1])
    cl=nt.nodes.new('ShaderNodeClamp'); cl.name='V28 Clamp Cos'; cl.inputs['Min'].default_value=-1.0; nt.links.new(co.outputs[0],cl.inputs['Value'])
    # Half-Lambert was tried and looked worse, so the linear acos/pi angle response was kept.
    # Its visible boundary speed is uneven; apply_face_sdf_angle_curve.py adds a monotone-cubic calibration.
    ac=nt.nodes.new('ShaderNodeMath'); ac.name='V28 Angle Pi'; ac.operation='ARCCOSINE'; nt.links.new(cl.outputs['Result'],ac.inputs[0]); ac2=nt.nodes.new('ShaderNodeMath'); ac2.name='V28 Angle Normalized'; ac2.operation='DIVIDE'; nt.links.new(ac.outputs[0],ac2.inputs[0]); ac2.inputs[1].default_value=3.14159265
    sh=nt.nodes.new('ShaderNodeValue'); sh.name='V28 Face SDF Angle Offset'; sh.outputs[0].default_value=0.0; ad=nt.nodes.new('ShaderNodeMath'); ad.name='V28 Face SDF Threshold'; ad.operation='ADD'; nt.links.new(ac2.outputs[0],ad.inputs[0]); ad.inputs[1].default_value=0.0; ad2=nt.nodes.new('ShaderNodeMath'); ad2.name='V28 Face SDF Threshold + Offset'; ad2.operation='ADD'; nt.links.new(ad.outputs[0],ad2.inputs[0]); nt.links.new(sh.outputs[0],ad2.inputs[1])
    gt=nt.nodes.new('ShaderNodeMath'); gt.name='V28 Face SDF Dynamic Mask'; gt.operation='GREATER_THAN'; nt.links.new(nt.nodes['V19 SDF Selected Channel'].outputs[0],gt.inputs[0]); nt.links.new(ad2.outputs[0],gt.inputs[1])
    csh=nt.nodes.new('ShaderNodeRGB'); csh.name='V28 Face Shadow Colour'; csh.outputs[0].default_value=(.55,.49,.51,1); cli=nt.nodes.new('ShaderNodeRGB'); cli.name='V28 Face Lit Colour'; cli.outputs[0].default_value=(.73,.69,.69,1)
    mix=nt.nodes.new('ShaderNodeMixRGB'); mix.name='V28 Face SDF Dynamic Mix'; mix.blend_type='MIX'; nt.links.new(gt.outputs[0],mix.inputs['Fac']); nt.links.new(csh.outputs[0],mix.inputs['Color1']); nt.links.new(cli.outputs[0],mix.inputs['Color2']); nt.links.new(mix.outputs['Color'],nt.nodes['V24 Face AO Multiply'].inputs['Color1']); print('V28_ADDED',fn)
    bpy.context.scene.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')