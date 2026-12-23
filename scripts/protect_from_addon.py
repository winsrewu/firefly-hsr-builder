"""Guard finished files against the normally-installed MMT addon's automatic load handlers."""
import bpy, sys, os, importlib
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
fname=sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else None
if not fname: raise SystemExit('protect_from_addon.py requires a blend filename')
p=ROOT/fname
bpy.ops.wm.open_mainfile(filepath=str(p))
changed=0
for g in list(bpy.data.node_groups):
    if g.name=='MikuMikuToon_Shading': g.name='FF_Toon_Shading'; changed+=1
trees=list(bpy.data.node_groups)+[m.node_tree for m in bpy.data.materials if m.node_tree]
for t in trees:
    for n in t.nodes:
        if getattr(n,'label','')=='Main Shading': n.label='FF Main Shading'
sys.path.insert(0,str(ROOT/'refs_v7'))
mm=importlib.import_module('miku_miku_toon'); mm.register()
scn=bpy.context.scene; scn.mmt_shadow_toon=False; scn.mmt_cycles_toon=False
mm.apply_credit_stamp(scn)
scn.render.use_stamp=False; scn.render.use_stamp_note=False
scn['ff_runtime_guard']=True
bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
print('RUNTIME_GUARD_SET',fname,'renamed',changed)
