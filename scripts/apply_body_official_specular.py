import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
def ramp8(nt,name,colors):
 n=nt.nodes.get(name)
 if n is None: n=nt.nodes.new('ShaderNodeValToRGB'); n.name=name
 cr=n.color_ramp; cr.interpolation='CONSTANT'
 while len(cr.elements)>1: cr.elements.remove(cr.elements[-1])
 for i,c in enumerate(colors):
  e=cr.elements[0] if i==0 else cr.elements.new(i/8.0)
  e.position=i/8.0; e.color=c
 return n
def build_group():
 old=bpy.data.node_groups.get('FF_Official_BodySpecular')
 if old: bpy.data.node_groups.remove(old)
 g=bpy.data.node_groups.new('FF_Official_BodySpecular','ShaderNodeTree')
 for nm,t in [('Normal','NodeSocketVector'),('Light','NodeSocketVector'),('Incoming','NodeSocketVector'),('LightMap','NodeSocketColor'),('RowFactor','NodeSocketFloat')]: g.interface.new_socket(nm,in_out='INPUT',socket_type=t)
 g.interface.new_socket('Specular',in_out='OUTPUT',socket_type='NodeSocketColor')
 N=g.nodes; L=g.links; gi=N.new('NodeGroupInput'); go=N.new('NodeGroupOutput')
 def vm(op,nm,a=None,b=None):
  n=N.new('ShaderNodeVectorMath'); n.operation=op; n.name=nm
  if a is not None: L.new(a,n.inputs[0])
  if b is not None: L.new(b,n.inputs[1])
  return n
 def ma(op,nm,a=None,b=None):
  n=N.new('ShaderNodeMath'); n.operation=op; n.name=nm
  if a is not None: L.new(a,n.inputs[0])
  if b is not None: L.new(b,n.inputs[1])
  return n
 nl=vm('NORMALIZE','FF_SPEC NormalizeLight',gi.outputs['Light'])
 vn=vm('NORMALIZE','FF_SPEC NormalizeView',gi.outputs['Incoming'])
 add=vm('ADD','FF_SPEC Half Add',nl.outputs['Vector'],vn.outputs['Vector']); hn=vm('NORMALIZE','FF_SPEC Half Normalize',add.outputs['Vector'])
 noh=vm('DOT_PRODUCT','FF_SPEC N dot H',gi.outputs['Normal'],hn.outputs['Vector']); nol=vm('DOT_PRODUCT','FF_SPEC N dot L',gi.outputs['Normal'],nl.outputs['Vector'])
 gate=ma('GREATER_THAN','FF_SPEC NoL>0 gate',nol.outputs['Value']); gate.inputs[1].default_value=0.0
 sep=N.new('ShaderNodeSeparateColor'); sep.name='FF_SPEC LightMap split'; L.new(gi.outputs['LightMap'],sep.inputs[0])
 thr=ma('SUBTRACT','FF_SPEC threshold 1.03-B'); thr.inputs[0].default_value=1.03; L.new(sep.outputs['Blue'],thr.inputs[1])
 # 8-row table: RGB = intensity, shininess/64, edgeSoftness
 cols=[(1.0,0.5,0.03,1.0)]*8
 pr=ramp8(g,'FF_ROW Body SpecParams',cols); L.new(gi.outputs['RowFactor'],pr.inputs['Fac'])
 sp=N.new('ShaderNodeSeparateColor'); sp.name='FF_SPEC row param split'; L.new(pr.outputs['Color'],sp.inputs[0])
 shin=ma('MULTIPLY','FF_SPEC shininess ×64',sp.outputs['Green']); shin.inputs[1].default_value=64.0
 base=ma('MAXIMUM','FF_SPEC max(NoH,.01)',noh.outputs['Value']); base.inputs[1].default_value=.01
 pwr=ma('POWER','FF_SPEC pow NoH',base.outputs[0],shin.outputs[0])
 hi=ma('ADD','FF_SPEC threshold+edge',thr.outputs[0],sp.outputs['Blue'])
 mr=N.new('ShaderNodeMapRange'); mr.name='FF_SPEC smoothstep threshold'; mr.interpolation_type='SMOOTHSTEP'; mr.clamp=True; L.new(pwr.outputs[0],mr.inputs['Value']); L.new(thr.outputs[0],mr.inputs['From Min']); L.new(hi.outputs[0],mr.inputs['From Max']); mr.inputs['To Min'].default_value=0.0; mr.inputs['To Max'].default_value=1.0
 m1=ma('MULTIPLY','FF_SPEC × LightMap.R',mr.outputs['Result'],sep.outputs['Red']); m2=ma('MULTIPLY','FF_SPEC × intensity',m1.outputs[0],sp.outputs['Red']); m3=ma('MULTIPLY','FF_SPEC × NoL gate',m2.outputs[0],gate.outputs[0])
 # 8-row SpecularF0 colour (.04 = body metallic 0 fresnel)
 cols2=[(0.04,0.04,0.04,1.0)]*8
 sr=ramp8(g,'FF_ROW Body SpecF0',cols2); L.new(gi.outputs['RowFactor'],sr.inputs['Fac'])
 cxyz=N.new('ShaderNodeCombineXYZ'); cxyz.name='FF_SPEC scalar to rgb'; L.new(m3.outputs[0],cxyz.inputs[0]); L.new(m3.outputs[0],cxyz.inputs[1]); L.new(m3.outputs[0],cxyz.inputs[2])
 mul=N.new('ShaderNodeMixRGB'); mul.blend_type='MULTIPLY'; mul.name='FF_SPEC F0 × scalar'; mul.inputs['Fac'].default_value=1.0; L.new(sr.outputs['Color'],mul.inputs['Color1']); L.new(cxyz.outputs['Vector'],mul.inputs['Color2']); L.new(mul.outputs['Color'],go.inputs['Specular'])
 return g
for fn in FILES:
 P=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn); bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene
 # undo skirt Reflection gate (AL alpha emission = always)
 sk=bpy.data.materials['裙子'].node_tree
 for n in list(sk.nodes):
  if n.name.startswith('FF_REFL Skirt '): sk.nodes.remove(n)
 em=sk.nodes.get('FF_OFFICIAL Body glow emission'); ba=sk.nodes.get('FF_OFFICIAL BodyColor × alpha')
 if em and ba:
  for l in list(em.inputs['Color'].links): sk.links.remove(l)
  sk.links.new(ba.outputs['Color'],em.inputs['Color'])
 # build group + attach to 24 body mats
 g=build_group(); bmats=[]
 for m in bpy.data.materials:
  if not m.use_nodes or not m.node_tree: continue
  if m.node_tree.nodes.get('FF_OFFICIAL N·L') and m.node_tree.nodes.get('FF_OFFICIAL Body glow emission'): bmats.append(m)
 for m in bmats:
  nt=m.node_tree; N=nt.nodes; L=nt.links
  gn=N.get('FF_OFFICIAL BodySpecular')
  if gn is None: gn=N.new('ShaderNodeGroup'); gn.name='FF_OFFICIAL BodySpecular'; gn.node_tree=g
  gn.node_tree=g
  # links
  for inp,src in [('Normal',N['FF_OFFICIAL Normal'].outputs['Normal']),('Light',N['FF_OFFICIAL Normalize Light'].outputs['Vector']),('Incoming',N['FF_OFFICIAL Normal'].outputs['Incoming']),('LightMap',N['FF_OFFICIAL Body_LightMap'].outputs['Color']),('RowFactor',N['FF_OFFICIAL Ramp V'].outputs[0])]:
   for l in list(gn.inputs[inp].links): L.remove(l)
   L.new(src,gn.inputs[inp])
  sem=N.get('FF_OFFICIAL Body Spec Emission')
  if sem is None: sem=N.new('ShaderNodeEmission'); sem.name='FF_OFFICIAL Body Spec Emission'
  for l in list(sem.inputs['Color'].links): L.remove(l)
  L.new(gn.outputs['Specular'],sem.inputs['Color']); sem.inputs['Strength'].default_value=1.0
  add=N.get('FF_OFFICIAL Body Add Specular')
  if add is None: add=N.new('ShaderNodeAddShader'); add.name='FF_OFFICIAL Body Add Specular'
  outn=next(n for n in N if n.bl_idname=='ShaderNodeOutputMaterial')
  if outn.inputs['Surface'].links and outn.inputs['Surface'].links[0].from_node!=add:
   prev=outn.inputs['Surface'].links[0].from_node
   for l in list(outn.inputs['Surface'].links): L.remove(l)
   L.new(prev.outputs[0],add.inputs[0]); L.new(sem.outputs[0],add.inputs[1]); L.new(add.outputs[0],outn.inputs['Surface'])
 sc['ff_body_specular']='Uniform official-style body spec: LightMap.R/B + NoH + noL>0; row-table via LightMap.A (8 rows). Color_A_L alpha emission always.'
 sc['ff_reflection_light_gate']='hair highlight masked by main-light N·L gate only (official hair NoL>0); skirt AL alpha emission restored always.'
 print('BODYSPEC_DONE',fn,'mats',len(bmats)); bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)