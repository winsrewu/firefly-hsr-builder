import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; l=nt.nodes['FF_CTRL Face Lit Colour']; s=nt.nodes['FF_CTRL Face Shadow Colour']; l.outputs[0].default_value=(.50,.36,.39,1); s.outputs[0].default_value=(.44,.31,.34,1); l['ff_note']='V31 calibrated lit colour .50,.36,.39 -> render ~219,197,203 (reference bright 216,197,203).'; s['ff_note']='V31 calibrated shadow colour .44,.31,.34 -> render ~203,174,181 (reference shadow ~206,173,175).'; print('COLORPAIR',fn); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')