"""Main-light tint and lit/shadow strength controls for global toon shading and the face.

FF_KeySun.data.color tints the face and the MMT toon-shaded materials. The
global FF_CTRL Key Light Lit/Shadow Strength pair controls FF_Toon_Shading
materials outside the eye area; FF_CTRL Face Key Light Lit/Shadow Strength is a
separate pair for 脸 only. Eye-area materials keep only their overall Eye Region
Brightness. White (1,1,1) and both strengths 1.0 are identity.
"""
import bpy, os, sys
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES=[os.path.abspath(a) for a in sys.argv[sys.argv.index("--")+1:]] if "--" in sys.argv else [os.path.join(B,f) for f in ["Firefly_HSR_Lookdev.blend","Firefly_HSR_Toon.blend","Firefly_HSR_Physics.blend","Firefly_HSR_Comp_Asset.blend","Firefly_HSR_Tune.blend"]]
LIT="FF_CTRL Key Light Lit Strength"; DARK="FF_CTRL Key Light Shadow Strength"
FACE_LIT="FF_CTRL Face Key Light Lit Strength"; FACE_DARK="FF_CTRL Face Key Light Shadow Strength"
EYE_MATS=("眼睛","眼白","眉毛","表情"); USE_STRENGTH="Use Key Light Strength"

def add_driver_scalar(node, hub, prop):
    fc=node.driver_add("default_value"); d=fc.driver; d.type="SCRIPTED"; d.expression="v"
    v=d.variables.new(); v.name="v"; v.type="SINGLE_PROP"; v.targets[0].id_type="OBJECT"; v.targets[0].id=hub; v.targets[0].data_path='["'+prop+'"]'

def add_driver_color(socket, sun):
    for i in range(3):
        fc=socket.driver_add("default_value",i); d=fc.driver; d.type="SCRIPTED"; d.expression="c"
        v=d.variables.new(); v.name="c"; v.type="SINGLE_PROP"; v.targets[0].id_type="OBJECT"; v.targets[0].id=sun; v.targets[0].data_path="data.color[%d]"%i

def ensure_hub_prop(hub, name, desc):
    if name not in hub.keys(): hub[name]=1.0
    hub.id_properties_ui(name).update(description=desc,min=0.0,max=2.0,soft_min=0.0,soft_max=2.0)

def ensure_input(group, name, default):
    for it in group.interface.items_tree:
        if it.item_type=="SOCKET" and it.in_out=="INPUT" and it.name==name: return it
    it=group.interface.new_socket(name=name, in_out="INPUT", socket_type="NodeSocketFloat"); it.default_value=default; return it

def mth(nt, op, a, b, name):
    n=nt.nodes.new("ShaderNodeMath"); n.operation=op; n.name=name; nt.links.new(a,n.inputs[0]); nt.links.new(b,n.inputs[1]); return n

def apply_face(nt, sun, hub):
    N=nt.nodes; L=nt.links
    for n in list(N):
        if n.name.startswith("FF_FACE Key Light "): N.remove(n)
    v23=N["V23 Face Emission (SDF only)"]; base=N["V24 Face AO Multiply"].outputs["Color"]
    for l in list(v23.inputs["Color"].links): L.remove(l)
    L.new(base, v23.inputs["Color"])
    mask=N["V29 Face SDF Soft Hard Mask"].outputs["Result"]
    tint=N.new("ShaderNodeMix"); tint.name="FF_FACE Key Light Tint"; tint.label="FF_FACE Key Light Tint (FF_KeySun.data.color)"; tint.data_type="RGBA"; tint.blend_type="MULTIPLY"
    tf=next(i for i in tint.inputs if i.identifier=="Factor_Float"); ta=next(i for i in tint.inputs if i.identifier=="A_Color"); tb=next(i for i in tint.inputs if i.identifier=="B_Color"); to=next(x for x in tint.outputs if x.identifier=="Result_Color")
    tf.default_value=1.0; L.new(base,ta); tb.default_value=(1.0,1.0,1.0,1.0); add_driver_color(tb,sun)
    fl=N.new("ShaderNodeValue"); fl.name="FF_FACE Key Light Lit Strength"; fl.outputs[0].default_value=1.0; add_driver_scalar(fl.outputs[0],hub,FACE_LIT)
    fd=N.new("ShaderNodeValue"); fd.name="FF_FACE Key Light Shadow Strength"; fd.outputs[0].default_value=1.0; add_driver_scalar(fd.outputs[0],hub,FACE_DARK)
    sb=mth(nt,"SUBTRACT",fl.outputs[0],fd.outputs[0],"FF_FACE Key Light Strength Blend Sub")
    sm=mth(nt,"MULTIPLY",sb.outputs[0],mask,"FF_FACE Key Light Strength Blend Mul")
    sa=mth(nt,"ADD",fd.outputs[0],sm.outputs[0],"FF_FACE Key Light Strength Blend Add")
    comb=N.new("ShaderNodeCombineColor"); comb.name="FF_FACE Key Light Strength Factor"; L.new(sa.outputs[0],comb.inputs["Red"]); L.new(sa.outputs[0],comb.inputs["Green"]); L.new(sa.outputs[0],comb.inputs["Blue"])
    fg=N.new("ShaderNodeMix"); fg.name="FF_FACE Key Light LitShadow Factor"; fg.label="FF_FACE Key Light Lit/Shadow Strength Factor"; fg.data_type="RGBA"; fg.blend_type="MULTIPLY"
    ff=next(i for i in fg.inputs if i.identifier=="Factor_Float"); fa=next(i for i in fg.inputs if i.identifier=="A_Color"); fb=next(i for i in fg.inputs if i.identifier=="B_Color"); fo=next(x for x in fg.outputs if x.identifier=="Result_Color")
    ff.default_value=1.0; L.new(to,fa); L.new(comb.outputs[0],fb); L.new(fo,v23.inputs["Color"])

def apply(fn):
    bpy.ops.wm.open_mainfile(filepath=fn); sc=bpy.context.scene; sun=bpy.data.objects["FF_KeySun"]; hub=bpy.data.objects["FF_PARAM_HUB"]; g=bpy.data.node_groups["MMT_Sub_ToonShadow"]; fg=bpy.data.node_groups["FF_Toon_Shading"]
    for nm,desc in [(LIT,"Brightness coefficient for the lit region of the main-light response (non-eye FF_Toon_Shading materials)."),(DARK,"Brightness coefficient for the shadow region of the main-light response (non-eye FF_Toon_Shading materials)."),(FACE_LIT,"Face-only brightness coefficient for the lit region of the main-light response."),(FACE_DARK,"Face-only brightness coefficient for the shadow region of the main-light response.")]: ensure_hub_prop(hub,nm,desc)
    # Eye-area materials use only the overall Eye Region Brightness, not the lit/shadow strength pairs.
    ensure_input(g,USE_STRENGTH,1.0); ensure_input(fg,USE_STRENGTH,1.0); bpy.context.view_layer.update()
    src=fg.nodes["Group Input"].outputs[USE_STRENGTH]; dst=fg.nodes["MMT_Toon_Shadow_Stage"].inputs[USE_STRENGTH]
    if not dst.links or dst.links[0].from_socket!=src:
        for l in list(dst.links): fg.links.remove(l)
        fg.links.new(src,dst)
    for m in bpy.data.materials:
        if m.node_tree is None: continue
        sn=m.node_tree.nodes.get("mmt_shading")
        if sn is None or sn.node_tree!=fg: continue
        sn.inputs[USE_STRENGTH].default_value=0.0 if m.name in EYE_MATS else 1.0
    if not sc.get("ff_key_light_tint_stage"): sun.data.color=(1.0,1.0,1.0); sc["ff_key_light_tint_stage"]=1
    go=g.nodes["Group Output"]; outin=go.inputs["Color"]; entry=outin.links[0].from_socket if outin.links else None
    if entry is None: raise RuntimeError("ToonShadow output missing: "+fn)
    if entry.node.name=="FF Key Light LitShadow Factor":
        _ti=g.nodes.get("FF Key Light Tint"); _in=next((i for i in _ti.inputs if i.identifier=="A_Color"),None) if _ti else None
        if _in is None or not _in.links: raise RuntimeError("cannot find base color before key-light tint: "+fn)
        entry=_in.links[0].from_socket
    for n in list(g.nodes):
        if n.name.startswith("FF Key Light ") or n.name.startswith("FF_KL "): g.nodes.remove(n)
    stint=next((n for n in g.nodes if n.bl_idname=="ShaderNodeGroup" and n.node_tree and n.node_tree.name=="MMT_Sub_ShadowTint"),None)
    if stint is None or not stint.inputs["Step Low"].links: raise RuntimeError("ShadowTint Step Low input missing: "+fn)
    mask_sock=stint.inputs["Step Low"].links[0].from_socket
    lv=g.nodes.new("ShaderNodeValue"); lv.name="FF Key Light Lit Strength"; lv.outputs[0].default_value=1.0
    dv=g.nodes.new("ShaderNodeValue"); dv.name="FF Key Light Shadow Strength"; dv.outputs[0].default_value=1.0
    add_driver_scalar(lv.outputs[0],hub,LIT); add_driver_scalar(dv.outputs[0],hub,DARK)
    _sub=mth(g,"SUBTRACT",lv.outputs[0],dv.outputs[0],"FF Key Light Strength Blend Sub")
    _mul=mth(g,"MULTIPLY",_sub.outputs[0],mask_sock,"FF Key Light Strength Blend Mul")
    _add=mth(g,"ADD",dv.outputs[0],_mul.outputs[0],"FF Key Light Strength Blend Add")
    _use=g.nodes["Group Input"].outputs[USE_STRENGTH]
    _usub=g.nodes.new("ShaderNodeMath"); _usub.operation="SUBTRACT"; _usub.name="FF Key Light Strength Flag Sub"; g.links.new(_add.outputs[0],_usub.inputs[0]); _usub.inputs[1].default_value=1.0
    _umul=g.nodes.new("ShaderNodeMath"); _umul.operation="MULTIPLY"; _umul.name="FF Key Light Strength Flag Mul"; g.links.new(_usub.outputs[0],_umul.inputs[0]); g.links.new(_use,_umul.inputs[1])
    _final=g.nodes.new("ShaderNodeMath"); _final.operation="ADD"; _final.name="FF Key Light Final Strength"; g.links.new(_umul.outputs[0],_final.inputs[0]); _final.inputs[1].default_value=1.0
    comb=g.nodes.new("ShaderNodeCombineColor"); comb.name="FF Key Light Strength Factor"; g.links.new(_final.outputs[0],comb.inputs["Red"]); g.links.new(_final.outputs[0],comb.inputs["Green"]); g.links.new(_final.outputs[0],comb.inputs["Blue"])
    tx=g.nodes.new("ShaderNodeMix"); tx.name="FF Key Light Tint"; tx.label="FF Key Light Tint (FF_KeySun.data.color)"; tx.data_type="RGBA"; tx.blend_type="MULTIPLY"
    tf=next(i for i in tx.inputs if i.identifier=="Factor_Float"); ta=next(i for i in tx.inputs if i.identifier=="A_Color"); tb=next(i for i in tx.inputs if i.identifier=="B_Color"); to=next(x for x in tx.outputs if x.identifier=="Result_Color")
    tf.default_value=1.0; g.links.new(entry,ta); tb.default_value=(1.0,1.0,1.0,1.0); add_driver_color(tb,sun)
    fac=g.nodes.new("ShaderNodeMix"); fac.name="FF Key Light LitShadow Factor"; fac.label="FF Key Light Lit/Shadow Strength Factor"; fac.data_type="RGBA"; fac.blend_type="MULTIPLY"
    ff=next(i for i in fac.inputs if i.identifier=="Factor_Float"); fa=next(i for i in fac.inputs if i.identifier=="A_Color"); fb=next(i for i in fac.inputs if i.identifier=="B_Color"); fo=next(x for x in fac.outputs if x.identifier=="Result_Color")
    ff.default_value=1.0; g.links.new(to,fa); g.links.new(comb.outputs[0],fb); g.links.new(fo,outin)
    apply_face(bpy.data.materials["脸"].node_tree,sun,hub)
    sc["ff_key_light_tint"]="FF_KeySun.data.color tints FF_Toon_Shading plus face main light; global strength for non-eye FF_Toon_Shading materials, separate Face Key Light strengths; eye area uses only Eye Region Brightness."
    hub.update_tag(); sc.update_tag(); bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=fn,compress=True); print("KEY_LIGHT_TINT_APPLIED",os.path.basename(fn),"nodes",len(g.nodes),"face",len(bpy.data.materials["脸"].node_tree.nodes))

for fn in FILES:
    if os.path.exists(fn): apply(fn)
