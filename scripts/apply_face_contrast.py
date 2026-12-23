import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); f=next(n for n in bpy.data.materials['脸'].node_tree.nodes if n.type=='GROUP' and n.node_tree and 'Shading' in n.node_tree.name); f.inputs['Contrast'].default_value=.85; f.inputs['Shadow SSS'].default_value=.06; print('FACESET',fn,f.inputs['Contrast'].default_value,f.inputs['Shadow SSS'].default_value); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')