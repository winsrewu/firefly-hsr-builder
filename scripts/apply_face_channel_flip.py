import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; nd=nt.nodes['V19 Light From Right']; nd.operation='LESS_THAN'; print('FLIPPED_CHANNEL',fn,nd.operation); bpy.context.scene.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')