import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; s=nt.nodes['mmt_shading'].inputs['Face SDF']; [nt.links.remove(l) for l in list(s.links)]; s.default_value=(1.0,1.0,1.0,1.0); rr=nt.nodes['V19 Face SDF Shadow Ramp']; e=rr.color_ramp.elements; e[0].position=.50; e[0].color=(.60,.53,.56,1); e[1].position=.58; print('V22SET',fn,e[0].color[:])
    sc=bpy.context.scene; sc.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')