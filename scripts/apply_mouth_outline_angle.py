"""Suppress only the user-approved mouth outline shell except near profile view, using a mesh attribute + view-angle shader gate. The mask is the authored scripts/mouth_outline_mask.npy."""
import bpy, os, numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
ATTR='FF_MouthOutlineMask'
MASK_FILE=ROOT/'scripts'/'mouth_outline_mask.npy'
MASK=np.load(MASK_FILE).astype(np.float32)
assert MASK.shape==(27505,), ('mouth_outline_mask.npy must have 27505 vertices', MASK.shape)
for fn in FILES:
    p=ROOT/fn; bpy.ops.wm.open_mainfile(filepath=str(p)); ob=bpy.data.objects['Firefly_Mesh']; me=ob.data
    m=MASK
    assert len(m)==len(me.vertices), (fn, len(m), len(me.vertices))
    old=me.attributes.get(ATTR)
    if old is not None: me.attributes.remove(old)
    at=me.attributes.new(name=ATTR,type='FLOAT',domain='POINT'); at.data.foreach_set('value',m)
    nt=bpy.data.materials['mmt_outline'].node_tree
    for nm in ['FF_MouthOutline Mask','FF_MouthOutline Head Forward','FF_MouthOutline Head Dir','FF_MouthOutline Dot','FF_MouthOutline Abs Dot','FF_MouthOutline Yaw Visibility','FF_MouthOutline Hide','FF_MouthOutline Gate']:
        n=nt.nodes.get(nm)
        if n is not None: nt.nodes.remove(n)
    hub=bpy.data.objects['FF_PARAM_HUB']
    hf=nt.nodes.new('ShaderNodeCombineXYZ'); hf.name='FF_MouthOutline Head Forward'
    for i in range(3):
        fc=hf.inputs[i].driver_add('default_value'); d=fc.driver; d.type='SCRIPTED'; d.expression='v'
        v=d.variables.new(); v.name='v'; v.type='SINGLE_PROP'; v.targets[0].id=hub; v.targets[0].data_path='["FF_CTRL Head Forward"][%d]'%i
    nrm=nt.nodes.new('ShaderNodeVectorMath'); nrm.operation='NORMALIZE'; nrm.name='FF_MouthOutline Head Dir'; nt.links.new(hf.outputs[0],nrm.inputs[0])
    dot=nt.nodes.new('ShaderNodeVectorMath'); dot.operation='DOT_PRODUCT'; dot.name='FF_MouthOutline Dot'
    nt.links.new(nt.nodes['mmt_outline_cull'].outputs['Incoming'],dot.inputs[0]); nt.links.new(nrm.outputs['Vector'],dot.inputs[1])
    ab=nt.nodes.new('ShaderNodeMath'); ab.operation='ABSOLUTE'; ab.name='FF_MouthOutline Abs Dot'; nt.links.new(dot.outputs['Value'],ab.inputs[0])
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.name='FF_MouthOutline Yaw Visibility'; mr.interpolation_type='SMOOTHSTEP'; mr.clamp=True
    nt.links.new(ab.outputs['Value'],mr.inputs['Value']); mr.inputs['From Min'].default_value=0.12; mr.inputs['From Max'].default_value=0.35; mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0
    atn=nt.nodes.new('ShaderNodeAttribute'); atn.name='FF_MouthOutline Mask'; atn.attribute_type='GEOMETRY'; atn.attribute_name=ATTR
    hide=nt.nodes.new('ShaderNodeMath'); hide.operation='MULTIPLY'; hide.name='FF_MouthOutline Hide'
    nt.links.new(atn.outputs['Fac'],hide.inputs[0]); nt.links.new(mr.outputs['Result'],hide.inputs[1])
    g=nt.nodes.new('ShaderNodeMath'); g.operation='MAXIMUM'; g.name='FF_MouthOutline Gate'; oldg=nt.nodes['mmt_outline_cull_gate']
    nt.links.new(oldg.outputs['Value'],g.inputs[0]); nt.links.new(hide.outputs[0],g.inputs[1])
    mix=nt.nodes['mmt_outline_cull_mix']; fac=mix.inputs['Factor']
    for l in list(fac.links): nt.links.remove(l)
    nt.links.new(g.outputs[0],fac)
    print('MOUTH_OUTLINE_MASK',fn,int(m.sum()),'gate',[(l.from_node.name) for l in fac.links], 'attr',ATTR)
    bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
