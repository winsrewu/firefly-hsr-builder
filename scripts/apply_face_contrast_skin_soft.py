import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); sc=bpy.context.scene
    f=next(n for n in bpy.data.materials['脸'].node_tree.nodes if n.type=='GROUP' and n.node_tree and 'Shading' in n.node_tree.name)
    s=next(n for n in bpy.data.materials['皮肤'].node_tree.nodes if n.type=='GROUP' and n.node_tree and 'Shading' in n.node_tree.name)
    f.inputs['Contrast'].default_value=.55; f.inputs['Shadow SSS'].default_value=.12; s.inputs['Contrast'].default_value=.14; s.inputs['Shadow SSS'].default_value=.04; print('SET',fn,'face',f.inputs['Contrast'].default_value,f.inputs['Shadow SSS'].default_value,'skin',s.inputs['Contrast'].default_value,s.inputs['Shadow SSS'].default_value)
    sc.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')