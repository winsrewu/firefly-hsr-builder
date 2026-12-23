import bpy,os,sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']
EXP=['500*sin(rz)*sin(rx)','-500*cos(rz)*sin(rx)','500*cos(rx)']
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(BASE,fn); bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; w=sc.world
 ds=w.animation_data.drivers if w.animation_data else []
 if sc.get('ff_light_sign_fixed')=='to_light-2026-12-22':
  print('ALREADY_FIXED',os.path.basename(P),[d.driver.expression for d in ds]); continue
 if len(ds)!=3: raise RuntimeError('expected 3 mmt_live_light drivers')
 for i,d in enumerate(ds):
  old=d.driver.expression; d.driver.expression='-('+old+')'
  print('SIGNFLIP',i,old,'->',d.driver.expression)
 sc['ff_light_sign_fixed']='to_light-2026-12-22'
 sc['ff_light_sign_note']='mmt_live_light now = -old = direction light comes from (to-light), same sense as FF_KeySun; global face+hair+body.'
 print('NEWLIGHT',tuple(round(x,1) for x in w['mmt_live_light']))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
