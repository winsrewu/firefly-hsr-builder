#  Gao follow-up: skin shadow state
# The lightMap.G threshold formula in FF_GAO_BodyMainLightShadow yields MainShadow=0 at neck pixels.
# Body ramp row 0 is almost constant (.93) so using it alone did not show the shadow state.
# Turn off the legacy MMT NoL shadow ONLY for 皮肤, and reuse one shadow state:
#   Tinted = skin_base * SkinShadowTone, Fac = 1 - MainShadow.
# Face and hair untouched. No FF_NeckMask / per-vertex special case is used.
import bpy,os,sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
TONE=(0.7735233710861716,0.6218211888825967,0.5956305774412604,1.0)  # linear, calibrated to the previous dark skin (210,162,154)
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn))
 nt=bpy.data.materials['皮肤'].node_tree; N=nt.nodes; L=nt.links; sh=N['mmt_shading']; g=N.get('FF_GAO BodyMainLightShadow')
 if g is None: raise RuntimeError('FF_GAO BodyMainLightShadow missing; run apply_gao_body_mainlight_shadow.py first')
 outs=[s.name for s in g.outputs]
 if 'MainShadow' not in outs:
  # compatibility if old saved group has no MainShadow socket: add it / connect from RampU algebra below
  raise RuntimeError('FF_GAO group has no MainShadow output; rebuild group with updated apply_gao_body_mainlight_shadow.py')
 # remove previous implementation nodes if re-run
 for nm in ['FF_GAO Skin Shadow Fac','FF_GAO Skin Shadow Tone Mix']:
  if N.get(nm) is not None: N.remove(N[nm])
 sh.inputs['Shadow Mask'].default_value=0.0
 inv=N.new('ShaderNodeMath'); inv.name='FF_GAO Skin Shadow Fac'; inv.label='1 - Gao MainShadow'; inv.operation='SUBTRACT'; inv.inputs[0].default_value=1.0; inv.use_clamp=True
 L.new(g.outputs['MainShadow'],inv.inputs[1])
 mix=N.new('ShaderNodeMixRGB'); mix.name='FF_GAO Skin Shadow Tone Mix'; mix.label='Gao shadow state → skin shadow tone'; mix.blend_type='MULTIPLY'; mix.inputs[2].default_value=TONE
 src=N['FF_OFFICIAL Ramp tint × base']; dest=sh.inputs['Base Color']
 for l in list(dest.links): L.remove(l)
 L.new(src.outputs[0],mix.inputs[1]); L.new(inv.outputs[0],mix.inputs[0]); L.new(mix.outputs[0],dest)
 sc=bpy.context.scene; sc['ff_skin_gao_state']='Gao MainShadow (lightMap.G threshold + EEVEE shadowAttenuation) -> 1-MainShadow multiply SkinShadowTone; legacy MMT Shadow Mask=0; no neck mask'
 print('SKIN_GAO_STATE_SAVED',fn,'nodes',len(N),'links',len(L),'tone',TONE[:3])
 bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True)