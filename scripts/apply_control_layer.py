import bpy,os,math
from collections import defaultdict
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
files=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']
for fn in files:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); nt=bpy.data.materials['脸'].node_tree; out=nt.nodes.get('Material Output')
    # remove only BFS-unreachable legacy nodes
    seen=set(); st=[out]
    while st:
        n=st.pop()
        if n in seen: continue
        seen.add(n)
        for i in n.inputs:
            for l in i.links: st.append(l.from_node)
    dead=[n for n in nt.nodes if n not in seen]
    for n in dead: nt.nodes.remove(n)
    print('REMOVED_DEAD',fn,len(dead))
    # rename existing equivalent controls
    for old,new,lab,note in [('V28 Face Lit Colour','FF_CTRL Face Lit Colour','FF_CTRL / Face Lit Colour','RGB of lit side. Current: .73,.69,.69'),('V28 Face Shadow Colour','FF_CTRL Face Shadow Colour','FF_CTRL / Face Shadow Colour','RGB of shadow side. Current: .55,.49,.51'),('V28 Face SDF Angle Offset','FF_CTRL Light Angle Offset','FF_CTRL / Light Angle Offset','Added to face SDF threshold. + = more shadow. Current 0.0')]:
        n=nt.nodes[old]; n.name=new; n.label=lab; n['ff_note']=note
    def val(nm,lab,val,note):
        n=nt.nodes.new('ShaderNodeValue'); n.name=nm; n.label=lab; n.outputs[0].default_value=val; n['ff_note']=note; return n
    edge=val('FF_CTRL SDF Edge Half Width','FF_CTRL / SDF Edge Half Width',.006,'Half width of smoothstep around SDF threshold. 0 = pure hard; current .006 = crisp antialias. Change applies immediately.'); nt.links.new(edge.outputs[0],nt.nodes['V29 Face SDF Low'].inputs[1]); nt.links.new(edge.outputs[0],nt.nodes['V29 Face SDF High'].inputs[1])
    aod=val('FF_CTRL AO Distance','FF_CTRL / AO Distance',.08,'Ambient Occlusion distance for face AO. Current .08.'); nt.links.new(aod.outputs[0],nt.nodes['V24 Hair AO'].inputs['Distance'])
    aoa=val('FF_CTRL AO Amount','FF_CTRL / AO Amount',.65,'Multiply mix factor for face AO. Current .65.'); nt.links.new(aoa.outputs[0],nt.nodes['V24 Face AO Multiply'].inputs['Fac'])
    vs=val('FF_CTRL Vertical Start','FF_CTRL / Vertical Start',.78,'MapRange |Lz| start for vertical term. Current .78.'); nt.links.new(vs.outputs[0],nt.nodes['V28 Vertical Term'].inputs['From Min'])
    ve=val('FF_CTRL Vertical End','FF_CTRL / Vertical End',1.0,'MapRange |Lz| end for vertical term. Current 1.0.'); nt.links.new(ve.outputs[0],nt.nodes['V28 Vertical Term'].inputs['From Max'])
    vg=val('FF_CTRL Vertical Gain','FF_CTRL / Vertical Gain',.143,'MapRange output max of vertical term. Current .143.'); nt.links.new(vg.outputs[0],nt.nodes['V28 Vertical Term'].inputs['To Max'])
    lst=val('FF_CTRL Light Side Threshold','FF_CTRL / Light Side Threshold',0.0,'X > this => use Red map; else use Green map. Current 0.0.'); nt.links.new(lst.outputs[0],nt.nodes['V19 Light From Right'].inputs[1])
    hf=nt.nodes.new('ShaderNodeCombineXYZ'); hf.name='FF_CTRL Head Forward'; hf.label='FF_CTRL / Head Forward (XYZ)'; hf.inputs['X'].default_value=0; hf.inputs['Y'].default_value=-1; hf.inputs['Z'].default_value=0; hf['ff_note']='Reference forward vector used in angle dot product. Current (0,-1,0).'; nt.links.new(hf.outputs[0],nt.nodes['V28 Dot HeadForward'].inputs[1])
    print('CONTROLS_ADDED',fn)
    # compute depth ranks for logic nodes only (not controls)
    ctrl={n for n in nt.nodes if n.name.startswith('FF_CTRL')}; logic=[n for n in nt.nodes if n not in ctrl and n.type!='FRAME']; L=set(logic)
    deps={n:set(l.from_node for i in n.inputs for l in i.links if l.from_node in L) for n in logic}
    rank={}
    def rk(n):
        if n in rank: return rank[n]
        rank[n]=0 if not deps[n] else 1+max(rk(p) for p in deps[n]); return rank[n]
    for n in logic: rk(n)
    cols=defaultdict(list)
    for n in logic: cols[rank[n]].append(n)
    for d,grp in cols.items():
        grp.sort(key=lambda n:n.name)
        for i,n in enumerate(grp): n.location=(d*300, (len(grp)-1)*110 - i*220)
    print('RANKS',fn,{d:len(g) for d,g in sorted(cols.items())})
    # build stage frames from name membership
    def frame(nm,label,names,color,top):
        f=nt.nodes.new('NodeFrame'); f.name=nm; f.label=label; f.label_size=24; f.use_custom_color=True; f.color=color; selected=[nt.nodes[x] for x in names if x in nt.nodes]
        f.location.x=min(n.location.x for n in selected)-30; f.location.y=max(n.location.y for n in selected)+55
        for n in selected: n.parent=f; n.location.x-=f.location.x; n.location.y-=f.location.y
        return f
    # use halves: source/side and angle threshold, tone/output - classify by name sets to avoid frame content guessing
    src={'mmt_face_sdf_uv','mmt_face_sdf','V19 Facemap RGB Split','V19 Live Light','V19 Live Light X','V19 RminusG','V19 Light From Right','V19 Channel Pick Mul','V19 SDF Selected Channel'}
    thr={'V28 Light XY Vector','V28 Light XY Length','V28 Dot HeadForward','V28 Cos Light Forward','V28 Clamp Cos','V28 Angle Pi','V28 Angle Normalized','V28 Abs Light Z','V28 Vertical Term','V28 Face SDF Threshold','V28 Face SDF Threshold + Offset','V29 Face SDF Low','V29 Face SDF High','V29 Face SDF Soft Hard Mask'}
    tone={'FF_CTRL Face Lit Colour','FF_CTRL Face Shadow Colour','V28 Face SDF Dynamic Mix','V24 Hair AO','V24 Face AO Multiply','V23 Face Emission (SDF only)','Material Output'}
    f1=frame('FF_01_FRAME','FF 01 / FACEMAP · LIVE LIGHT · SIDE SELECT',src,(0.16,0.27,0.34),None)
    f2=frame('FF_02_FRAME','FF 02 / ANGLE-DRIVEN SDF THRESHOLD',thr,(0.23,0.22,0.38),None)
    # f3 includes tone nodes but not FF_CTRL colour nodes? Those are control, should move to CTRL frame later; pull them out of tone first
    tone.discard('FF_CTRL Face Lit Colour'); tone.discard('FF_CTRL Face Shadow Colour')
    f3=frame('FF_03_FRAME','FF 03 / TONE · AO · EMISSION',tone,(0.28,0.24,0.18),None)
    ctrl_frame=nt.nodes.new('NodeFrame'); ctrl_frame.name='FF_CTRL_FRAME'; ctrl_frame.label='FF CTRL / EDIT THESE VALUES  →  changes apply immediately'; ctrl_frame.label_size=30; ctrl_frame.use_custom_color=True; ctrl_frame.color=(0.28,0.2,0.12); ctrl_frame.location=(1300,1000)
    order=['FF_CTRL Face Lit Colour','FF_CTRL Face Shadow Colour','FF_CTRL Light Angle Offset','FF_CTRL SDF Edge Half Width','FF_CTRL AO Amount','FF_CTRL AO Distance','FF_CTRL Vertical Start','FF_CTRL Vertical End','FF_CTRL Vertical Gain','FF_CTRL Light Side Threshold','FF_CTRL Head Forward']
    for i,nm in enumerate(order):
        n=nt.nodes[nm]; n.parent=ctrl_frame; n.location=(20+(i%4)*300, -40-(i//4)*135)
    # descriptive labels for other important nodes
    for nm,lab in [('V19 SDF Selected Channel','Selected FaceMap channel (R/G)'),('V29 Face SDF Soft Hard Mask','SDF mask → smoothstep threshold'),('V28 Face SDF Dynamic Mix','Face tone mix (shadow↔lit)'),('V24 Hair AO','Face contact AO (distance control)'),('V24 Face AO Multiply','AO multiply (amount control)')]:
        if nm in nt.nodes: nt.nodes[nm].label=lab
    bpy.context.scene['ff_v31_control']='Edit FF_CTRL* nodes in material 脸: immediate depsgraph. Control frame at (1300,1000). 3 logic frames.'; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True); print('SAVED_V31',fn)
print('DONE')