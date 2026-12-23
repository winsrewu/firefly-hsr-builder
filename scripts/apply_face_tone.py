import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; e=nt.nodes['V19 Face SDF Shadow Ramp'].color_ramp.elements; e[0].color=(.55,.49,.51,1); e[1].color=(.73,.69,.69,1); print('V25FACE',fn,e[0].color[:],e[1].color[:]); bpy.context.scene.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')