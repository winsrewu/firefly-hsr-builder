import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; c=nt.nodes['FF_CTRL Face Lit Colour']; c.outputs[0].default_value=(.69,.56,.60,1); c['ff_note']='RGB of lit side. V31 darker/pinker: .69,.56,.60 (ref bright 216,197,203).'; print('LITCOLOUR',fn,tuple(round(x,3) for x in c.outputs[0].default_value)); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')