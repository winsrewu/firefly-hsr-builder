import bpy,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
EYE={'眼睛','眼白','眉毛','表情'}
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if not os.path.exists(P): continue
 bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; ob=bpy.data.objects['Firefly_Mesh']; me=ob.data; mod=ob.modifiers.get('mmt_outline')
 if mod is None: print('SKIP_NO_OUTLINE',os.path.basename(P)); continue
 nm='FF_Outline_NoEye'; old=ob.vertex_groups.get(nm)
 if old: ob.vertex_groups.remove(old)
 vg=ob.vertex_groups.new(name=nm); allidx=[v.index for v in me.vertices]; vg.add(allidx,1.0,'REPLACE')
 eye_idx={i for i,s in enumerate(ob.material_slots) if s.material and s.material.name in EYE}; eye_v=list({v for p in me.polygons if p.material_index in eye_idx for v in p.vertices}); vg.add(eye_v,0.0,'REPLACE')
 mod.vertex_group=nm; mod.invert_vertex_group=False; mod.thickness_vertex_group=0.0
 sc['ff_eye_outline_cleared']='mmt_outline.vertex_group=FF_Outline_NoEye; weight0 on 眼睛/眼白/眉毛/表情 (eyes/brows/lashes); others1'
 print('EYEOUTLINE_CLEARED',os.path.basename(P),'zero',sum(1 for i in allidx if abs(vg.weight(i))<1e-6),'total',len(allidx))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
