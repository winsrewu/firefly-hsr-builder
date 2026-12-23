import bpy, os, sys, math, random, traceback
from mathutils import Vector, Matrix
BASE = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(BASE,'scripts'))
import ff_node_utils as U
from ff_node_utils import N, link, math as mth, vmath, smooth, clamp01, mixrgb, col3, rgb_node, value, combine_xyz
from bpy_extras.object_utils import world_to_camera_view

ASPECT = 0.8
TARGET = Vector((0.0, -0.01, 0.96))
CAM_DIR = Vector((0.30, -0.95, 0.07)).normalized()
CAM_DIST = 4.10
LENS = 70.0
COLL = None
CAM = None

def move_to_coll(ob, coll=None):
    coll = coll or COLL
    for c in list(ob.users_collection): c.objects.unlink(ob)
    coll.objects.link(ob)
    return ob

def emission_mat(name, color, strength=1.0, tinted_tint=False):
    m = bpy.data.materials.get(name)
    if m: bpy.data.materials.remove(m)
    m = bpy.data.materials.new(name); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out = N(nt,'ShaderNodeOutputMaterial','Material Output',(320,0))
    em = N(nt,'ShaderNodeEmission','Emission',(40,0)); em.inputs['Color'].default_value=(color[0],color[1],color[2],1.0); em.inputs['Strength'].default_value=strength
    link(nt, em.outputs[0], out.inputs['Surface'])
    m['ff_stage_material']=True
    return m

def plane_obj(name, size, loc, quat=None, mat=None, subdiv=0):
    bpy.ops.mesh.primitive_plane_add(size=size, location=loc)
    ob=bpy.context.object; ob.name=name; move_to_coll(ob)
    if quat is not None: ob.rotation_mode='QUATERNION'; ob.rotation_quaternion=quat
    if mat: ob.data.materials.append(mat)
    return ob

def radial_node(nt, u, v, cu, cv, radius, power=1.5, name=None, aspect=ASPECT, loc=(0,0)):
    x,y=loc
    du = mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',u,cu,loc=(x,y)),aspect,loc=(x+160,y),name=(name or '')+' du·aspect')
    dv = mth(nt,'SUBTRACT',v,cv,loc=(x,y-60))
    comb = combine_xyz(nt,du,dv,0.0,loc=(x+320,y-20))
    ln = vmath(nt,'LENGTH',comb,loc=(x+470,y-20),name=(name or '')+' radius')
    mr = N(nt,'ShaderNodeMapRange',(name or '')+' falloff',(x+640,y-20),interpolation_type='SMOOTHSTEP',clamp=True)
    link(nt,ln,mr.inputs[0]); mr.inputs[1].default_value=0.0; mr.inputs[2].default_value=radius; mr.inputs[3].default_value=1.0; mr.inputs[4].default_value=0.0
    return mth(nt,'POWER',mr.outputs[0],power,loc=(x+840,y-20),name=(name or '')+' falloff power')

def additive_glow(nt, base_color, color, mask, loc):
    scaled = vmath(nt,'SCALE',rgb_node(nt,color,loc=(loc[0]-230,loc[1]-110)),scale=mask,loc=loc)
    return mixrgb(nt,'ADD',1.0,base_color,scaled,loc=(loc[0]+180,loc[1]),name='add glow')

def make_backdrop_mat():
    m = bpy.data.materials.new('FF | Backdrop Gradient'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out = N(nt,'ShaderNodeOutputMaterial','Material Output',(2600,120))
    em = N(nt,'ShaderNodeEmission','Backdrop Emission',(2350,120)); em.inputs['Strength'].default_value=1.0
    link(nt,em.outputs[0],out.inputs['Surface'])
    w = N(nt,'ShaderNodeTexCoord','Screen (Window)',(-2400,350)).outputs['Window']
    sep = N(nt,'ShaderNodeSeparateXYZ','Window U V',(-2200,350)); link(nt,w,sep.inputs[0]); u=sep.outputs[0]; v=sep.outputs[1]
    # vertical night-sky base
    vr = N(nt,'ShaderNodeValToRGB','Night sky vertical gradient',(-2000,590))
    link(nt,v,vr.inputs[0]); el=vr.color_ramp.elements
    el[0].position=0.0; el[0].color=(0.002,0.007,0.018,1)
    el[1].position=1.0; el[1].color=(0.0015,0.005,0.016,1)
    e=el.new(0.48); e.color=(0.005,0.022,0.047,1)
    col = vr.outputs[0]
    # big teal aurora behind the head
    g1=radial_node(nt,u,v,0.52,0.64,0.58,1.8,'Teal glow',loc=(-1900,230))
    col=additive_glow(nt,col,(0.016,0.120,0.185),g1,(-500,320))
    # violet bloom lower left
    g2=radial_node(nt,u,v,0.17,0.28,0.38,2.0,'Violet glow',loc=(-1900,-100))
    col=additive_glow(nt,col,(0.060,0.017,0.084),g2,(-500,80))
    # warm ember near upper right
    g3=radial_node(nt,u,v,0.89,0.56,0.25,1.9,'Ember glow',loc=(-1900,-430))
    col=additive_glow(nt,col,(0.050,0.023,0.007),g3,(-500,-160))
    # diagonal aurora haze
    line_pos = mth(nt,'ADD',0.52,mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',u,0.5,loc=(-1900,-760)),0.42,loc=(-1730,-760)),loc=(-1550,-760))
    sd = mth(nt,'ABSOLUTE',mth(nt,'SUBTRACT',v,line_pos,loc=(-1370,-760)),loc=(-1190,-760))
    band = smooth(nt,sd,0.0,0.20,loc=(-1010,-760),name='aurora band')
    band = mth(nt,'MULTIPLY',band,smooth(nt,u,0.02,0.6,loc=(-1010,-940)),loc=(-660,-820))
    col=additive_glow(nt,col,(0.006,0.028,0.045),band,(10,-600))
    # vignette (screen-space)
    vg=radial_node(nt,u,v,0.5,0.56,0.70,1.15,'vignette falloff',loc=(-1900,-1200))
    vg=mth(nt,'MULTIPLY',vg,0.58,loc=(-850,-1200)); vg=mth(nt,'ADD',vg,0.38,loc=(-680,-1200))
    col=mixrgb(nt,'MULTIPLY',1.0,col,col3(nt,vg,vg,vg,loc=(-490,-1160)),loc=(360,-450),name='Vignette')
    link(nt,col,em.inputs['Color'])
    m['ff_stage_material']=True
    return m

def make_floor_mat():
    m=bpy.data.materials.new('FF | Stage Disc · night pool'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=N(nt,'ShaderNodeOutputMaterial','Material Output',(2200,100))
    em=N(nt,'ShaderNodeEmission','Floor Emission',(1950,100)); em.inputs['Strength'].default_value=1.0; link(nt,em.outputs[0],out.inputs['Surface'])
    pos=N(nt,'ShaderNodeNewGeometry','World Position',(-1900,300)).outputs['Position']
    sep=N(nt,'ShaderNodeSeparateXYZ','World X Y Z',(-1700,300)); link(nt,pos,sep.inputs[0]); x=sep.outputs[0]; y=sep.outputs[1]
    # horizontal radial base
    rad=vmath(nt,'LENGTH',combine_xyz(nt,x,y,0.0,loc=(-1300,500)),loc=(-1120,500),name='floor radius')
    mr=N(nt,'ShaderNodeMapRange','floor falloff',(-940,500),interpolation_type='SMOOTHSTEP',clamp=True); link(nt,rad,mr.inputs[0]); mr.inputs[1].default_value=0.08; mr.inputs[2].default_value=1.01; mr.inputs[3].default_value=0.0; mr.inputs[4].default_value=1.0
    col=mixrgb(nt,'MIX',mr.outputs[0],rgb_node(nt,(0.022,0.058,0.092),loc=(-940,760)),rgb_node(nt,(0.0025,0.008,0.018),loc=(-940,620)),loc=(-680,640),name='Floor base')
    # cyan pool behind/in front of feet
    g=radial_node(nt,x,y,0.0,0.12,0.80,1.9,'pool glow',aspect=0.74,loc=(-1500,-40))
    col=additive_glow(nt,col,(0.016,0.12,0.185),g,(-450,480))
    # contact shadow ellipse
    sx=mth(nt,'DIVIDE',x,0.33,loc=(-1500,-360)); sy=mth(nt,'DIVIDE',mth(nt,'SUBTRACT',y,0.0,loc=(-1670,-430)),0.165,loc=(-1500,-430))
    sd=vmath(nt,'LENGTH',combine_xyz(nt,sx,sy,0.0,loc=(-1320,-380)),loc=(-1140,-380))
    sf=smooth(nt,sd,0.42,1.10,loc=(-950,-380),name='contact shadow mask')
    sf=mth(nt,'MULTIPLY',sf,0.95,loc=(-760,-380))
    col=mixrgb(nt,'MIX',sf,col,rgb_node(nt,(0.0008,0.0020,0.0060),loc=(-760,-520)),loc=(130,480),name='Contact shadow')
    # darken the very edge so the little stage reads as a levitating disc
    edge=smooth(nt,rad,0.88,1.02,loc=(-940,-760),name='disc edge shade')
    edge=mth(nt,'MULTIPLY',edge,0.78,loc=(-760,-760))
    col=mixrgb(nt,'MIX',edge,col,rgb_node(nt,(0.001,0.004,0.010),loc=(-760,-900)),loc=(540,480),name='Disc edge shade')
    # subtle concentric floor ripple (low energy)
    ring=mth(nt,'SINE',mth(nt,'MULTIPLY',rad,17.0,loc=(-940,-680)),loc=(-760,-680)) if False else None
    link(nt,col,em.inputs['Color'])
    m['ff_stage_material']=True
    return m

def torus(name, major, minor, loc, rot, mat, major_segments=160, minor_segments=8):
    bpy.ops.mesh.primitive_torus_add(major_radius=major, minor_radius=minor, major_segments=major_segments, minor_segments=minor_segments, location=loc, rotation=rot)
    ob=bpy.context.object; ob.name=name; move_to_coll(ob); ob.data.materials.append(mat); return ob

def box(name, loc, scale, rot, mat, coll=None):
    bpy.ops.mesh.primitive_cube_add(size=1.0, location=loc, rotation=rot); ob=bpy.context.object; ob.name=name; ob.scale=scale; move_to_coll(ob,coll); ob.data.materials.append(mat); return ob

def arc_curve(name, center, radius, a0, a1, bevel, mat, n=48):
    cu=bpy.data.curves.new(name,'CURVE'); cu.dimensions='3D'; cu.resolution_u=2; cu.bevel_depth=bevel; cu.bevel_resolution=3; cu.use_fill_caps=True
    sp=cu.splines.new('POLY'); sp.points.add(n-1)
    for i in range(n):
        a=math.radians(a0+(a1-a0)*i/(n-1)); sp.points[i].co=(center[0]+radius*math.cos(a),center[1],center[2]+radius*math.sin(a),1.0)
    ob=bpy.data.objects.new(name,cu); COLL.objects.link(ob); ob.data.materials.append(mat); return ob

def build_stage_materials():
    make_backdrop_mat(); make_floor_mat()
    return {
      'halo': emission_mat('FF | Halo · cyan', (0.075,0.50,0.90), 1.05),
      'halo_dim': emission_mat('FF | Halo · deep cyan', (0.025,0.24,0.40), 0.85),
      'gold': emission_mat('FF | Accent · ember gold', (0.85,0.43,0.12), 0.95),
      'pale': emission_mat('FF | Accent · moon white', (0.58,0.76,1.0), 0.95),
      'ring': emission_mat('FF | Pedestal · cyan', (0.055,0.43,0.72), 0.95),
      'ring_dim': emission_mat('FF | Pedestal · dim cyan', (0.035,0.20,0.32), 0.85),
      'rim': emission_mat('FF | Pedestal · disc rim', (0.035,0.20,0.33), 0.9),
      'dot_gold': emission_mat('FF | Fireflies · amber', (1.0,0.46,0.075), 2.8),
      'dot_cyan': emission_mat('FF | Fireflies · azure', (0.055,0.50,0.95), 2.6),
      'dot_rose': emission_mat('FF | Fireflies · rose', (1.0,0.22,0.30), 2.2),
    }

def build_environment(mats):
    global COLL
    scene=bpy.context.scene
    # Backdrop, camera-facing, placed 2.7 m behind subject along the lens axis
    fwd=(TARGET-CAM.location).normalized()
    bd_loc=TARGET + fwd*2.75
    bq=(-fwd).to_track_quat('Z','Y')
    backdrop=plane_obj('FF_Backdrop', 16.0, bd_loc, bq, bpy.data.materials['FF | Backdrop Gradient'])
    backdrop.visible_shadow=False
    # Levitating circular stage disc — no horizon line
    bpy.ops.mesh.primitive_circle_add(vertices=160, radius=1.02, fill_type='NGON', location=(0,0,-0.001))
    disc=bpy.context.object; disc.name='FF_StageDisc'; move_to_coll(disc); disc.data.materials.append(bpy.data.materials['FF | Stage Disc · night pool']); disc.visible_shadow=False
    # halo: hairline orbit + broken luminous calligraphic arcs
    hc=Vector((0.035,0.66,1.155))
    torus('FF_Halo_Orbit',0.652,0.0018,hc,(math.radians(90),0,0),mats['halo_dim'],major_segments=192,minor_segments=6)
    for nm,r,a0,a1,bv,ma,nn in [('FF_Halo_Arc_A',0.658,18,76,0.0034,mats['halo'],64),('FF_Halo_Arc_B',0.658,104,171,0.0034,mats['pale'],64),('FF_Halo_Arc_C',0.658,-166,-112,0.0034,mats['halo'],60),('FF_Halo_Arc_D',0.658,-70,-22,0.0034,mats['halo'],60)]:
        arc_curve(nm,(hc.x,hc.y+0.015,hc.z),r,a0,a1,bv,ma,n=nn)
    arc_curve('FF_Halo_Gold_A',(hc.x,hc.y+0.03,hc.z),0.795,26,68,0.0028,mats['gold'],n=52)
    arc_curve('FF_Halo_Gold_B',(hc.x,hc.y+0.03,hc.z),0.795,-153,-111,0.0026,mats['gold'],n=48)
    arc_curve('FF_Halo_Outer',(hc.x,hc.y+0.03,hc.z),0.85,116,151,0.0017,mats['halo_dim'],n=44)
    arc_curve('FF_Halo_Outer2',(hc.x,hc.y+0.03,hc.z),0.85,-62,-29,0.0017,mats['halo_dim'],n=42)
    ticks=[15,45,75,105,135,165,195,225,255,285,315,345]
    for i,deg in enumerate(ticks):
        a=math.radians(deg); big=(i%3==0); ln=0.028 if big else 0.015; rr=0.706 if big else 0.698
        loc=(hc.x+rr*math.sin(a),hc.y+0.012,hc.z+rr*math.cos(a))
        box('FF_Halo_Tick_%02d'%i, loc, (0.0030 if big else 0.0020,0.0030 if big else 0.0020,ln), (0,a,0), mats['pale'] if big else mats['halo_dim'])
    # pedestal orbits and small markers
    torus('FF_Pedestal_Ring_A',0.635,0.0034,(0,0,0.006),(0,0,0),mats['ring'],major_segments=192,minor_segments=8)
    torus('FF_Pedestal_Ring_B',0.735,0.0019,(0,0,0.004),(0,0,0),mats['ring_dim'],major_segments=192,minor_segments=6)
    torus('FF_Pedestal_DiscRim',1.005,0.0028,(0,0,0.003),(0,0,0),mats['rim'],major_segments=192,minor_segments=6)
    for i,deg in enumerate(range(0,360,30)):
        a=math.radians(deg); big=(i%3==0); ln=.040 if big else .022; rr=.686
        box('FF_Pedestal_Tick_%02d'%i,(rr*math.cos(a),rr*math.sin(a),0.006),(.0040 if big else .0025,ln,.0018),(0,0,a),mats['ring'] if big else mats['ring_dim'])
        if big:
            torus('FF_Pedestal_Node_%02d'%(i//3),0.012,0.0022,(rr*math.cos(a),rr*math.sin(a),0.0055),(0,0,0),mats['gold'],major_segments=24,minor_segments=5)
    return backdrop, disc, []

def screen_to_world(u,v,depth):
    camd=CAM.data; h=depth*camd.sensor_height/camd.lens; w=h*ASPECT
    local=Vector(((u-0.5)*w,(v-0.5)*h,-depth))
    return CAM.matrix_world @ local

def build_particles_fixed(mats):
    scene=bpy.context.scene; proto_meshes={}
    for k in ['dot_gold','dot_cyan','dot_rose']:
        bpy.ops.mesh.primitive_ico_sphere_add(subdivisions=2, radius=1.0); ob=bpy.context.object; me=ob.data; me.name='FF_Mote_'+k; me.materials.append(mats[k]); bpy.data.objects.remove(ob,do_unlink=True); proto_meshes[k]=me
    matkeys=['dot_gold','dot_gold','dot_gold','dot_cyan','dot_cyan','dot_rose']; pts=[]; placed=0
    def add(pos,size,key,label=None):
        nonlocal placed
        ob=bpy.data.objects.new(label or ('FF_Firefly_%02d'%placed),proto_meshes[key]); COLL.objects.link(ob); ob.location=pos; ob.scale=(size,)*3; ob.visible_shadow=False; pts.append(pos); placed+=1; return ob
    # Background / mid-field motes (world-anchored, mostly behind the orbit)
    random.seed(82); tries=0; nbg=0
    while nbg<27 and tries<6000:
        tries+=1
        pos=Vector((random.uniform(-1.52,1.72),random.uniform(0.16,1.08),random.uniform(0.30,2.04)))
        ndc=world_to_camera_view(scene,CAM,pos)
        if not (0.055<ndc.x<0.945 and 0.075<ndc.y<0.955): continue
        if 0.345<ndc.x<0.685 and 0.145<ndc.y<0.815: continue
        if any((pos-p).length<0.135 for p in pts): continue
        size=random.uniform(0.0040,0.0100)*(1.42 if random.random()<0.18 else 1.0)
        add(pos,size,random.choice(matkeys)); nbg+=1
    # Soft foreground bokeh at the corners (depth 2.5 m vs. subject 4.35 m)
    bokeh=[(0.075,0.855,0.0085,'dot_gold'),(0.925,0.790,0.0070,'dot_cyan'),(0.070,0.245,0.0060,'dot_cyan'),(0.930,0.265,0.0080,'dot_gold'),(0.805,0.920,0.0055,'dot_rose'),(0.190,0.910,0.0060,'dot_gold')]
    for i,(u,v,sz,key) in enumerate(bokeh):
        add(screen_to_world(u,v,2.5),sz,key,'FF_Bokeh_%02d'%i)
    print('PARTICLES',placed,'tries',tries)
    return pts

def make_wing_material():
    m=bpy.data.materials.new('FF | Wing Glass'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=N(nt,'ShaderNodeOutputMaterial','Material Output',(980,40))
    uv=N(nt,'ShaderNodeTexCoord','Wing UV',(-1000,200)).outputs['UV']
    sep=N(nt,'ShaderNodeSeparateXYZ','uv',(-820,200)); link(nt,uv,sep.inputs[0]); u=sep.outputs[0]; v=sep.outputs[1]
    ramp=N(nt,'ShaderNodeValToRGB','Wing glass gradient',(-580,280)); link(nt,v,ramp.inputs[0]); el=ramp.color_ramp.elements
    el[0].position=0.0; el[0].color=(0.014,0.25,0.48,1); el[1].position=1.0; el[1].color=(0.95,0.44,0.11,1)
    e=el.new(0.32); e.color=(0.025,0.46,0.78,1); e=el.new(0.64); e.color=(0.08,0.48,0.84,1); e=el.new(0.85); e.color=(0.50,0.38,0.78,1)
    em=N(nt,'ShaderNodeEmission','Wing Emission',(-80,180)); em.inputs['Strength'].default_value=1.25; link(nt,ramp.outputs[0],em.inputs['Color'])
    uc=mth(nt,'ABSOLUTE',mth(nt,'SUBTRACT',mth(nt,'MULTIPLY',u,2.0,loc=(-820,-60)),1.0,loc=(-650,-60)),loc=(-480,-60))
    across=mth(nt,'SUBTRACT',1.0,uc,loc=(-310,-60)); across=mth(nt,'POWER',across,0.75,loc=(-140,-60))
    taper=mth(nt,'SINE',mth(nt,'MULTIPLY',v,math.pi,loc=(-480,-280)),loc=(-300,-280)); taper=mth(nt,'MAXIMUM',taper,0.0,loc=(-120,-280)); taper=mth(nt,'POWER',taper,0.65,loc=(60,-280))
    basealpha=mth(nt,'MULTIPLY',across,0.155,loc=(220,-120))
    edgeband=mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',1.0,across,loc=(220,-300)),0.085,loc=(390,-300))
    alpha=mth(nt,'ADD',basealpha,edgeband,loc=(560,-180)); alpha=mth(nt,'MULTIPLY',alpha,taper,loc=(730,-180))
    tr=N(nt,'ShaderNodeBsdfTransparent','Transparent',(480,-560)); mx=N(nt,'ShaderNodeMixShader','Glass Alpha',(760,20)); link(nt,alpha,mx.inputs[0]); link(nt,tr.outputs[0],mx.inputs[1]); link(nt,em.outputs[0],mx.inputs[2]); link(nt,mx.outputs[0],out.inputs['Surface'])
    m.surface_render_method='BLENDED'; m.use_backface_culling=False
    try: m.show_transparent_back=False
    except Exception: pass
    m['ff_stage_material']=True
    return m

def wing_leaf(name, root, tip, width, bulge, mat, n=28):
    root=Vector(root); tip=Vector(tip); d=tip-root; L=d.length; dr=d.normalized(); up=Vector((0,1,0)); perp=dr.cross(up).normalized()
    verts=[]; faces=[]; uvs=[]
    for i in range(n+1):
        t=i/n; center=root+dr*(L*t)+perp*(bulge*L*math.sin(math.pi*t)); w=width*0.5*(math.sin(math.pi*t)**0.70)*(1.0-0.22*t)
        for j in (0,1):
            verts.append(center + perp*((j*2-1)*w) + up*(0.015*math.sin(i*1.3)*math.sin(math.pi*t))); uvs.append((float(j),t))
    for i in range(n):
        a=i*2; faces.append((a,a+1,a+3,a+2))
    me=bpy.data.meshes.new(name); me.from_pydata(verts,[],faces); me.update()
    uvl=me.uv_layers.new(name='UVMap')
    for poly in me.polygons:
        for li in poly.loop_indices: uvl.data[li].uv=uvs[me.loops[li].vertex_index]
    ob=bpy.data.objects.new(name,me); COLL.objects.link(ob); me.materials.append(mat); ob['ff_role']='Translucent light-wing blade; purely decorative stage element.'; return ob

def build_wings():
    wm=make_wing_material()
    for nm,root,tip,w,bulge in [('FF_Wing_L_Upper',(-0.18,0.79,1.31),(-1.10,0.79,1.72),0.145,0.065),('FF_Wing_L_Lower',(-0.21,0.78,1.21),(-1.13,0.78,0.92),0.105,-0.055),('FF_Wing_R_Upper',(0.18,0.79,1.31),(1.00,0.79,1.70),0.135,-0.065),('FF_Wing_R_Lower',(0.21,0.78,1.20),(1.08,0.78,0.91),0.095,0.055)]:
        wing_leaf(nm,root,tip,w,bulge,wm)

def setup_camera():
    global CAM
    scene=bpy.context.scene
    camd=bpy.data.cameras.new('FF_Hero_Camera'); CAM=bpy.data.objects.new('FF_Hero_Camera',camd); COLL.objects.link(CAM); scene.camera=CAM
    CAM.location=TARGET + CAM_DIR*CAM_DIST
    CAM.rotation_euler=(TARGET-CAM.location).to_track_quat('-Z','Y').to_euler()
    camd.lens=LENS; camd.sensor_fit='VERTICAL'; camd.sensor_height=36.0; camd.clip_start=0.05; camd.clip_end=100.0
    camd.dof.use_dof=True; camd.dof.aperture_fstop=4.0; camd.dof.aperture_blades=7
    focus=bpy.data.objects.new('FF_Focus',None); COLL.objects.link(focus); focus.empty_display_size=0.04; focus.location=(0.0,-0.05,1.26); camd.dof.focus_object=focus
    print('CAM LOC',tuple(round(v,3) for v in CAM.location))
    return CAM

def setup_compositor():
    scene=bpy.context.scene
    comp=bpy.data.node_groups.get('FF_Compositor')
    if comp: bpy.data.node_groups.remove(comp)
    comp=bpy.data.node_groups.new('FF_Compositor','CompositorNodeTree'); comp.use_fake_user=True
    comp.interface.new_socket(name='Image',in_out='OUTPUT',socket_type='NodeSocketColor')
    rl=comp.nodes.new('CompositorNodeRLayers'); rl.scene=scene; rl.location=(-520,80)
    gl=comp.nodes.new('CompositorNodeGlare'); gl.name='FF | Soft Bloom'; gl.label='Soft Bloom · HSR glow'; gl.location=(-220,80)
    for val in ['Bloom','Fog Glow']:
        try: gl.inputs['Type'].default_value=val; print('GLARE_TYPE',gl.inputs['Type'].default_value); break
        except Exception as e: print('GLARE_SET_ERR',val,repr(e))
    try: gl.inputs['Quality'].default_value='High'
    except Exception: pass
    gl.inputs['Threshold'].default_value=0.88; gl.inputs['Smoothness'].default_value=0.22; gl.inputs['Maximum'].default_value=12.0; gl.inputs['Strength'].default_value=0.32; gl.inputs['Saturation'].default_value=0.95; gl.inputs['Size'].default_value=0.36
    try: gl.inputs['Tint'].default_value=(0.86,0.93,1.0,1.0)
    except Exception: pass
    go=comp.nodes.new('NodeGroupOutput'); go.location=(160,80)
    link(comp,rl.outputs['Image'],gl.inputs['Image']); link(comp,gl.outputs['Image'],go.inputs[0])
    scene.compositing_node_group=comp; scene.use_nodes=True
    return comp

def setup_render():
    scene=bpy.context.scene
    scene.render.engine='BLENDER_EEVEE'
    scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'; scene.view_settings.exposure=0.0; scene.view_settings.gamma=1.0
    scene.render.resolution_x=1440; scene.render.resolution_y=1800; scene.render.resolution_percentage=100
    scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGB'; scene.render.image_settings.color_depth='8'; scene.render.image_settings.compression=20
    scene.render.film_transparent=False; scene.render.use_file_extension=True
    try: scene.eevee.taa_render_samples=64
    except Exception: pass
    try: scene.eevee.use_shadows=True; scene.eevee.use_raytracing=False
    except Exception: pass
    w=bpy.data.worlds.get('FF_World') or bpy.data.worlds.new('FF_World'); scene.world=w; w.use_nodes=True
    w.node_tree.nodes['Background'].inputs['Color'].default_value=(0.006,0.014,0.028,1.0); w.node_tree.nodes['Background'].inputs['Strength'].default_value=0.25

def pose_firefly():
    arm=bpy.data.objects['Firefly_Rig']; scene=bpy.context.scene
    for pb in arm.pose.bones: pb.matrix_basis=Matrix.Identity(4)
    bpy.context.view_layer.update()
    def rot(bone,axis,deg):
        pb=arm.pose.bones[bone]; h=pb.matrix.translation.copy(); M=Matrix.Translation(h) @ Matrix.Rotation(math.radians(deg),4,Vector(axis)) @ Matrix.Translation(-h); pb.matrix=M @ pb.matrix; bpy.context.view_layer.update()
    # Pose B from lookdev, plus a subtle contrapposto in the legs
    rot('足.L',(0,1,0),-1.25); rot('足首.L',(0,1,0),1.25)
    rot('足.R',(0,1,0),0.70); rot('足首.R',(0,1,0),-0.70)
    rot('上半身',(0,1,0),2); rot('上半身',(0,0,1),-6)
    rot('腕.L',(0,1,0),27); rot('腕.L',(0,0,1),6); rot('腕.R',(0,1,0),-24)
    rot('ひじ.R',(1,0,0),-24); rot('ひじ.L',(1,0,0),-26)
    rot('頭',(0,1,0),-5); rot('頭',(0,0,1),7); rot('首',(0,1,0),2)
    arm['ff_pose']='Relaxed showcase stance, built with armature-space rotations; clear pose transforms to return to A-pose.'

def main():
    global COLL, CAM
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'lookdev_materials.blend'))
    scene=bpy.context.scene
    COLL=bpy.data.collections.new('FF | Stage'); scene.collection.children.link(COLL)
    setup_render(); CAM=setup_camera(); pose_firefly()
    mats=build_stage_materials()
    build_environment(mats); build_particles_fixed(mats); build_wings()
    setup_compositor()
    scene.render.filepath=os.path.join(BASE,'renders','hero_preview.png')
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'stage_scene.blend'))
    print('STAGE_SAVED')

if __name__=='__main__':
    try: main()
    except Exception: traceback.print_exc(); raise