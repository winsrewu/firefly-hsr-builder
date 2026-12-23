import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; vm=nt.nodes.get('V32 Key ToLight'); src=nt.nodes['V19 Live Light']
    if vm:
        for l in list(nt.links):
            if l.from_node==vm:
                to=l.to_socket; nt.links.remove(l); nt.links.new(src.outputs['Vector'],to)
        nt.nodes.remove(vm); print('REMOVED_TOLIGHT',fn)
    src.label='MMT live light (driver from FF_KeySun)'; src['ff_note']='mmt_live_light is driven by FF_KeySun rotation via world drivers. Face uses the same MMT light vector convention as hair/body to keep bright side consistent.'
    sc=bpy.context.scene; sc['ff_face_side_convention']='restored MMT light vector convention for face (same side as hair/body); FF_KeySun driver retained.  colors .65 .55 .58 / .50 .40 .43.'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True); print('SAVED',fn,len(nt.nodes),len(nt.links))
print('DONE')