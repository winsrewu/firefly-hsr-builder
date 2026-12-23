import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; n=nt.nodes['V19 Live Light']; n.attribute_type='VIEW_LAYER'; nt.nodes['V19 Light From Right'].operation='GREATER_THAN'; print('V27_FIX',fn,n.attribute_type,nt.nodes['V19 Light From Right'].operation); bpy.context.scene.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')