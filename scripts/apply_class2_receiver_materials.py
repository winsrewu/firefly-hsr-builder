#  receiver classes for the non-eye body shading:
#   Class 1 = NoL main-light toon shade only (legacy MMT Shadow Mask=1, official ramp tint Fac .25).
#   Class 2 = Gao state: lightMap.G threshold + live shadowAttenuation in FF_GAO_BodyMainLightShadow;
#             MMT NoL shadow off; full weight official body ramp (Fac=1) so the state actually changes color.
# 皮肤 already uses the same Gao MainShadow (tone path) and stays class 2 without changing its calibrated tone.
import bpy,os,sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
CLASS2={'衣领','袖子内侧','裙子内侧','鞋子饰内侧','皮肤'}
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); body=[m for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('FF_OFFICIAL Ramp UV') and m.node_tree.nodes.get('FF_OFFICIAL LightMap RGB')]
 assert len(body)==24,(fn,len(body))
 for m in body:
  nt=m.node_tree; nm=m.name; is2=nm in CLASS2; m['ff_receiver_class']=2 if is2 else 1
  if is2:
   nt.nodes['mmt_shading'].inputs['Shadow Mask'].default_value=0.0
   nt.nodes['FF_OFFICIAL Ramp tint × base'].inputs[0].default_value=(.25 if nm=='皮肤' else 1.0)
  else:
   nt.nodes['mmt_shading'].inputs['Shadow Mask'].default_value=1.0
   nt.nodes['FF_OFFICIAL Ramp tint × base'].inputs[0].default_value=.25
 print('C2_CLASSES',fn,'class2',sorted(x.name for x in body if x.name in CLASS2),'class1',len([x for x in body if x.name not in CLASS2]))
 sc=bpy.context.scene; sc['ff_receiver_classes']='Class1 NoL-only (legacy MMT, 19 body mats). Class2 Gao MainShadow (G threshold + shadowAttenuation): 皮肤 calibrated tone; 衣领/袖子内侧/裙子内侧/鞋子饰内侧 MMT shadow off + official ramp Fac1.'
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('C2_SAVED',fn)