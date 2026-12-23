import bpy,sys,os,importlib
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(B,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register()
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
st=importlib.import_module('miku_miku_toon.mmt_seethrough'); nm=importlib.import_module('miku_miku_toon.mmt_names')
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if not os.path.exists(P): continue
 bpy.ops.wm.open_mainfile(filepath=P); mm.register(); sc=bpy.context.scene; mats=sc.get('mmt_see_mats')
 if not mats: print('SKIP_NO_SEETHROUGH',os.path.basename(P)); continue
 pr=nm.props(bpy.context)
 if pr is None: print('SKIP_NO_PROPS',os.path.basename(P)); continue
 pr.lash_mat='眼白'; st.write_masks(bpy.context); mmw=bpy.data.materials.get('眼白'); aovs=[n.aov_name for n in mmw.node_tree.nodes if n.bl_idname=='ShaderNodeOutputAOV']; sc['ff_eyewhite_fix']='lash_mat=眼白; MMT eye AOV includes sclera'
 print('EYEWHITE_APPLIED',os.path.basename(P),'lash',pr.lash_mat,'mats',sc.get('mmt_see_mats'),'aovs',aovs)
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
