#  QoL stage: auto-layout every material / node-group / world node tree (locations only).
# Also installs FF_NODE_AUTOLAYOUT.py Text datablock for manual re-run from Blender Text Editor.
import bpy,os,sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parent
if str(HERE) not in sys.path: sys.path.insert(0,str(HERE))
import ff_node_autolayout as FF
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend']
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if a: FILES=a
TEXT=HERE/'ff_node_autolayout.py'
for fn in FILES:
 p=Path(fn); p=p if p.is_absolute() else ROOT/p; bpy.ops.wm.open_mainfile(filepath=str(p)); FF.layout_all(verbose=False); t=bpy.data.texts.get('FF_NODE_AUTOLAYOUT.py') or bpy.data.texts.new('FF_NODE_AUTOLAYOUT.py'); t.clear(); t.write(TEXT.read_text(encoding='utf-8')); t.use_fake_user=True; bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True); print('NODELAYOUT_STAGE_SAVED',p)