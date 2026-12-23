import bpy,os,sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(BASE,fn); bpy.ops.wm.open_mainfile(filepath=P); nt=bpy.data.materials['脸'].node_tree; c=nt.nodes.get('V28 Clamp Cos')
 if c is None: raise RuntimeError('V28 Clamp Cos missing in '+P)
 old=c.inputs[1].default_value; c.inputs[1].default_value=-1.0
 sc=bpy.context.scene; sc['ff_backlight_fix']='V28 Clamp Cos Min 0 -> -1: acos covers back hemisphere; no shadow stall / side jump.'
 print('BACKLIGHT_FIXED',os.path.basename(P),old,'->',c.inputs[1].default_value); bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
