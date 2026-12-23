import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); sc=bpy.context.scene
    for g in bpy.data.node_groups:
        for n in g.nodes:
            if n.type=='GROUP' and n.node_tree and n.node_tree.name=='MMT_Sub_FaceSDF':
                for iname,val in [('Edge Half',.012),('Threshold Shift',.18)]:
                    s=n.inputs[iname]
                    for l in list(s.links): g.links.remove(l)
                    s.default_value=val
                print('FACESDF_SET',fn,g.name,round(n.inputs['Edge Half'].default_value,4),round(n.inputs['Threshold Shift'].default_value,4))
    sc.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')