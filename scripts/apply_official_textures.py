import bpy, os, sys
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=os.path.join(BASE,'textures')
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']
BODY_GLOW=0.35; FACE_GLOW=0.35; RAMP_MIX=0.25; AO_MIN=0.90
def IMAGE(fn,cs):
 im=bpy.data.images.get(fn)
 if im is None: im=bpy.data.images.load(os.path.join(T,fn),check_existing=False)
 im.colorspace_settings.name=cs; im.pack(); return im
def N(nt,typ,name,loc=(0,0)):
 n=nt.nodes.new(typ); n.name=name; n.label=name; n.location=loc; return n
def newlink(nt,a,b): nt.links.new(a,b)
def setonly(nt,sock,val):
 for l in list(sock.links): nt.links.remove(l)
 sock.default_value=val
def body_apply(nt):
 # expected names from  mmt body material
 base=nt.nodes['mmt_base_tex']; sh=nt.nodes['mmt_shading']; out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL')
 uv=nt.nodes['mmt_uv'].outputs['Base UV']
 bc=IMAGE('Avatar_Firefly_00_Body_Color_A_L.png','sRGB'); lm=IMAGE('Avatar_Firefly_00_Body_LightMap_L.png','Non-Color'); cw=IMAGE('Avatar_Firefly_00_Body_Cool_Ramp.png','sRGB'); ww=IMAGE('Avatar_Firefly_00_Body_Warm_Ramp.png','sRGB')
 nbc=N(nt,'ShaderNodeTexImage','FF_OFFICIAL Body_Color_A_L',(-760,760)); nbc.image=bc; nbc.extension='EXTEND'; newlink(nt,uv,nbc.inputs['Vector'])
 nlm=N(nt,'ShaderNodeTexImage','FF_OFFICIAL Body_LightMap',(-760,470)); nlm.image=lm; nlm.extension='EXTEND'; newlink(nt,uv,nlm.inputs['Vector'])
 sep=N(nt,'ShaderNodeSeparateColor','FF_OFFICIAL LightMap RGB',(-520,450)); newlink(nt,nlm.outputs['Color'],sep.inputs[0]); g=sep.outputs['Green']; a=nlm.outputs['Alpha']
 mixb=N(nt,'ShaderNodeMixRGB','FF_OFFICIAL Base × BodyColor',(-500,760)); mixb.blend_type='MIX'; mixb.inputs[0].default_value=.5; newlink(nt,base.outputs['Color'],mixb.inputs[1]); newlink(nt,nbc.outputs['Color'],mixb.inputs[2])
 ao=N(nt,'ShaderNodeMath','FF_OFFICIAL LightMap.G AO',(-330,470)); ao.operation='MULTIPLY_ADD'; ao.inputs[1].default_value=.10; ao.inputs[2].default_value=AO_MIN; newlink(nt,g,ao.inputs[0])
 baseao=N(nt,'ShaderNodeMixRGB','FF_OFFICIAL Base × AO',(-260,760)); baseao.blend_type='MULTIPLY'; baseao.inputs[0].default_value=1.0; newlink(nt,mixb.outputs[0],baseao.inputs[1]); newlink(nt,ao.outputs[0],baseao.inputs[2])
 # NoL from world mmt_live_light (V19 same source)
 atr=N(nt,'ShaderNodeAttribute','FF_OFFICIAL Live Light',(-1050,160)); atr.attribute_name='mmt_live_light'; atr.attribute_type='VIEW_LAYER'
 nv=N(nt,'ShaderNodeVectorMath','FF_OFFICIAL Normalize Light',(-860,160)); nv.operation='NORMALIZE'; newlink(nt,atr.outputs[0],nv.inputs[0])
 geo=N(nt,'ShaderNodeNewGeometry','FF_OFFICIAL Normal',(-1050,-140))
 dot=N(nt,'ShaderNodeVectorMath','FF_OFFICIAL N·L',(-650,100)); dot.operation='DOT_PRODUCT'; newlink(nt,nv.outputs['Vector'],dot.inputs[0]); newlink(nt,geo.outputs['Normal'],dot.inputs[1])
 no=N(nt,'ShaderNodeMath','FF_OFFICIAL NoL01',(-460,120)); no.operation='MULTIPLY_ADD'; no.inputs[1].default_value=.5; no.inputs[2].default_value=.5; no.use_clamp=True; newlink(nt,dot.outputs['Value'],no.inputs[0])
 ug=N(nt,'ShaderNodeMath','FF_OFFICIAL Ramp U',(-280,120)); ug.operation='ADD'; newlink(nt,no.outputs[0],ug.inputs[0]); newlink(nt,g,ug.inputs[1])
 u2=N(nt,'ShaderNodeMath','FF_OFFICIAL Ramp U half',(-100,120)); u2.operation='MULTIPLY'; u2.inputs[1].default_value=.5; u2.use_clamp=True; newlink(nt,ug.outputs[0],u2.inputs[0])
 row=N(nt,'ShaderNodeMath','FF_OFFICIAL Row A',(-460,-200)); row.operation='MULTIPLY'; row.inputs[1].default_value=8.0; newlink(nt,a,row.inputs[0])
 fl=N(nt,'ShaderNodeMath','FF_OFFICIAL Row floor',(-280,-200)); fl.operation='FLOOR'; newlink(nt,row.outputs[0],fl.inputs[0])
 rad=N(nt,'ShaderNodeMath','FF_OFFICIAL Row centre',(-100,-200)); rad.operation='ADD'; rad.inputs[1].default_value=.5; newlink(nt,fl.outputs[0],rad.inputs[0])
 rv=N(nt,'ShaderNodeMath','FF_OFFICIAL Ramp V',(80,-200)); rv.operation='DIVIDE'; rv.inputs[1].default_value=8.0; newlink(nt,rad.outputs[0],rv.inputs[0])
 ruv=N(nt,'ShaderNodeCombineXYZ','FF_OFFICIAL Ramp UV',(260,80)); newlink(nt,u2.outputs[0],ruv.inputs['X']); newlink(nt,rv.outputs[0],ruv.inputs['Y'])
 cool=N(nt,'ShaderNodeTexImage','FF_OFFICIAL Body Cool Ramp',(450,240)); cool.image=cw; cool.extension='EXTEND'; newlink(nt,ruv.outputs[0],cool.inputs['Vector'])
 warm=N(nt,'ShaderNodeTexImage','FF_OFFICIAL Body Warm Ramp',(450,0)); warm.image=ww; warm.extension='EXTEND'; newlink(nt,ruv.outputs[0],warm.inputs['Vector'])
 rm=N(nt,'ShaderNodeMixRGB','FF_OFFICIAL Cool↔Warm',(690,160)); rm.blend_type='MIX'; rm.inputs[0].default_value=.5; newlink(nt,cool.outputs['Color'],rm.inputs[1]); newlink(nt,warm.outputs['Color'],rm.inputs[2])
 tint=N(nt,'ShaderNodeMixRGB','FF_OFFICIAL Ramp tint × base',(900,600)); tint.blend_type='MULTIPLY'; tint.inputs[0].default_value=RAMP_MIX; newlink(nt,baseao.outputs[0],tint.inputs[1]); newlink(nt,rm.outputs[0],tint.inputs[2])
 setonly(nt,sh.inputs['Base Color'],(1,1,1,1)); newlink(nt,tint.outputs[0],sh.inputs['Base Color'])
 # additive official Color alpha glow
 mul=N(nt,'ShaderNodeMixRGB','FF_OFFICIAL BodyColor × alpha',(900,400)); mul.blend_type='MULTIPLY'; mul.inputs[0].default_value=1.0; newlink(nt,nbc.outputs['Color'],mul.inputs[1]); newlink(nt,nbc.outputs['Alpha'],mul.inputs[2])
 em=N(nt,'ShaderNodeEmission','FF_OFFICIAL Body glow emission',(1120,400)); em.inputs['Strength'].default_value=BODY_GLOW; newlink(nt,mul.outputs[0],em.inputs['Color'])
 add=N(nt,'ShaderNodeAddShader','FF_OFFICIAL Body Add glow',(1350,300)); newlink(nt,sh.outputs['Shading'],add.inputs[0]); newlink(nt,em.outputs[0],add.inputs[1]); newlink(nt,add.outputs[0],out.inputs['Surface'])
def base_mix(nt,imgname,cs,nodename):
 base=nt.nodes['mmt_base_tex']; sh=nt.nodes['mmt_shading']; uv=nt.nodes['mmt_uv'].outputs['Base UV']; im=IMAGE(imgname,cs); ni=N(nt,'ShaderNodeTexImage',nodename,(-760,760)); ni.image=im; ni.extension='EXTEND'; newlink(nt,uv,ni.inputs['Vector']); mx=N(nt,'ShaderNodeMixRGB',nodename+' 50/50',(-500,760)); mx.blend_type='MIX'; mx.inputs[0].default_value=.5
 targets=[l.to_socket for l in list(base.outputs['Color'].links)]
 for l in list(base.outputs['Color'].links): nt.links.remove(l)
 newlink(nt,base.outputs['Color'],mx.inputs[1]); newlink(nt,ni.outputs['Color'],mx.inputs[2])
 for t in targets: newlink(nt,mx.outputs[0],t)
 return ni

for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=fn if os.path.isabs(fn) else os.path.join(BASE,fn)); ob=bpy.data.objects.get('Firefly_Mesh'); done=0
 if ob:
  for sl in ob.material_slots:
   m=sl.material
   if not m or not m.use_nodes: continue
   nt=m.node_tree
   if nt.nodes.get('mmt_shading') is None or nt.nodes.get('mmt_base_tex') is None: continue
   if nt.nodes.get('FF_OFFICIAL Body_Color_A_L'): continue
   img=nt.nodes['mmt_base_tex'].image; inm=img.name if img else ''
   if inm=='衣服.png': body_apply(nt); m['ff_official_layers']='body_official_Maps'; done+=1
   elif inm=='头发.png': base_mix(nt,'Avatar_Firefly_00_Hair_Color.png','sRGB','FF_OFFICIAL Hair_Color'); m['ff_official_layers']='hair_Color'; done+=1
 # face: additive glow via Face_Color alpha
 m=bpy.data.materials.get('脸')
 if m and m.use_nodes and not m.node_tree.nodes.get('FF_OFFICIAL Face_Color'):
  nt=m.node_tree; e=nt.nodes['V23 Face Emission (SDF only)']; out=next(n for n in nt.nodes if n.type=='OUTPUT_MATERIAL'); tc=N(nt,'ShaderNodeTexCoord','FF_OFFICIAL Face UV',(-1000,-300)); fi=N(nt,'ShaderNodeTexImage','FF_OFFICIAL Face_Color',(-780,-300)); fi.image=IMAGE('Avatar_Firefly_00_Face_Color.png','sRGB'); fi.extension='EXTEND'; newlink(nt,tc.outputs['UV'],fi.inputs['Vector']); mul=N(nt,'ShaderNodeMixRGB','FF_OFFICIAL FaceColor × alpha',(-540,-300)); mul.blend_type='MULTIPLY'; mul.inputs[0].default_value=1.0; newlink(nt,fi.outputs['Color'],mul.inputs[1]); newlink(nt,fi.outputs['Alpha'],mul.inputs[2]); em=N(nt,'ShaderNodeEmission','FF_OFFICIAL Face glow emission',(-300,-300)); em.inputs['Strength'].default_value=FACE_GLOW; newlink(nt,mul.outputs[0],em.inputs['Color']); add=N(nt,'ShaderNodeAddShader','FF_OFFICIAL Face Add glow',(220,-140)); newlink(nt,e.outputs[0],add.inputs[0]); newlink(nt,em.outputs[0],add.inputs[1]); newlink(nt,add.outputs[0],out.inputs['Surface']); m['ff_official_layers']='face_Color_glow'; done+=1
 sc=bpy.context.scene; sc['ff_v34_official_textures']='Body Color_A_L alpha glow .35 + Body LightMap G/A + Cool/Warm Ramp .25; Hair Color 50/50; Face Color alpha glow .35'; sc['ff_texture_refresh']='2026-12-22 body_hair_color_lightmap_ramp'; print('V34_OFFICIAL_APPLIED',fn,'materials',done); bpy.ops.wm.save_as_mainfile(filepath=fn if os.path.isabs(fn) else os.path.join(BASE,fn),compress=True)