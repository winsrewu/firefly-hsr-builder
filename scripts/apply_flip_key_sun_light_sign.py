"""Set world.mmt_live_light to the Blender-consistent surface-to-light vector.

A Blender SUN emits along local -Z, so the shading light direction is its
local +Z: the vector from the surface toward the light. The FF_KeySun driver
writes 500 * local +Z to world.mmt_live_light. This vector is shared by the
toon N.L shading, the face SDF angle and the light gates.
"""
import bpy, os, sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); argv=sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else []
FILES=argv or ["Firefly_HSR_Lookdev.blend","Firefly_HSR_Toon.blend","Firefly_HSR_Physics.blend"]
EXPR={0:"500*sin(rz)*sin(rx)",1:"-500*cos(rz)*sin(rx)",2:"500*cos(rx)"}
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(BASE,fn); bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; w=sc.world
 ds=w.animation_data.drivers if w.animation_data else []
 if len(ds)==0:
  if "mmt_live_light" not in w: raise RuntimeError("world mmt_live_light missing")
  sun=bpy.data.objects.get("FF_KeySun")
  if sun is None: raise RuntimeError("FF_KeySun missing")
  z=sun.matrix_world.to_3x3().col[2]; w["mmt_live_light"]=(500.0*float(z[0]),500.0*float(z[1]),500.0*float(z[2]))
  print("LIGHT_SIGN_STATIC",tuple(round(x,1) for x in w["mmt_live_light"]))
 elif len(ds)==3:
  for d in ds:
   i=int(d.array_index)
   if i not in EXPR: raise RuntimeError("unexpected mmt_live_light array_index %r"%i)
   old=d.driver.expression; d.driver.expression=EXPR[i]
   print("LIGHT_SIGN",i,old,"->",EXPR[i])
 else: raise RuntimeError("expected 3 mmt_live_light drivers")
 sc["ff_light_sign_fixed"]="to_light-localZ"
 sc["ff_light_sign_note"]="world.mmt_live_light = 500 * FF_KeySun local +Z = surface-to-light (Blender shading convention); shared by toon N.L, face SDF and light gates."
 w.update_tag(); bpy.context.view_layer.update()
 print("NEWLIGHT",tuple(round(x,1) for x in w["mmt_live_light"]))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)