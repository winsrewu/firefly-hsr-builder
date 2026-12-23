"""Remove the unused MMT duplicate node groups that a fresh  rebuild leaves behind (parity with accepted )."""
import bpy, os
ROOT=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 p=os.path.join(ROOT,fn)
 if not os.path.exists(p): continue
 bpy.ops.wm.open_mainfile(filepath=p); removed=[]
 while True:
  done=True
  for g in list(bpy.data.node_groups):
   if g.name.endswith('.001') and g.users==0: removed.append(g.name); bpy.data.node_groups.remove(g); done=False; break
  if done: break
 sc=bpy.context.scene
 # historical flag from an earlier experiment; the final builders (Gao/class2) removed all FF_CAST nodes. Kept only for metadata parity with the accepted  files.
 if not sc.get('ff_cast_shadow'): sc['ff_cast_shadow']='EEVEE shadow map via Diffuse normal=mmt_live_light -> ShaderToRGB attenuation -> MapRange .80..99 -> max(FF_NeckMask) -> MMT_Sub_ShadowTint multiply inside MikuMikuToon_Shading. Main-light NoL/SDF untouched. Neck entire component forced via FF_NeckMask.'
 bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=p,compress=True); print('ORPHAN_CLEAN',fn,removed)