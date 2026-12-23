#  rebuild stage: replace whole 头发 block with the rigged Avatar-Hair FBX object.
# Run inside Blender (factory startup is fine). Reads the prepared rigged source object and applies it to 4 rebuilt files.
import bpy,os,numpy as np
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
SRC=ROOT/'hair_fbx_rigged_source.blend'
if not SRC.exists(): SRC=ROOT/'branches'/'hair_fbx_rigged_20261222'/'Firefly_HSR__Tune_AvatarHairRigged.blend'
print('FBXHAIR_STAGE ROOT',ROOT,'SRC',SRC)
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend']:
 p=ROOT/fn; bpy.ops.wm.open_mainfile(filepath=str(p)); ob=bpy.data.objects['Firefly_Mesh']; oldmod=ob.modifiers['mmd_armature']; oldarm=oldmod.object; assert oldarm is not None
 if bpy.data.objects.get('FF_AvatarHair_Chosen') is not None: print('FBXHAIR_STAGE already has chosen hair,skip',fn); continue
 before_objs=set(o.name for o in bpy.data.objects); before_mats=set(m.name for m in bpy.data.materials)
 with bpy.data.libraries.load(str(SRC),link=False) as (df,dt): dt.objects=['FF_AvatarHair_Chosen']
 h=dt.objects[0]; assert len(h.data.vertices)==5015 and len(h.data.polygons)==6430; ob.users_collection[0].objects.link(h)
 h.parent=ob.parent; h.parent_type=ob.parent_type; h.parent_bone=ob.parent_bone; h.matrix_parent_inverse=ob.matrix_parent_inverse.copy(); h.matrix_world=ob.matrix_world.copy()
 hm=h.modifiers['mmd_armature']; hm.object=oldarm; hm.use_vertex_groups=oldmod.use_vertex_groups; hm.use_bone_envelopes=oldmod.use_bone_envelopes; hm.use_deform_preserve_volume=oldmod.use_deform_preserve_volume; hm.use_multi_modifier=oldmod.use_multi_modifier; hm.vertex_group=oldmod.vertex_group; hm.invert_vertex_group=oldmod.invert_vertex_group
 for s in h.material_slots: nm=s.material.name if s.material else None; base=nm[:-4] if nm and nm.endswith('.001') else nm; s.material=bpy.data.materials.get(base) if nm else None
 for o in list(bpy.data.objects):
  if o.name not in before_objs and o is not h: bpy.data.objects.remove(o,do_unlink=True)
 for m in list(bpy.data.materials):
  if m.name not in before_mats and m.users==0: bpy.data.materials.remove(m)
 hi=next(i for i,s in enumerate(ob.material_slots) if s.material and s.material.name=='头发'); hv=sorted({v for poly in ob.data.polygons if poly.material_index==hi for v in poly.vertices}); assert len(hv)==4769
 vg=ob.vertex_groups.get('FF_HairSwap_OldHair') or ob.vertex_groups.new(name='FF_HairSwap_OldHair'); vg.add(hv,1.0,'REPLACE'); mm=ob.modifiers.get('FF_HairSwap_HideOldHair') or ob.modifiers.new('FF_HairSwap_HideOldHair','MASK'); mm.vertex_group='FF_HairSwap_OldHair'; mm.invert_vertex_group=True; mm.show_viewport=True; mm.show_render=True
 bpy.context.scene['ff_avatar_hair_rig']='FF_AvatarHair_Chosen appended; mmd_armature target '+str(oldarm.name)+'; old hair hidden by FF_HairSwap_HideOldHair'; bpy.context.scene['ff_model_sources_accepted']='2 compatible FBX source exports accepted (path-based; no fingerprints stored)'; h['ff_source']='FBX Hair export (both accepted exports mesh-identical)'; bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True); print('FBXHAIR_STAGE_APPLIED',fn,'armtarget',oldarm.name,'groups',len(h.vertex_groups))