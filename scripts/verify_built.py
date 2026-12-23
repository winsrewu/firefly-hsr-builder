import bpy, os, sys, json, numpy as np
B = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
BUILD = os.path.join(B,'build')
sys.path.insert(0, os.path.join(B,'scripts'))
from ff_model_sources import ART_TEXTURE_BYTES
def _bp(fn):
    p = B + os.sep + fn
    return p if os.path.exists(p) else os.path.join(BUILD,fn)
FAIL=[]; REP={}
MOUTH_MASK_EXPECTED=int(np.load(os.path.join(B,'scripts','mouth_outline_mask.npy')).sum())
def ck(cond,msg):
    if not cond: FAIL.append(msg)
    return bool(cond)

def _check_refreshed_texture_pack(sc,label):
    for _tn,_want in ART_TEXTURE_BYTES.items():
        _im=bpy.data.images.get(_tn); _pf=_im.packed_file if _im else None
        ck(_pf is not None and _pf.size==_want, label+' packed texture bytes not the refreshed set: '+_tn+' got '+str((_pf.size if _pf else None)))
    ck(bool(sc.get('ff_texture_refresh')), label+' missing texture refresh flag')
    ck(bool(sc.get('ff_model_sources_accepted')), label+' missing dual model-source acceptance flag')

def _check_eye_object_shadow(sc,label):
    ck(bpy.data.node_groups.get('FF_EYE_LashRayShadow') is None, label+' legacy GN eyelash shadow group exists')
    ck(bpy.data.objects.get('FF_LashLightDirection') is None, label+' legacy lash light-direction helper exists')
    ck(all(m.name!='FF_EyeLashRayShadow' for o in bpy.data.objects for m in o.modifiers), label+' legacy lash raycast modifier exists')
    for _an in ('FF_LASH_CASTER','FF_EYE_RECEIVER','FF_LashRayShadow'):
        ck(all(me2.attributes.get(_an) is None for me2 in bpy.data.meshes), label+' legacy lash attribute exists '+_an)
    ck(not sc.get('ff_eyelash_gn_shadow'), label+' legacy ff_eyelash_gn_shadow flag remains')
    for _en in ('眼睛','眼白','眉毛','表情'):
        _m=bpy.data.materials.get(_en); _lnt=_m.node_tree if _m else None; _esh=_lnt.nodes.get('mmt_shading') if _lnt else None
        ck(_lnt is not None and not any(n.name.startswith('FF_GN Lash Shadow') for n in _lnt.nodes), label+' legacy lash shadow nodes remain '+_en)
        ck(_esh is not None and abs(_esh.inputs['Specular Strength'].default_value)<1e-6 and not _esh.inputs['Specular Strength'].is_linked, label+' eye material still reads EEVEE-shadowed specular '+_en)
        ck(_esh is not None and bool(_esh.inputs['Base Color'].links) and _esh.inputs['Base Color'].links[0].from_node.name=='mmt_base_tex' and _esh.inputs['Base Color'].links[0].from_socket.name=='Color', label+' eye base color not direct from texture '+_en)
        ck(bool(_m and _m.get('ff_object_shadow_exempt')), label+' eye object-shadow exemption tag missing '+_en)
        ck(_esh is not None and abs(_esh.inputs['Use Face SDF'].default_value)<1e-6 and not _esh.inputs['Face SDF'].is_linked, label+' eye material still on Face SDF toon '+_en)
    ck(bool(sc.get('ff_eye_face_sdf_disabled')), label+' ff_eye_face_sdf_disabled flag missing')

def _check_keylight_region_controls(sc,label):
    hub=bpy.data.objects.get('FF_PARAM_HUB'); sun=bpy.data.objects.get('FF_KeySun')
    fg=bpy.data.node_groups.get('FF_Toon_Shading'); g=bpy.data.node_groups.get('MMT_Sub_ToonShadow')
    nt=bpy.data.materials['脸'].node_tree if bpy.data.materials.get('脸') else None
    ck(hub is not None and sun is not None and fg is not None and g is not None and nt is not None, label+' key-light region controls prerequisites missing')
    if hub is None or sun is None or fg is None or g is None or nt is None: return
    bpy.context.view_layer.update()
    _wl=sc.world['mmt_live_light'] if sc.world is not None and 'mmt_live_light' in sc.world else None
    if _wl is None: ck(False,label+' mmt_live_light missing')
    else:
        _wv=[float(x) for x in _wl]; _z=sun.matrix_world.to_3x3().col[2]; _dot=sum(_wv[i]*float(_z[i]) for i in range(3)); _norm=sum(x*x for x in _wv)**0.5
        ck(_norm>100.0 and _dot>0.999*_norm, label+' world mmt_live_light is not along FF_KeySun local +Z (surface-to-light)')
    props=('FF_CTRL Face Key Light Lit Strength','FF_CTRL Face Key Light Shadow Strength')
    for nm in props:
        ck(nm in hub.keys() and abs(float(hub[nm])-1.0)<1e-6, label+' face key-light strength missing/not1 '+nm)
    ck('FF_CTRL Eye Key Light Lit Strength' not in hub.keys() and 'FF_CTRL Eye Key Light Shadow Strength' not in hub.keys(), label+' removed eye-key strength controls remain')
    if not all(nm in hub.keys() for nm in props): return
    for gn in (g,fg):
        gi=gn.nodes.get('Group Input')
        ck(gi is not None and not any('Override' in o.name for o in gi.outputs), label+' eye strength override inputs remain in '+gn.name)
        ck(gi is not None and 'Use Key Light Strength' in [o.name for o in gi.outputs], label+' missing Use Key Light Strength in '+gn.name)
    _ts=fg.nodes.get('MMT_Toon_Shadow_Stage')
    ck(_ts is not None and bool(_ts.inputs['Use Key Light Strength'].links) and _ts.inputs['Use Key Light Strength'].links[0].from_node.name=='Group Input', label+' Use Key Light Strength not forwarded through FF_Toon_Shading')
    _eyes=('眼睛','眼白','眉毛','表情')
    for _m in bpy.data.materials:
        _sn=_m.node_tree.nodes.get('mmt_shading') if _m.node_tree else None
        if _sn is None or _sn.node_tree!=fg: continue
        _want=0.0 if _m.name in _eyes else 1.0
        ck(abs(_sn.inputs['Use Key Light Strength'].default_value-_want)<1e-6, label+' Use Key Light Strength wrong '+_m.name)
    sfac=g.nodes.get('FF Key Light Strength Factor'); ofac=g.nodes.get('FF Key Light LitShadow Factor'); ffinal=g.nodes.get('FF Key Light Final Strength')
    ck(sfac is not None and ffinal is not None and bool(sfac.inputs['Red'].links) and sfac.inputs['Red'].links[0].from_node==ffinal, label+' key strength factor not through eye exclusion flag')
    ck(sfac is not None and ofac is not None and bool(sfac.outputs['Color'].links) and sfac.outputs['Color'].links[0].to_node==ofac, label+' global strength factor not feeding ToonShadow output')
    N=nt.nodes; v23=N.get('V23 Face Emission (SDF only)'); ff=N.get('FF_FACE Key Light LitShadow Factor')
    ck(v23 is not None and ff is not None and bool(v23.inputs['Color'].links) and v23.inputs['Color'].links[0].from_node==ff and v23.inputs['Color'].links[0].from_socket.name=='Result', label+' face main-light tint/strength not wired to face emission')
    ft=N.get('FF_FACE Key Light Tint'); fs=N.get('FF_FACE Key Light Strength Blend Mul')
    _fta=next((i for i in ft.inputs if i.identifier=='A_Color'),None) if ft else None; _ftb=next((i for i in ft.inputs if i.identifier=='B_Color'),None) if ft else None
    ck(_fta is not None and _fta.is_linked and _fta.links[0].from_node.name=='V24 Face AO Multiply', label+' face main-light tint not fed by face AO output')
    _ftd=[d for d in nt.animation_data.drivers if 'FF_FACE Key Light Tint' in d.data_path and d.data_path.endswith('default_value')] if nt.animation_data else []
    ck(ft is not None and len(_ftd)==3 and all(d.driver.is_valid for d in _ftd), label+' face main-light tint colour driver missing')
    ck(fs is not None and bool(fs.inputs[1].links) and fs.inputs[1].links[0].from_node.name=='V29 Face SDF Soft Hard Mask', label+' face key strength mask not from Face SDF mask')
    fl=N.get('FF_FACE Key Light Lit Strength'); fd=N.get('FF_FACE Key Light Shadow Strength')
    ck(fl is not None and fd is not None, label+' face key strength nodes missing')
    if fl is not None and fd is not None:
        hub['FF_CTRL Face Key Light Lit Strength']=0.5; hub['FF_CTRL Face Key Light Shadow Strength']=0.25; hub.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
        ck(abs(fl.outputs[0].default_value-0.5)<1e-4 and abs(fd.outputs[0].default_value-0.25)<1e-4, label+' face key strength drivers do not respond')
        hub['FF_CTRL Face Key Light Lit Strength']=1.0; hub['FF_CTRL Face Key Light Shadow Strength']=1.0; hub.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
    c0=list(sun.data.color); sun.data.color=(0.5,0.25,0.1); sun.update_tag(); bpy.context.view_layer.update()
    ck(_ftb is not None and all(abs(_ftb.default_value[i]-v)<1e-5 for i,v in enumerate((0.5,0.25,0.1))), label+' face main-light tint does not follow FF_KeySun.color')
    sun.data.color=c0; sun.update_tag(); bpy.context.view_layer.update()
    ck(bool(sc.get('ff_key_light_tint')), label+' ff_key_light_tint flag missing')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=_bp(fn))
    sc=bpy.context.scene; ob=bpy.data.objects.get('Firefly_Mesh'); me=ob.data if ob else None
    ck(me is not None and len(me.vertices)==27505, fn+' vertices !=27505')
    ck(me is not None and len(me.polygons)==36492, fn+' polygons !=36492')
    nt=bpy.data.materials['脸'].node_tree if bpy.data.materials.get('脸') else None
    ck(nt is not None and len(nt.nodes)==64, fn+' face nodes !=64')
    ck(nt is not None and len(nt.links)==73, fn+' face links !=73')
    ck(nt is not None and 'V32 Key ToLight' not in nt.nodes, fn+' has V32 Key ToLight')
    cc=nt.nodes.get('V28 Clamp Cos') if nt else None
    ck(cc is not None and abs(cc.inputs[1].default_value+1.0)<1e-6, fn+' V28 Clamp Cos Min must be -1 (back hemisphere)')
    ck(nt is not None and 'FF_CTRL Face Lit Colour' not in nt.nodes and 'FF_CTRL Face Shadow Colour' not in nt.nodes, fn+' old flat face lit/shadow colour controls remain')
    ck(nt is not None and 'V28 Face SDF Dynamic Mix' not in nt.nodes, fn+' old flat colour mix still present')
    _fb=nt.nodes.get('FF_FACE Base × ShadowTint') if nt else None; _fs=nt.nodes.get('FF_FACE ShadowTint (MMT)') if nt else None
    ck(_fb is not None and _fs is not None and _fb.blend_type=='MULTIPLY' and abs(_fb.inputs['Fac'].default_value-1.0)<1e-6, fn+' base×ShadowTint multiply node missing')
    ck(_fb is not None and bool(_fb.inputs['Color1'].links) and _fb.inputs['Color1'].links[0].from_node.name=='FF_FACE Base × SkinTint', fn+' face base is not base×SkinTint')
    _ftint=nt.nodes.get('FF_FACE Skin Tone Tint') if nt else None; _fsm=nt.nodes.get('FF_FACE Base × SkinTint') if nt else None
    ck(_ftint is not None and _fsm is not None and _fsm.blend_type=='MULTIPLY' and abs(_fsm.inputs['Fac'].default_value-1.0)<1e-6, fn+' face skin tint multiply missing')
    ck(_ftint is not None and all(abs(_ftint.outputs[0].default_value[i]-v)<.001 for i,v in enumerate((.78371057,.74881043,.71257291))), fn+' face skin tint tuple not new target')
    ck(_fs is not None and abs(_fs.inputs['Shadow Warmth'].default_value-1.0)<1e-6, fn+' face Shadow Warmth should be 1.0 like skin')
    _ftone=nt.nodes.get('FF_FACE Shadow Tone') if nt else None; _ftm=nt.nodes.get('FF_FACE ShadowTint × Tone') if nt else None; _fgm=nt.nodes.get('FF_FACE ShadowTint Tuned') if nt else None
    ck(_ftone is not None and all(abs(_ftone.outputs[0].default_value[i]-v)<.001 for i,v in enumerate((1.17092508,1.18061183,1.20839009))), fn+' face Shadow Tone tuple not target')
    ck(_ftm is not None and _ftm.blend_type=='MULTIPLY' and _fgm is not None and _fgm.blend_type=='MIX' and bool(_fgm.inputs['Fac'].links) and _fgm.inputs['Fac'].links[0].from_node.name=='V29 Face SDF Soft Hard Mask', fn+' face ShadowTone gating nodes missing')
    ck(nt is not None and bool(_fb.inputs['Color2'].links) and _fb.inputs['Color2'].links[0].from_node.name=='FF_FACE ShadowTint Tuned', fn+' base×shadow does not use tuned ShadowTint')
    ck(_fs is not None and _fs.node_tree is not None and _fs.node_tree.name=='MMT_Sub_ShadowTint' and bool(_fs.inputs['Step Low'].links) and _fs.inputs['Step Low'].links[0].from_node.name=='V29 Face SDF Soft Hard Mask' and bool(_fs.inputs['Step High'].links) and _fs.inputs['Step High'].links[0].from_node.name=='V29 Face SDF Soft Hard Mask', fn+' face ShadowTint not driven by V29 mask')
    _aom=nt.nodes.get('V24 Face AO Multiply') if nt else None
    ck(_aom is not None and bool(_aom.inputs['Color1'].links) and _aom.inputs['Color1'].links[0].from_node.name=='FF_FACE Base × ShadowTint', fn+' face AO not fed by base×ShadowTint')
    im=nt.nodes['mmt_face_sdf'].image if nt and 'mmt_face_sdf' in nt.nodes else None
    mx=0.0
    if im:
        w,h=im.size; a=np.empty(w*h*4,np.float32); im.pixels.foreach_get(a); mx=float(a.reshape(h,w,4)[:,:,0].max())
    ck(mx>0.9, fn+' FaceMap SDF is zero/missing (max %.3f)'%mx)
    nm={i.name for i in bpy.data.images if i.source=='FILE'}
    ck('Avatar_Firefly_00_Hair_LightMap.png' in nm, fn+' missing official HairLightMap')
    ck('FF_HairLightMap_Soft.png' not in nm, fn+' still uses V13 soft HairLightMap')
    for nmx in ['Avatar_Firefly_00_Body_Color_A_L.png','Avatar_Firefly_00_Body_LightMap_L.png','Avatar_Firefly_00_Body_Warm_Ramp.png','Avatar_Firefly_00_Body_Cool_Ramp.png','Avatar_Firefly_00_Face_Color.png','Avatar_Firefly_00_Hair_Color.png']:
        ck(nmx in nm, fn+' missing official '+nmx)
    ck(len(nm)==18, fn+' FILE image count !=18: %d'%len(nm))
    _check_refreshed_texture_pack(sc,fn)
    ck('FF_OFFICIAL Face_Color' in nt.nodes and 'FF_OFFICIAL Face glow emission' in nt.nodes, fn+' missing official face glow nodes')
    hnt=bpy.data.materials['头发'].node_tree; ck('FF_OFFICIAL Hair_Color 50/50' in hnt.nodes, fn+' missing official Hair_Color mix')
    ck('FF_REFL Hair Gated Highlight Mask' in hnt.nodes and 'FF_REFL Hair MainLight Gate' in hnt.nodes, fn+' missing hair highlight N·L gate')
    sknt=bpy.data.materials['裙子'].node_tree; ck('FF_REFL Skirt Glow Gate Mix' not in sknt.nodes, fn+' old skirt AL-alpha gate still present (should be always emission)')
    ck(not any(n.name.startswith('FF_REFL') for n in bpy.data.materials['背饰铃铛'].node_tree.nodes), fn+' back-bell always-on light must not be reflection-gated')
    _bsg=bpy.data.node_groups.get('FF_Official_BodySpecular')
    ck(_bsg is not None and _bsg.nodes.get('FF_SPEC N dot H') is not None and _bsg.nodes.get('FF_ROW Body SpecParams') is not None and _bsg.nodes.get('FF_ROW Body SpecF0') is not None, fn+' official body specular group/row ramps missing')
    _bsm=[m for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('FF_OFFICIAL BodySpecular') is not None]
    ck(len(_bsm)==24, fn+' body specular material count !=24: '+str(len(_bsm)))
    _bem=sknt.nodes.get('FF_OFFICIAL Body glow emission')
    ck(bool(_bem) and bool(_bem.inputs['Color'].links) and _bem.inputs['Color'].links[0].from_node.name=='FF_OFFICIAL BodyColor × alpha', fn+' skirt emission not restored to always-on alpha glow')
    bcut=sum(1 for ssl in ob.material_slots if ssl.material and ssl.material.use_nodes and 'FF_OFFICIAL Body_LightMap' in ssl.material.node_tree.nodes)
    ck(bcut==24, fn+' official body map material count !=24: %d'%bcut)
    ds=sc.world.animation_data.drivers if sc.world and sc.world.animation_data else []
    ck(len(ds)==3 and all(d.driver.is_valid for d in ds), fn+' world drivers count/valid')
    ck(sc.get('ff_light_sign_fixed')=='to_light-localZ', fn+' light sign fix flag missing')
    ck('眼白' in (sc.get('mmt_see_mats') or []), fn+' eye white missing from MMT SeeThrough')
    ewm=bpy.data.materials.get('眼白'); ewa=[n.aov_name for n in ewm.node_tree.nodes if n.bl_idname=='ShaderNodeOutputAOV'] if ewm and ewm.use_nodes else []
    ck('MMT_EyeColour' in ewa and 'MMT_EyeMask' in ewa, fn+' eye white missing EyeColour/EyeMask AOV nodes')
    _yg=bpy.data.node_groups.get('FF_EyeThrough_YawMask'); _ag=bpy.data.node_groups.get('FF_EyeThrough_Alpha')
    ck(_yg is not None and _ag is not None, fn+' shared alpha groups missing')
    if _yg:
        ck(_yg.nodes.get('FF_Yaw_CosYaw') is not None and abs(_yg.nodes['FF_Yaw_Half80Scale'].inputs[1].default_value-1.0)<1e-6, fn+' yaw group formula missing/scale not normalized (1.0)')
        _gv=_yg.nodes['FF_Yaw_ViewXY'].inputs[0].links
        ck(bool(_gv) and _gv[0].from_node.bl_idname=='NodeGroupInput' and _gv[0].from_socket.name=='Incoming', fn+' yaw group Incoming not connected')
    for _m in ['眼睛','眼白','眉毛']:
        _nt=bpy.data.materials[_m].node_tree; _av=next(n for n in _nt.nodes if n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name=='MMT_EyeMask')
        _gn=next((n for n in _nt.nodes if n.bl_idname=='ShaderNodeGroup' and n.node_tree==_yg),None)
        ck(_gn is not None, fn+' material missing shared yaw group '+_m)
        ck(bool(_av.inputs['Value'].links) and _av.inputs['Value'].links[0].from_node==_gn, fn+' EyeMask Value not fed by shared yaw group '+_m)
        ck(bool(_gn.inputs['Incoming'].links) and _gn.inputs['Incoming'].links[0].from_node.name=='MMT_Front_Geo' and _gn.inputs['Incoming'].links[0].from_socket.name=='Incoming', fn+' yaw group Incoming source wrong '+_m)
        ck(bool(_gn.inputs['Front Gate'].links) and _gn.inputs['Front Gate'].links[0].from_node.name=='MMT_Front_Gate', fn+' yaw group FrontGate source wrong '+_m)
        ck(not any(n.name.startswith('FF_Yaw_') for n in _nt.nodes), fn+' old per-material FF_Yaw nodes remain '+_m)
    ck(bool(sc.get('ff_eyethrough_angle_fade')), fn+' angle fade flag missing')
    _cl=nt.nodes.get('FF Face Threshold Max Clamp'); _cv=nt.nodes.get('FF_CTRL Face SDF Threshold Max')
    ck(_cl is not None and _cv is not None and _cl.bl_idname=='ShaderNodeClamp' and abs(_cv.outputs[0].default_value-0.90)<1e-6, fn+' face threshold clamp or FF_CTRL value missing or not .90')
    ck(_cl is not None and abs(_cl.inputs['Min'].default_value)<1e-6 and bool(_cl.inputs['Max'].links) and _cl.inputs['Max'].links[0].from_node.name=='FF_CTRL Face SDF Threshold Max', fn+' Face SDF threshold clamp range not linked to FF_CTRL Max')
    ck(_cl is not None and bool(_cl.inputs['Value'].links) and _cl.inputs['Value'].links[0].from_node.name=='V28 Face SDF Threshold + Offset', fn+' Face SDF threshold clamp input not from V28 threshold+offset')
    ck(_cl is not None and bool(_cl.outputs['Result'].links) and all(l.to_node.name in ('V29 Face SDF Low','V29 Face SDF High') for l in _cl.outputs['Result'].links), fn+' threshold clamp not wired to V29 Low/High')
    ck(nt.nodes.get('FF Face Threshold Linear Map') is None and nt.nodes.get('FF_CTRL Face SDF Threshold From Max') is None and nt.nodes.get('FF_CTRL Face SDF Threshold From Min') is None, fn+' old face threshold linear remap still present')
    ck(nt.nodes.get('V28 Abs Light Z') is None and nt.nodes.get('V28 Vertical Term') is None, fn+' old face vertical-term nodes still present')
    _fc=nt.nodes.get('FF Face SDF Angle Curve')
    ck(_fc is not None and _fc.bl_idname=='ShaderNodeFloatCurve' and len(_fc.mapping.curves[0].points)==49, fn+' Face SDF Angle Curve FloatCurve missing or not 49 points')
    if _fc is not None and len(_fc.mapping.curves[0].points)==49:
        _fm=_fc.mapping; _fmp=_fm.curves[0]; _vals=[_fm.evaluate(_fmp,x) for x in (0.0,0.25,0.5,0.75,1.0)]
        ck(abs(_vals[0])<1e-6 and abs(_vals[-1]-0.9)<1e-4 and all(_vals[i]<=_vals[i+1]+1e-6 for i in range(4)), fn+' Face SDF Angle Curve endpoints/monotonicity wrong '+repr(_vals))
        ck(all(p.handle_type=='AUTO_CLAMPED' for p in _fmp.points), fn+' Face SDF Angle Curve handles not AUTO_CLAMPED')
        ck(_fc.inputs['Value'].links and _fc.inputs['Value'].links[0].from_node.name=='V28 Face SDF Threshold' and _fc.outputs[0].links and _fc.outputs[0].links[0].to_node.name=='FF Face SDF Curve Blend', fn+' Face SDF Angle Curve not wired to the linear/calibrated blend')
    _fbl=nt.nodes.get('FF Face SDF Curve Blend'); _fmix=nt.nodes.get('FF_CTRL Face SDF Curve Mix')
    ck(_fbl is not None and _fbl.bl_idname=='ShaderNodeMix' and _fbl.data_type=='FLOAT' and _fbl.blend_type=='MIX', fn+' Face SDF Curve Blend Mix(FLOAT,MIX) missing')
    ck(_fmix is not None and _fmix.bl_idname=='ShaderNodeValue' and abs(_fmix.outputs[0].default_value-0.7)<1e-6, fn+' FF_CTRL Face SDF Curve Mix node missing or not 1.0')
    if _fbl is not None and _fmix is not None and _fc is not None:
        _fi=next(i for i in _fbl.inputs if i.identifier=='Factor_Float'); _ai=next(i for i in _fbl.inputs if i.identifier=='A_Float'); _bi=next(i for i in _fbl.inputs if i.identifier=='B_Float'); _bo=next(o for o in _fbl.outputs if o.identifier=='Result_Float')
        ck(bool(_fi.links) and _fi.links[0].from_node==_fmix and bool(_ai.links) and _ai.links[0].from_node.name=='V28 Face SDF Threshold' and bool(_bi.links) and _bi.links[0].from_node==_fc and bool(_bo.links) and _bo.links[0].to_node.name=='V28 Face SDF Threshold + Offset', fn+' Face SDF Curve Mix A=original linear / B=calibrated wiring wrong')
    ck(sc.get('ff_face_threshold_max')=='0.90', fn+' face threshold max flag missing')
    cg=sc.compositing_node_group
    er=cg.nodes.get('FF EyeThrough · Eye Layer') if cg else None
    ck(cg is not None and er is not None and getattr(er,'layer','')=='FF_EyeThrough', fn+' eye-layer RenderLayers node missing/wrong layer')
    _cgn=cg.nodes.get('FF EyeThrough Alpha') if cg else None
    ck(_cgn is not None and _cgn.node_tree==_ag, fn+' compositor FF_EyeThrough_Alpha group node missing')
    if _cgn is not None:
        ck(bool(_cgn.inputs['Eye Colour'].links) and _cgn.inputs['Eye Colour'].links[0].from_node==er and _cgn.inputs['Eye Colour'].links[0].from_socket.name=='MMT_EyeColour', fn+' Alpha group Eye Colour link wrong')
        ck(bool(_cgn.inputs['Eye Mask'].links) and _cgn.inputs['Eye Mask'].links[0].from_node==er and _cgn.inputs['Eye Mask'].links[0].from_socket.name=='MMT_EyeMask', fn+' Alpha group Eye Mask link wrong')
        _mo=_cgn.inputs.get('Max Opacity'); ck(_mo is not None and abs(_mo.default_value-0.4)<1e-6, fn+' Alpha group Max Opacity missing/!=.4')
        ck(cg.nodes.get('FF EyeThrough Strength') is None, fn+' old un-hubbed FF EyeThrough Strength node still present')
        ck(bool(_cgn.outputs['Alpha'].links) and _cgn.outputs['Alpha'].links[0].to_node.name=='FF EyeThrough · eye over main (no hair occlusion)', fn+' Alpha group output not feeding eye-over-main Mix')
    ck(_ag is not None and _ag.nodes.get('FF Alpha · EyeA × EyeMask') is not None and _ag.nodes.get('FF Alpha · × Strength') is not None, fn+' Alpha group internal nodes missing')
    ck(cg is not None and cg.nodes.get('FF EyeThrough · eye over main (no hair occlusion)') is not None, fn+' hair-excluded eye-over-main node missing')
    ck(cg is not None and cg.nodes.get('MikuMikuToon See Through') is None, fn+' old MMT soft SeeThrough node still present')
    ck(cg is None or not any('Blur' in n.bl_idname.upper() or 'Soft' in n.name for n in cg.nodes), fn+' blur/soft node remains in compositor')
    ck(cg is not None and cg.nodes.get('FF EyeThrough · bg restore') is not None, fn+' eye-through background restore missing')
    ck('FF_EyeThrough' in [v.name for v in sc.view_layers], fn+' FF_EyeThrough view layer missing')
    ev=bpy.data.objects.get('FF_ET_EYE'); blk=bpy.data.objects.get('FF_ET_BLOCK')
    ck(ev is not None and blk is not None and bool(getattr(blk,'is_holdout',False)), fn+' eye/blocker holdout duplicate missing')
    ck(ev is not None and blk is not None and ev.data is ob.data and blk.data is ob.data, fn+' EyeThrough helpers do not share Firefly_Mesh data (not live-synced)')
    ck(ev is not None and blk is not None and ev.modifiers.get('FF_EyeThrough_LiveMask') is not None and blk.modifiers.get('FF_EyeThrough_LiveMask') is not None, fn+' EyeThrough live geometry mask modifier missing')
    _mvl0=next((v for v in sc.view_layers if v.name!='FF_EyeThrough'),None); _evlc=next((lc for lc in _mvl0.layer_collection.children if lc.name=='FF | EYE_THROUGH'),None) if _mvl0 else None
    if _evlc is not None: _evlc.exclude=False
    bpy.context.view_layer.update(); _edg=bpy.context.evaluated_depsgraph_get(); _evme=ev.evaluated_get(_edg).data if ev else None; _bkme=blk.evaluated_get(_edg).data if blk else None
    _evpolys=_evme.polygons if _evme else []
    evn={ev.material_slots[i].material.name for i in {p.material_index for p in _evpolys} if ev.material_slots[i].material} if ev else set()
    ck(evn and evn <= {'眼睛','眼白','眉毛','表情'}, fn+' eye layer has non-eye materials '+repr(sorted(evn)[:8]))
    ck(not any(m.type=='SOLIDIFY' or 'outline' in m.name.lower() for m in list(ev.modifiers)+list(blk.modifiers)), fn+' helper has SOLIDIFY/outline modifier (close-up ring)')
    bkn={blk.material_slots[i].material.name for i in {p.material_index for p in (_bkme.polygons if _bkme else [])} if blk.material_slots[i].material} if blk else set()
    ck('头发' not in bkn, fn+' hair is still in eye-layer blockers')
    if _evlc is not None: _evlc.exclude=True
    bpy.context.view_layer.update()
    mvl=next((v for v in sc.view_layers if v.name!='FF_EyeThrough'),None); evl=sc.view_layers.get('FF_EyeThrough')
    ck(mvl is not None and any(lc.name=='FF | EYE_THROUGH' and lc.exclude for lc in mvl.layer_collection.children), fn+' main view layer must exclude EYE_THROUGH')
    ck(evl is not None and all(lc.exclude for lc in evl.layer_collection.children if lc.name!='FF | EYE_THROUGH'), fn+' eye view layer includes non-eye collections')
    ck(evl is not None and any(a.name=='MMT_EyeColour' for a in evl.aovs) and any(a.name=='MMT_EyeMask' for a in evl.aovs), fn+' eye view layer missing EyeColour/EyeMask AOV definitions')
    _es=bpy.data.objects.get('FF_EyeShadow')
    ck(_es is not None and len(_es.data.vertices)==54 and len(_es.data.polygons)==50, fn+' PMX EyeShadow mesh missing/wrong geometry')
    if _es is not None:
        ck(_es.parent is bpy.data.objects.get('Firefly_Rig'), fn+' EyeShadow parent not Firefly_Rig')
        ck(any(m.type=='ARMATURE' and m.object is bpy.data.objects.get('Firefly_Rig') for m in _es.modifiers), fn+' EyeShadow armature modifier missing')
        ck(_es.vertex_groups.get('頭') is not None, fn+' EyeShadow head weight group missing')
        ck(any(c.name=='FF | EYE_SHADOW' for c in _es.users_collection), fn+' EyeShadow not in FF | EYE_SHADOW collection')
        ck(bool(_es.data.materials) and _es.data.materials[0].name=='FF_EyeShadow', fn+' EyeShadow material missing')
    _esvl=sc.view_layers.get('FF_EyeShadowMask'); ck(_esvl is not None, fn+' EyeShadow mask view layer missing')
    if _esvl is not None:
        ck(any(lc.name=='FF | EYE_SHADOW' and not lc.exclude for lc in _esvl.layer_collection.children), fn+' EyeShadow mask layer does not include only-mask collection')
        ck(all(lc.exclude for lc in _esvl.layer_collection.children if lc.name!='FF | EYE_SHADOW'), fn+' EyeShadow mask layer includes other collections')
    ck(any(lc.name=='FF | EYE_SHADOW' and lc.exclude for lc in mvl.layer_collection.children), fn+' main view layer must exclude EYE_SHADOW')
    _hubcol=bpy.data.objects.get('FF_PARAM_HUB')
    _rl=cg.nodes.get('FF EyeShadow · Mask Layer') if cg else None; _emix=cg.nodes.get('FF EyeShadow · multiply') if cg else None
    ck(_rl is not None and getattr(_rl,'layer','')=='FF_EyeShadowMask', fn+' EyeShadow mask Render Layers node missing/wrong layer')
    _eaov=next((o for o in _rl.outputs if o.name=='FF_EyeShadowMask'),None) if _rl is not None else None
    ck(_emix is not None and _emix.blend_type=='MULTIPLY' and _eaov is not None and any(l.from_node==_rl and l.from_socket==_eaov and l.to_node==_emix for l in cg.links), fn+' EyeShadow compositor multiply not linked to visibility AOV')
    ck(_esvl is not None and any(a.name=='FF_EyeShadowMask' and a.type=='VALUE' for a in _esvl.aovs), fn+' EyeShadow mask view layer missing FF_EyeShadowMask AOV')
    _esmat=bpy.data.materials.get('FF_EyeShadow'); _eaovn=next((n for n in (_esmat.node_tree.nodes if _esmat and _esmat.node_tree else []) if n.bl_idname=='ShaderNodeOutputAOV' and n.aov_name=='FF_EyeShadowMask'),None)
    ck(_eaovn is not None and abs(_eaovn.inputs['Value'].default_value-1.0)<1e-6, fn+' EyeShadow material missing FF_EyeShadowMask AOV output')
    ck(cg is not None and cg.nodes['Group Output'].inputs['Image'].links and cg.nodes['Group Output'].inputs['Image'].links[0].from_node==_emix, fn+' EyeShadow multiply not final compositor output')
    ck(bool(sc.get('ff_eyeshadow')), fn+' ff_eyeshadow flag missing')
    _eslc=next((lc for lc in mvl.layer_collection.children if lc.collection is bpy.data.collections.get('FF | EYE_SHADOW')),None)
    _eslc_was=_eslc.exclude if _eslc is not None else None
    if _eslc is not None: _eslc.exclude=False; bpy.context.view_layer.update()
    _esk=_es.data.shape_keys.key_blocks if _es and _es.data.shape_keys else []
    _msk=me.shape_keys.key_blocks if me.shape_keys else []
    ck(len(_esk)==len(_msk) and len(_esk)>1 and [k.name for k in _esk]==[k.name for k in _msk], fn+' EyeShadow shape keys do not match Firefly_Mesh')
    if len(_esk)==len(_msk) and len(_esk)>1:
        _skdrv=[fc for fc in (_es.data.shape_keys.animation_data.drivers if _es.data.shape_keys.animation_data else []) if fc.data_path.endswith('.value')]
        ck(len(_skdrv)==len(_esk)-1 and all(fc.driver.is_valid for fc in _skdrv), fn+' EyeShadow shape key drivers missing/invalid')
        if all(k.name in _esk for k in _msk):
            _bsk=next((k for k in _msk if k.name=='まばたき'),None)
            if _bsk is not None:
                _b0=_bsk.value; _bsk.value=0.5; bpy.context.view_layer.update()
                ck(abs(_esk['まばたき'].value-0.5)<1e-5, fn+' EyeShadow blink shape key does not follow Firefly_Mesh')
                _bsk.value=_b0; bpy.context.view_layer.update()
    if _eslc is not None: _eslc.exclude=_eslc_was; bpy.context.view_layer.update()

    _ecol=next((i for i in _emix.inputs if i.identifier=='B_Color'),None) if _emix else None
    _ecdrv=[fc for fc in (_emix.id_data.animation_data.drivers if _emix and _emix.id_data.animation_data else []) if 'FF EyeShadow · multiply' in fc.data_path and fc.data_path.endswith('default_value')]
    ck(_ecol is not None and len(_ecdrv)>=3 and all(fc.driver.is_valid for fc in _ecdrv), fn+' EyeShadow Colour drivers missing/invalid')
    if _ecol is not None and _hubcol is not None:
        _ecold=list(_hubcol['FF_CTRL EyeShadow Colour']); _hubcol['FF_CTRL EyeShadow Colour']=[0.5,0.25,0.75,_ecold[3] if len(_ecold)>3 else 1.0]; _hubcol.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
        ck(all(abs(_ecol.default_value[i]-v)<1e-5 for i,v in enumerate((0.5,0.25,0.75))), fn+' EyeShadow colour driver not immediate'); _hubcol['FF_CTRL EyeShadow Colour']=_ecold; _hubcol.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
    ck(bool(sc.get('ff_runtime_guard')), fn+' ff_runtime_guard flag missing')
    ck(bool(sc.render.film_transparent), fn+' film_transparent must be True for eye-layer alpha')
    _vg=ob.vertex_groups.get('FF_Outline_NoEye'); _om=ob.modifiers.get('mmt_outline')
    ck(_vg is not None and _om is not None and _om.vertex_group=='FF_Outline_NoEye' and _om.invert_vertex_group==False, fn+' mmt_outline not masked by FF_Outline_NoEye')
    _eidx={i for i,ssl in enumerate(ob.material_slots) if ssl.material and ssl.material.name in ('眼睛','眼白','眉毛','表情')}
    _ev={v for p in me.polygons if p.material_index in _eidx for v in p.vertices}
    _zw={v.index for v in me.vertices if _vg is not None and abs(_vg.weight(v.index))<1e-6} if _vg else set()
    _w=np.array([_vg.weight(v.index) for v in me.vertices],np.float32) if _vg else np.array([])
    _old_outline=bool(sc.get('ff_outline_state')=='old_revert_20261222_temporary')
    if _old_outline: ck(len(_w)==27505 and set(np.unique(_w).tolist())<=set([0.0,1.0]) and int((_w<1e-4).sum())==1269, fn+' old FF_Outline_NoEye mask wrong '+str((len(_w),int((_w<1e-4).sum()))))
    else: ck(len(_w)>0 and set(np.unique(_w).tolist())<=set([0.0,1.0]) and int((_w<1e-4).sum())==6972, fn+' FF_Outline_NoEye not binary whole-body mask (expect zero 6972 incl mouth) '+str((len(_w),int((_w<1e-4).sum()))))
    if not _old_outline:
        _midx={i for i,ssl in enumerate(ob.material_slots) if ssl.material and ssl.material.name in ('牙齿','舌头','口腔')}
        _mv={v for p in me.polygons if p.material_index in _midx for v in p.vertices}
        ck(len(_mv)>0 and float(_w[list(_mv)].max())<1e-4, fn+' mouth-interior vertices still have outline weight ')
    ck(bool(sc.get('ff_eye_outline_cleared')), fn+' eye outline clear flag missing')
    _hh=bpy.data.objects.get('FF_AvatarHair_Chosen'); ck(_hh is not None and len(_hh.data.vertices)==5015 and len(_hh.data.polygons)==6430, fn+' Avatar FBX hair missing/wrong geometry')
    _ma=me.attributes.get('FF_MouthOutlineMask'); ck(_ma is not None and len(_ma.data)==len(me.vertices), fn+' mouth outline mask attribute missing')
    if _ma is not None:
        _mav=np.empty(len(me.vertices),np.float32); _ma.data.foreach_get('value',_mav); ck(int((_mav>0.5).sum())==MOUTH_MASK_EXPECTED, fn+' mouth outline mask vertex count != mask data total')
    _ont=bpy.data.materials.get('mmt_outline').node_tree; _mg=_ont.nodes.get('FF_MouthOutline Gate'); _mfac=_ont.nodes['mmt_outline_cull_mix'].inputs['Factor']
    ck(_mg is not None and bool(_mfac.links) and _mfac.links[0].from_node==_mg, fn+' mouth outline angle gate not connected')
    _hdr=[fc for fc in ((bpy.data.objects.get('FF_PARAM_HUB').animation_data.drivers) if bpy.data.objects.get('FF_PARAM_HUB') and bpy.data.objects.get('FF_PARAM_HUB').animation_data else []) if fc.data_path=='["FF_CTRL Head Forward"]']
    ck(len(_hdr)==3 and all(fc.driver.is_valid for fc in _hdr), fn+' Head Forward bone drivers missing/invalid')
    ck(any('pose.bones["頭"].matrix' in (v.targets[0].data_path if v.targets else '') for fc in _hdr for v in fc.driver.variables), fn+' Head Forward drivers do not read head bone matrix')
    _hm=_hh.modifiers.get('mmd_armature') if _hh else None; _ht=ob.modifiers.get('mmd_armature')
    ck(_hm is not None and _ht is not None and _hm.object is _ht.object, fn+' Avatar hair armature modifier target not same as Firefly_Mesh')
    _hv=_hh.vertex_groups.get('FF_AvatarHair_OutlineAlpha') if _hh else None; _hw=np.array([_hv.weight(v.index) for v in _hh.data.vertices],np.float32) if _hv else np.array([])
    if _old_outline: ck(len(_hw)==5015 and float(_hw.min())>=0 and float(_hw.max())<=1 and int((_hw<1e-4).sum())==594 and len(np.unique(np.round(_hw,4)))>2, fn+' old FBX hair alpha outline weights wrong ')
    else: ck(len(_hw)==5015 and set(np.unique(_hw).tolist())<=set([0.0,1.0]) and int((_hw<1e-4).sum())==594, fn+' Avatar hair alpha mask not binary 0/1 (zero 594)')
    _ow=ob.modifiers.get('mmt_outline'); _oh=_hh.modifiers.get('FF_AvatarHair_Outline') if _hh else None; ck(_ow is not None and _oh is not None and _ow.thickness==_oh.thickness, fn+' outline thickness drivers disagree or missing')
    _drv=[fc for o in (ob,_hh) for fc in (o.animation_data.drivers if o and o.animation_data else []) if fc.data_path in ('modifiers["mmt_outline"].thickness','modifiers["FF_AvatarHair_Outline"].thickness')]; ck(len(_drv)==2 and all(fc.driver.is_valid for fc in _drv), fn+' two outline-width drivers invalid/missing')
    _hubo=bpy.data.objects.get('FF_PARAM_HUB')
    ck(_hubo is not None, fn+' FF_PARAM_HUB empty missing')
    _hk=[k for k in (_hubo.keys() if _hubo else []) if k.startswith('FF_CTRL ')]
    ck(len(_hk)==17, fn+' FF_PARAM_HUB props !=17: '+str(len(_hk)))
    ck('FF_CTRL Face SDF Angle Offset' in _hk if _hubo is not None else False, fn+' Face SDF Angle Offset control missing')
    ck('FF_CTRL Face SDF Curve Mix' in _hk, fn+' Face SDF Curve Mix control missing')
    ck(abs(float(_hubo['FF_CTRL Face SDF Curve Mix'])-0.7)<1e-6, fn+' Face SDF Curve Mix default not 0.7')
    _mui=_hubo.id_properties_ui('FF_CTRL Face SDF Curve Mix').as_dict() if _hubo and 'FF_CTRL Face SDF Curve Mix' in _hk else {}
    ck(float(_mui.get('min',-1))<=0.0 and float(_mui.get('max',2))>=1.0, fn+' Face SDF Curve Mix UI range does not cover 0..1')
    ck(not any(k in _hk for k in ['FF_CTRL Light Angle Offset','FF_CTRL Vertical Start','FF_CTRL Vertical End','FF_CTRL Vertical Gain','FF_CTRL Face SDF Threshold From Max','FF_CTRL Face SDF Threshold From Min']), fn+' removed face SDF controls still present')
    ck('FF_CTRL Body Main Shadow Half Width' in _hk, fn+' body main shadow half width control missing')
    ck('FF_CTRL Eye Region Brightness' in _hk, fn+' eye region brightness control missing')
    ck('FF_CTRL EyeShadow Colour' in _hk, fn+' EyeShadow colour control missing')
    ck('FF_CTRL Key Light Lit Strength' in _hk, fn+' key light lit strength control missing')
    ck('FF_CTRL Key Light Shadow Strength' in _hk, fn+' key light shadow strength control missing')
    _eui=_hubo.id_properties_ui('FF_CTRL EyeShadow Colour').as_dict() if _hubo and 'FF_CTRL EyeShadow Colour' in _hk else {}
    ck(float(_eui.get('min',-1))>=0.0 and float(_eui.get('max',-1))<=1.0, fn+' EyeShadow colour UI range not 0..1')
    ck(not any(k.startswith('FF_CTRL ') for k in sc.keys()), fn+' old Scene FF_CTRL props remain')
    ck(_hubo is not None and any(c==ob.users_collection[0] for c in _hubo.users_collection), fn+' hub not in character collection')
    _tgt={v.targets[0].id for fc in (nt.animation_data.drivers if nt.animation_data else []) for v in fc.driver.variables if v.targets and v.targets[0].id}
    ck(_hubo in _tgt, fn+' face FF_CTRL drivers do not target FF_PARAM_HUB')
    hnt=bpy.data.materials['头发'].node_tree
    ck(hnt.nodes.get('FF_HAIR Shadow Tone') is not None and all(abs(hnt.nodes['FF_HAIR Shadow Tone'].outputs[0].default_value[i]-v)<.001 for i,v in enumerate((.99883803,.87432456,.75446912))), fn+' hair Shadow Tone target missing')
    ck(hnt.nodes.get('FF_HAIR Shadow Mask') is not None and hnt.nodes.get('FF_HAIR Shadow Tone Effective') is not None and bool(hnt.nodes['FF_HAIR Shadow Tone Effective'].inputs['Fac'].links) and hnt.nodes['FF_HAIR Shadow Tone Effective'].inputs['Fac'].links[0].from_node.name=='FF_HAIR Shadow Mask', fn+' hair shadow tone mask gating missing')
    ck(hnt.nodes.get('FF_HAIR Base × ShadowTone') is not None and bool(hnt.nodes['FF_HAIR Base × ShadowTone'].outputs[0].links), fn+' hair shadow tone multiply missing')
    _fem=nt.nodes['V23 Face Emission (SDF only)']; _sun=bpy.data.objects['FF_KeySun']
    _fd=[d for d in nt.animation_data.drivers if 'V23 Face Emission' in d.data_path] if nt.animation_data else []
    ck(len(_fd)==1 and _fd[0].driver.is_valid and 'e' in _fd[0].driver.variables, fn+' face main light driver missing')
    _hd=[d for d in hnt.animation_data.drivers if 'mmt_shading' in d.data_path] if hnt.animation_data else []
    ck(len(_hd)==1 and _hd[0].driver.is_valid, fn+' hair main light driver missing')
    ck(abs(_fem.inputs[1].default_value-1.0)<1e-5 and abs(hnt.nodes['mmt_shading'].inputs[2].default_value-.85)<1e-5, fn+' main light baseline values wrong at energy2.7')
    _old_e=_sun.data.energy; _sun.data.energy=1.35; bpy.context.view_layer.update()
    ck(abs(_fem.inputs[1].default_value-0.5)<1e-4, fn+' face main light driver response wrong')
    ck(abs(hnt.nodes['mmt_shading'].inputs[2].default_value-0.425)<1e-4, fn+' hair main light driver response wrong')
    _sun.data.energy=_old_e; bpy.context.view_layer.update()
    ck(abs(_fem.inputs[1].default_value-1.0)<1e-5, fn+' main light driver restore wrong')
    ck(abs(float(_hubo['FF_CTRL Key Light Lit Strength'])-1.0)<1e-6 and abs(float(_hubo['FF_CTRL Key Light Shadow Strength'])-1.0)<1e-6, fn+' key light strength defaults not 1.0')
    ck(all(abs(_sun.data.color[i]-1.0)<1e-5 for i in range(3)), fn+' key light tint default not white')
    _klt=bpy.data.node_groups.get('MMT_Sub_ToonShadow')
    _ktint=_klt.nodes.get('FF Key Light Tint') if _klt else None
    _kfac=_klt.nodes.get('FF Key Light LitShadow Factor') if _klt else None
    ck(_klt is not None and _kfac is not None and _ktint is not None and _klt.nodes['Group Output'].inputs['Color'].links and _klt.nodes['Group Output'].inputs['Color'].links[0].from_node==_kfac, fn+' key light tint/factor nodes missing from ToonShadow output')
    if _ktint is not None and _kfac is not None:
        _kb=next(i for i in _ktint.inputs if i.identifier=='B_Color'); _kf=next(i for i in _kfac.inputs if i.identifier=='Factor_Float'); _ka=next(i for i in _kfac.inputs if i.identifier=='A_Color')
        _kdrv=[fc for fc in _klt.animation_data.drivers if 'FF Key Light Tint' in fc.data_path and fc.data_path.endswith('default_value')] if _klt.animation_data else []
        ck(len(_kdrv)==3 and all(fc.driver.is_valid for fc in _kdrv), fn+' key light tint color drivers missing/invalid')
        _kc0=list(_sun.data.color); _sun.data.color=(1.0,0.5,0.25); _sun.update_tag(); bpy.context.view_layer.update()
        ck(all(abs(_kb.default_value[i]-v)<1e-5 for i,v in enumerate((1.0,0.5,0.25))), fn+' key light color tint driver did not follow FF_KeySun.color')
        _sun.data.color=_kc0; _sun.update_tag(); bpy.context.view_layer.update()
        _lv=_klt.nodes.get('FF Key Light Lit Strength'); _dv=_klt.nodes.get('FF Key Light Shadow Strength')
        ck(_lv is not None and _dv is not None and abs(_lv.outputs[0].default_value-1.0)<1e-5 and abs(_dv.outputs[0].default_value-1.0)<1e-5, fn+' key light strength Value nodes missing/not1')
        ck(abs(_kf.default_value-1.0)<1e-6 and _ka.links and _ka.links[0].from_node==_ktint and bool(next(i for i in _kfac.inputs if i.identifier=='B_Color').links), fn+' key light strength/tint multiply path not wired')
        _stint=next((n for n in _klt.nodes if n.bl_idname=='ShaderNodeGroup' and n.node_tree and n.node_tree.name=='MMT_Sub_ShadowTint'),None); _kmask=_stint.inputs['Step Low'].links[0].from_socket if _stint and _stint.inputs['Step Low'].links else None
        _kmul=_klt.nodes.get('FF Key Light Strength Blend Mul'); ck(_kmask is not None and _kmul is not None and _kmul.inputs[1].links and _kmul.inputs[1].links[0].from_socket==_kmask, fn+' key light strength mask not from ShadowTint Step Low')
        if _lv is not None and _dv is not None:
            _hubo['FF_CTRL Key Light Lit Strength']=0.5; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
            ck(abs(_lv.outputs[0].default_value-0.5)<1e-5, fn+' key light lit strength driver not immediate')
            _hubo['FF_CTRL Key Light Lit Strength']=1.0; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update()

    ck(abs(float(_hubo['FF_CTRL Eye Region Brightness'])-0.8)<1e-6, fn+' eye region brightness default missing/not 0.8')
    _eyen=['眼睛','眼白','眉毛','表情']; _oldbr={n:float(bpy.data.materials[n].node_tree.nodes['mmt_shading'].inputs['Brightness'].default_value) for n in _eyen}
    ck(all(abs(v-0.8)<1e-4 for v in _oldbr.values()), fn+' eye brightness baseline not 0.8 '+repr(_oldbr))
    _hubo['FF_CTRL Eye Region Brightness']=0.5; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update(); _eyebr={n:float(bpy.data.materials[n].node_tree.nodes['mmt_shading'].inputs['Brightness'].default_value) for n in _eyen}
    ck(all(abs(v-0.5)<1e-4 for v in _eyebr.values()), fn+' eye region brightness driver response wrong '+repr(_eyebr)); _hubo['FF_CTRL Eye Region Brightness']=0.8; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
    _snt=bpy.data.materials['皮肤'].node_tree; _ssh=_snt.nodes['mmt_shading']
    ck(all(abs(_ssh.inputs['Hue'].default_value[i]-v)<.001 for i,v in enumerate((1.00343653,1.04571075,1.03735997))), fn+' neck skin Hue not target')
    _sd=[d for d in _snt.animation_data.drivers if 'mmt_shading' in d.data_path] if _snt.animation_data else []
    ck(len(_sd)==1 and _sd[0].driver.is_valid, fn+' skin main light driver missing')
    _sun.data.energy=1.35; bpy.context.view_layer.update(); ck(abs(_ssh.inputs[2].default_value-0.5)<1e-4, fn+' skin main light driver response wrong'); _sun.data.energy=_old_e; bpy.context.view_layer.update(); ck(abs(_ssh.inputs[2].default_value-1.0)<1e-5, fn+' skin main light driver restore wrong')
    _gg=bpy.data.node_groups.get('FF_GAO_BodyMainLightShadow')
    ck(_gg is not None and 'MainShadow' in [s.name for s in _gg.interface.items_tree], fn+' Gao group or MainShadow output missing')
    _gm=[m for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('FF_GAO BodyMainLightShadow') is not None]
    ck(len(_gm)==24, fn+' Gao body shadow group count !=24: '+str(len(_gm)))
    for _m in _gm:
        _n=_m.node_tree.nodes; _ggn=_n.get('FF_GAO BodyMainLightShadow'); _ruv=_n.get('FF_OFFICIAL Ramp UV')
        ck(_ruv is not None and bool(_ruv.inputs['X'].links) and _ruv.inputs['X'].links[0].from_node==_ggn, fn+' Gao RampU not wired '+_m.name)
        ck(_ggn is not None and bool(_ggn.inputs['G'].links) and _ggn.inputs['G'].links[0].from_node.name=='FF_OFFICIAL LightMap RGB' and _ggn.inputs['G'].links[0].from_socket.name=='Green', fn+' Gao G input not lightmap green '+_m.name)
        ck(_ggn is not None and bool(_ggn.inputs['NoL01'].links) and _ggn.inputs['NoL01'].links[0].from_node.name=='FF_OFFICIAL NoL01', fn+' Gao NoL01 input not connected '+_m.name)
    ck(not any(n.name.startswith('FF_CAST') for n in bpy.data.node_groups['FF_Toon_Shading'].nodes), fn+' removed FF_CAST layer reappeared')
    for _rn in ['Avatar_Firefly_00_Hair_Cool_Ramp.png','Avatar_Firefly_00_Hair_Warm_Ramp.png']:
        _im=bpy.data.images.get(_rn); ck(_im is not None and _im.colorspace_settings.name=='sRGB', fn+' hair ramp not sRGB '+_rn)
    ck(_gg is not None and _gg.nodes.get('FF_GAO BodyShadow') is not None and _gg.nodes.get('FF_GAO ShadowAttenuation') is not None, fn+' Gao G-threshold/shadow attenuation group nodes missing')
    _sf=_snt.nodes.get('FF_GAO Skin Shadow Fac'); _sx=_snt.nodes.get('FF_GAO Skin Shadow Tone Mix') if _snt else None
    ck(abs(_ssh.inputs['Shadow Mask'].default_value-0.0)<1e-6, fn+' skin legacy MMT Shadow Mask must be 0 (shadow state is Gao)')
    ck(_sf is not None and _sx is not None, fn+' skin Gao shadow tone nodes missing')
    ck(_sf is not None and bool(_sf.inputs[1].links) and _sf.inputs[1].links[0].from_node.name=='FF_GAO BodyMainLightShadow' and _sf.inputs[1].links[0].from_socket.name=='MainShadow', fn+' skin Gao shadow fac not from MainShadow')
    ck(_sx is not None and _sx.blend_type=='MULTIPLY' and bool(_sx.inputs[0].links) and _sx.inputs[0].links[0].from_node.name=='FF_GAO Skin Shadow Fac', fn+' skin Gao shadow mix Fac not linked')
    ck(_sx is not None and bool(_sx.inputs[1].links) and _sx.inputs[1].links[0].from_node.name=='FF_OFFICIAL Ramp tint × base', fn+' skin Gao shadow mix not fed by skin base')
    ck(_sx is not None and all(abs(_sx.inputs[2].default_value[i]-v)<.001 for i,v in enumerate((.77352337,.62182119,.59563058))), fn+' skin Gao shadow tone tuple not calibrated target')
    ck(_ssh.inputs['Base Color'].links and _ssh.inputs['Base Color'].links[0].from_node==_sx, fn+' skin base not routed through Gao shadow tone')
    _check_eye_object_shadow(sc,fn)
    _check_keylight_region_controls(sc,fn)
    _rc=[m for m in bpy.data.materials if m.node_tree and m.node_tree.nodes.get('FF_OFFICIAL Ramp UV') and m.node_tree.nodes.get('FF_OFFICIAL LightMap RGB')]
    _rc2={'衣领','袖子内侧','裙子内侧','鞋子饰内侧','皮肤'}
    ck(len(_rc)==24 and all(m.get('ff_receiver_class') in (1,2) for m in _rc), fn+' receiver class tags missing on body materials')
    ck(sum(1 for m in _rc if m.get('ff_receiver_class')==2)==5, fn+' receiver class2 count !=5')
    for _m in _rc:
        _is2=_m.name in _rc2; ck(_m.get('ff_receiver_class')==(2 if _is2 else 1), fn+' receiver class tag wrong '+_m.name)
        _csh=_m.node_tree.nodes['mmt_shading'].inputs['Shadow Mask'].default_value; _cfa=_m.node_tree.nodes['FF_OFFICIAL Ramp tint × base'].inputs[0].default_value
        ck(abs(_csh-(0.0 if _is2 else 1.0))<1e-6, fn+' receiver class Shadow Mask wrong '+_m.name+' '+str(_csh))
        _wf=.25 if (_m.name=='皮肤' or not _is2) else 1.0
        ck(abs(_cfa-_wf)<1e-6, fn+' receiver class ramp Fac wrong '+_m.name+' '+str(_cfa))
    ck(bool(sc.get('ff_receiver_classes')), fn+' ff_receiver_classes flag missing')
    _mo=_cgn.inputs.get('Max Opacity') if _cgn else None
    ck(_mo is not None, fn+' alpha group Max Opacity input missing')
    if _mo is not None and _hubo:
        _oldmax=float(_hubo['FF_CTRL EyeThrough Max Opacity']); _hubo['FF_CTRL EyeThrough Max Opacity']=0.25; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update(); ck(abs(_mo.default_value-.25)<1e-6, fn+' eye max driver not immediate'); _hubo['FF_CTRL EyeThrough Max Opacity']=_oldmax; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
    _oldedge=float(nt.nodes['FF_CTRL SDF Edge Half Width'].outputs[0].default_value); _hubo['FF_CTRL SDF Edge Half Width']=0.05; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update(); ck(abs(nt.nodes['FF_CTRL SDF Edge Half Width'].outputs[0].default_value-0.05)<1e-6, fn+' hub edge width driver not immediate'); _hubo['FF_CTRL SDF Edge Half Width']=_oldedge; _hubo.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
    ck(bool(sc.get('ff_parameter_hub')), fn+' parameter hub flag missing')
    ck(bool(sc.get('ff_face_side_convention')), fn+' missing ff_face_side_convention flag')
    REP[fn]={'verts':len(me.vertices) if me else None,'polys':len(me.polygons) if me else None,'face_nodes':len(nt.nodes) if nt else None,'face_links':len(nt.links) if nt else None,'sdf_max':mx,'drivers':len(ds)}

for fn in ['Firefly_HSR_Comp_Asset.blend']:
    ck(os.path.exists(_bp(fn)) and os.path.getsize(_bp(fn))>5_000_000, fn+' missing/small')
    if os.path.exists(_bp(fn)):
        bpy.ops.wm.open_mainfile(filepath=_bp(fn)); REP[fn]={'chars':sum(1 for o in bpy.data.objects if o.type=='MESH')}; _check_refreshed_texture_pack(bpy.context.scene,fn); _check_eye_object_shadow(bpy.context.scene,fn); _check_keylight_region_controls(bpy.context.scene,fn)

# Tune is the fifth main file; verify its packed Art texture bytes too.
_bp_tune=_bp('Firefly_HSR_Tune.blend')
if os.path.exists(_bp_tune):
    bpy.ops.wm.open_mainfile(filepath=_bp_tune); _check_refreshed_texture_pack(bpy.context.scene,'Firefly_HSR_Tune.blend'); _check_eye_object_shadow(bpy.context.scene,'Firefly_HSR_Tune.blend'); _check_keylight_region_controls(bpy.context.scene,'Firefly_HSR_Tune.blend')
else: ck(False,'Firefly_HSR_Tune.blend missing')

print('VERIFY', 'PASS' if not FAIL else 'FAIL', json.dumps(REP,ensure_ascii=False))
with open(os.path.join(B,'VERIFY_REPORT.json'),'w',encoding='utf-8') as f: json.dump({'ok':not FAIL,'checks':REP,'failures':FAIL},f,ensure_ascii=False,indent=2)
if FAIL: raise RuntimeError('; '.join(FAIL))
print('VERIFY_OK')
