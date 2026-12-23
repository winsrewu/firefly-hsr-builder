import bpy,os,sys
from pathlib import Path
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(B,'refs_v7')); from miku_miku_toon import mmt_compat
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
def apply(path):
 bpy.ops.wm.open_mainfile(filepath=path); sc=bpy.context.scene; cg=sc.compositing_node_group
 if cg is None: print('SKIP_NO_COMP',os.path.basename(path)); return
 # remove previous MMT soft group node and any old hardgate nodes (idempotent rebuild)
 for n in list(cg.nodes):
  if n.name=='MikuMikuToon See Through' or n.name.startswith('FF EyeThrough'):
   cg.nodes.remove(n)
 rl=cg.nodes.get('Render Layers'); go=next((n for n in cg.nodes if n.type=='GROUP_OUTPUT'),None)
 if rl is None or go is None: print('SKIP_NO_RLAYERS',os.path.basename(path)); return
 g=bpy.data.node_groups.get('MMT_SeeThrough_Beauty')
 if g and g.users==0: bpy.data.node_groups.remove(g)
 def sep(src,nm):
  n=cg.nodes.new('CompositorNodeSeparateColor'); n.name=nm; cg.links.new(src,n.inputs[0]); return n
 seye=sep(rl.outputs['MMT_EyeColour'],'FF EyeThrough · EyeColour Alpha'); sm=sep(rl.outputs['MMT_EyeMask'],'FF EyeThrough · EyeMask'); shr=sep(rl.outputs['Transparent'],'FF EyeThrough · Hair Alpha (Transparent pass)')
 val=cg.nodes.new('ShaderNodeValue'); val.name='FF EyeThrough Strength'; val.outputs[0].default_value=1.0
 m1=cg.nodes.new('ShaderNodeMath'); m1.name='FF EyeThrough · alpha = EyeA × EyeMask'; m1.operation='MULTIPLY'; cg.links.new(seye.outputs['Alpha'],m1.inputs[0]); cg.links.new(sm.outputs['Red'],m1.inputs[1])
 m2=cg.nodes.new('ShaderNodeMath'); m2.name='FF EyeThrough · × HairAlpha'; m2.operation='MULTIPLY'; cg.links.new(m1.outputs[0],m2.inputs[0]); cg.links.new(shr.outputs['Alpha'],m2.inputs[1])
 m3=cg.nodes.new('ShaderNodeMath'); m3.name='FF EyeThrough · × Strength'; m3.operation='MULTIPLY'; m3.use_clamp=True; cg.links.new(m2.outputs[0],m3.inputs[0]); cg.links.new(val.outputs[0],m3.inputs[1])
 mix,xa,xb,xo=mmt_compat.mix_node(cg,'MIX',1.0); mix.name='FF EyeThrough · alpha-over only on hair'; fac=mmt_compat.factor_socket(mix) or mix.inputs[0]; cg.links.new(m3.outputs[0],fac); cg.links.new(rl.outputs['Image'],xa); cg.links.new(rl.outputs['MMT_EyeColour'],xb); cg.links.new(xo,go.inputs['Image'])
 sc.render.use_stamp=False; sc.render.use_compositing=True; sc['ff_eyethrough_hardgate']='EyeColour.alpha * EyeMask * Transparent.alpha (hair) * Strength = alpha; MIX over Render Image; NO Softness/Blur'; sc['ff_eyewhite_fix']='lash_mat=眼白; MMT eye AOV includes sclera'
 print('HARDGATE_APPLIED',os.path.basename(path),len(cg.nodes),'softnodes',sum(1 for n in cg.nodes if 'Soft' in n.name or 'Blur' in n.bl_idname))
 bpy.ops.wm.save_as_mainfile(filepath=path,compress=True)
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if os.path.exists(P): apply(P)
