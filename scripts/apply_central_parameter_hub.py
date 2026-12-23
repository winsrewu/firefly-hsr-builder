import bpy,os,sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
FILES=argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
NAMES=['FF_CTRL Face Lit Colour','FF_CTRL Face Shadow Colour','FF_CTRL Light Angle Offset','FF_CTRL SDF Edge Half Width','FF_CTRL AO Amount','FF_CTRL AO Distance','FF_CTRL Vertical Start','FF_CTRL Vertical End','FF_CTRL Vertical Gain','FF_CTRL Light Side Threshold','FF_CTRL Head Forward','FF_CTRL Face SDF Threshold Max','FF_CTRL Face SDF Threshold From Max','FF_CTRL Face SDF Threshold From Min','FF_CTRL EyeThrough Max Opacity']
DESC={'FF_CTRL Face Lit Colour':'Face lit-side RGB colour','FF_CTRL Face Shadow Colour':'Face shadow-side RGB colour','FF_CTRL Light Angle Offset':'Offset added to SDF threshold; higher = more shadow','FF_CTRL SDF Edge Half Width':'Smoothstep half width around SDF threshold','FF_CTRL AO Amount':'Face AO multiply amount','FF_CTRL AO Distance':'Face AO sample distance','FF_CTRL Vertical Start':'Vertical term map-range start (abs Lz)','FF_CTRL Vertical End':'Vertical term map-range end (abs Lz)','FF_CTRL Vertical Gain':'Vertical term max addition to threshold','FF_CTRL Light Side Threshold':'X threshold for FaceMap R/G side selection','FF_CTRL Head Forward':'Head forward XYZ vector for SDF angle','FF_CTRL Face SDF Threshold Max':'Linear SDF threshold To Max: linear map From Min..From Max to To Min..this value (default 0.90); clamped at ends','FF_CTRL Face SDF Threshold From Max':'Linear SDF threshold From Max (default 1.0); inputs above this value clamp to it','FF_CTRL Face SDF Threshold From Min':'Linear SDF threshold From Min (default 0.15); inputs below this value clamp to it','FF_CTRL EyeThrough Max Opacity':'Eye-through max alpha at yaw 0 (0..1; min is always 0). alpha=EyeColour.a*yawCos*frontGate*this'}
def readnode(nt,name):
 n=nt.nodes[name]
 if n.bl_idname=='ShaderNodeRGB': return list(n.outputs[0].default_value)
 if n.bl_idname=='ShaderNodeValue': return float(n.outputs[0].default_value)
 if n.bl_idname=='ShaderNodeCombineXYZ': return [float(n.inputs[i].default_value) for i in range(3)]
 return None
def setdriver(sock,index,hub,path):
 try:
  if index is None or index<0: sock.driver_remove('default_value')
  else: sock.driver_remove('default_value',index)
 except Exception: pass
 fc=sock.driver_add('default_value',index if index is not None else -1) if index is not None else sock.driver_add('default_value')
 dr=fc.driver; dr.type='SCRIPTED'; v=dr.variables.new(); v.name='v'; v.type='SINGLE_PROP'; t=v.targets[0]; t.id_type='OBJECT'; t.id=hub; t.data_path=path; dr.expression='v'
for fn in FILES:
 P=fn if os.path.isabs(fn) else os.path.join(B,fn)
 if not os.path.exists(P): continue
 bpy.ops.wm.open_mainfile(filepath=P); sc=bpy.context.scene; nt=bpy.data.materials['脸'].node_tree; cg=sc.compositing_node_group
 hub=bpy.data.objects.get('FF_PARAM_HUB')
 if hub is None:
  hub=bpy.data.objects.new('FF_PARAM_HUB',None); coll=next((c for c in bpy.data.objects['Firefly_Mesh'].users_collection if c.name in ('FF | Firefly','FF_HSR_CHARACTER')),None) or next(iter(bpy.data.objects['Firefly_Mesh'].users_collection)); coll.objects.link(hub)
  hub.empty_display_type='PLAIN_AXES'; hub.empty_display_size=.08; hub.location=(0,0,2.0)
  root=bpy.data.objects.get('FF_Character_ROOT')
  if root: hub.parent=root
  hub['ff_usage']='FF_PARAM_HUB: all face/eye-through tuning lives here (Custom Properties). One hub per character; drives this character\'s materials by ID pointer.'
 # values: scene hub if migrating, else node values
 for k in NAMES:
  if k in sc.keys():
   v=sc[k]; v=list(v) if hasattr(v,'__len__') and not isinstance(v,str) else float(v)
   if k not in hub.keys(): hub[k]=v
  elif k not in hub.keys():
   if k=='FF_CTRL EyeThrough Max Opacity': hub[k]=0.40
   else:
    v=readnode(nt,k); hub[k]=list(v) if hasattr(v,'__len__') else float(v)
 # descriptions
 for k in NAMES:
  try: hub.id_properties_ui(k).update(description=DESC[k])
  except Exception as e: print('HUB_UIDESC_ERR',k,e)
 for k in ['FF_CTRL Face Lit Colour','FF_CTRL Face Shadow Colour']:
  try: hub.id_properties_ui(k).update(subtype='COLOR')
  except Exception as e: print('HUB_UICOLOR_ERR',k,e)
 for k in ['FF_CTRL EyeThrough Max Opacity','FF_CTRL Face SDF Threshold Max']:
  try: hub.id_properties_ui(k).update(min=0.0,max=1.0,soft_min=0.0,soft_max=1.0)
  except Exception as e: print('HUB_UIRANGE_ERR',k,e)
 try: hub.id_properties_ui('FF_CTRL Face SDF Threshold From Max').update(min=0.05,max=2.0,soft_min=0.1,soft_max=1.0)
 except Exception as e: print('HUB_UIRANGE_ERR','FF_CTRL Face SDF Threshold From Max',e)
 try: hub.id_properties_ui('FF_CTRL Face SDF Threshold From Min').update(min=-1.0,max=1.0,soft_min=-0.2,soft_max=0.5)
 except Exception as e: print('HUB_UIRANGE_ERR','FF_CTRL Face SDF Threshold From Min',e)
 # remove mirror value node (no longer needed; central=hub)
 m=nt.nodes.get('FF_CTRL EyeThrough Max Opacity')
 if m is not None: nt.nodes.remove(m)
 # yaw normalized (scale1); max opacity input
 yg=bpy.data.node_groups.get('FF_EyeThrough_YawMask')
 if yg and yg.nodes.get('FF_Yaw_Half80Scale'): yg.nodes['FF_Yaw_Half80Scale'].inputs[1].default_value=1.0
 ag=bpy.data.node_groups.get('FF_EyeThrough_Alpha')
 if ag:
  for it in ag.interface.items_tree:
   if it.in_out=='INPUT' and it.name=='Strength': it.name='Max Opacity'
 if cg:
  gn=cg.nodes.get('FF EyeThrough Alpha'); oldv=cg.nodes.get('FF EyeThrough Strength')
  if oldv: cg.nodes.remove(oldv)
  if gn:
   mi=gn.inputs.get('Max Opacity') or gn.inputs.get('Strength')
   for l in list(mi.links): cg.links.remove(l)
   mi.default_value=float(hub['FF_CTRL EyeThrough Max Opacity'])
   setdriver(mi,None,hub,'["FF_CTRL EyeThrough Max Opacity"]')
 # face FF_CTRL drivers -> hub pointer
 for n in list(nt.nodes):
  if not n.name.startswith('FF_CTRL') or n.type=='FRAME': continue
  if n.bl_idname=='ShaderNodeValue': setdriver(n.outputs[0],None,hub,'["'+n.name+'"]')
  elif n.bl_idname=='ShaderNodeRGB':
   for i in range(4): setdriver(n.outputs[0],i,hub,'["'+n.name+'"][%d]'%i)
  elif n.bl_idname=='ShaderNodeCombineXYZ':
   for i in range(3): setdriver(n.inputs[i],None,hub,'["'+n.name+'"][%d]'%i)
 frame=nt.nodes.get('FF_CTRL_FRAME'); tmax=nt.nodes.get('FF_CTRL Face SDF Threshold Max')
 if frame and tmax: tmax.parent=frame
 if frame: frame.label='FF CTRL mirror (values driven by FF_PARAM_HUB custom properties) → edit FF_PARAM_HUB'
 # remove scene-level hub props now migrated
 for k in list(sc.keys()):
  if k.startswith('FF_CTRL '): del sc[k]
 sc['ff_parameter_hub']='FF_PARAM_HUB object custom properties (per character); drivers use object ID pointer'
 sc.update_tag(); bpy.context.view_layer.update()
 print('HUB_EMPTY_APPLIED',os.path.basename(P),'hub',hub.name,'keys',len([k for k in hub.keys() if k.startswith('FF_CTRL ')]),'scene keys',len([k for k in sc.keys() if k.startswith('FF_CTRL ')]))
 bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)