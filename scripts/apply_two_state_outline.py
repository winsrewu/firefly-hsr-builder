#  rebuild/final stage: final two-state outline.
# - FF_Outline_NoEye on Firefly_Mesh = binary whole-body no-outline mask (1 normal outline, 0 none)
# - FF_AvatarHair_OutlineAlpha on FF_AvatarHair_Chosen = binary from its FBX alpha (0/1)
# - single configurable width on FF_PARAM_HUB['FF_CTRL Outline Width'] drives BOTH modifiers' thickness by driver.
import bpy,os,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; MASK=np.load(ROOT/'scripts'/'wholebody_outline_mask.npy'); assert MASK.shape[0]==27505
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend']
import sys
a=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
if a: FILES=a
PROP='FF_CTRL Outline Width'; DEFAULT=0.00085
for fn in FILES:
 p=Path(fn); p=p if p.is_absolute() else ROOT/p; bpy.ops.wm.open_mainfile(filepath=str(p)); ob=bpy.data.objects['Firefly_Mesh']; h=bpy.data.objects['FF_AvatarHair_Chosen']; assert len(ob.data.vertices)==27505
 vg=ob.vertex_groups['FF_Outline_NoEye'];
 for w in (0,1): vg.add(np.where(MASK==w)[0].tolist(),float(w),'REPLACE')
 vgh=h.vertex_groups['FF_AvatarHair_OutlineAlpha']; got=np.array([vgh.weight(i) for i in range(len(h.data.vertices))],np.float32); b=(got>=1e-4).astype(np.float32);
 for w in (0.0,1.0): vgh.add(np.where(b==w)[0].tolist(),float(w),'REPLACE')
 hub=bpy.data.objects.get('FF_PARAM_HUB'); assert hub is not None
 if PROP not in hub: hub[PROP]=DEFAULT
 hub[PROP]=float(hub[PROP]); hub.id_properties_ui(PROP).update(min=0.0,max=0.01,soft_min=0.0001,soft_max=0.005,description='Normal outline width (m); both mmt_outline and FF_AvatarHair_Outline use this via drivers. No outline where mask=0.')
 m1=ob.modifiers['mmt_outline']; m2=h.modifiers['FF_AvatarHair_Outline']
 for m in (m1,m2):
  fc=m.driver_add('thickness'); d=fc.driver; d.type='SCRIPTED'; d.expression='w'; var=d.variables.new(); var.name='w'; var.type='SINGLE_PROP'; t=var.targets[0]; t.id=hub; t.id_type='OBJECT'; t.data_path='["FF_CTRL Outline Width"]'
 bpy.context.view_layer.update(); _dv1=[fc for fc in ob.animation_data.drivers if fc.data_path.endswith('thickness')] if ob.animation_data else []; _dv2=[fc for fc in h.animation_data.drivers if fc.data_path.endswith('thickness')] if h.animation_data else []; print('TWO_STATE',fn,'nonhair zeros',int((MASK==0).sum()),'hair zeros',int((b==0).sum()),'thick',m1.thickness,m2.thickness,'drv',len(_dv1),len(_dv2),all(fc.driver.is_valid for fc in _dv1+_dv2))
 sc=bpy.context.scene; sc['ff_outline_state']='two_state_20261222_mouth_off'; sc['ff_outline_final']='TWO STATE outline: FF_Outline_NoEye binary whole-body mask; FF_AvatarHair_OutlineAlpha binary FBX alpha; FF_PARAM_HUB[FF_CTRL Outline Width] driver for both thickness. No continuous tiers. EXTRA RULE: all mouth-interior vertices (牙齿/舌头/口腔) forced weight0.'; _=sc.pop('ff_outline_revert_note',None) if hasattr(sc,'pop') else None; bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True); print('TWO_STATE_SAVED',p)