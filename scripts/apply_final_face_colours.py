import bpy,os
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; l=nt.nodes['FF_CTRL Face Lit Colour']; s=nt.nodes['FF_CTRL Face Shadow Colour']; l.outputs[0].default_value=(.65,.55,.58,1); s.outputs[0].default_value=(.50,.40,.43,1); l['ff_note']='V32 lit .65,.55,.58 -> render ~241,224,229 (lifted from too-dark .50; not white .73).'; s['ff_note']='V32 shadow .50,.40,.43 -> render ~215,194,201.'; print('V32_COLORPAIR',fn); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True)
print('DONE')