"""Calibrate the linear light angle to the face SDF threshold with a monotone cubic curve.

History / why this exists: half-Lambert was tried and looked worse, so the linear
acos(cos)/pi face-angle response was kept. But with a linear threshold the actual shadow
boundary still moves non-linearly: slow at first, then very fast where the SDF alpha has
a dense threshold band (around 56-90 degrees in the default sweep). As a workaround, this
stage inserts a Blender Float Curve (monotone AUTO_CLAMPED cubic) fitted to the inverse
coverage CDF of the current face SDF, so the visible shadow coverage changes approximately
linearly with light angle.

Angle x = acos(clamp(dot(HeadForward, normalized light XY)))/pi.
Threshold y = the Float Curve output, then FF_CTRL Face SDF Angle Offset is added and
FF_CTRL Face SDF Threshold Max clamps it. x and y are normalized 0..1.
FF_CTRL Face SDF Curve Mix (0..1, default 0.7) blends the original linear angle (0) with the
coverage-calibrated FloatCurve (1). Reason for this knob: full calibration can make some
high-detail SDF areas look over-smooth / more jagged; a partial mix keeps most of the
coverage-linear motion while retaining some original faster response in those areas.
"""
import bpy, os, json
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
DATA=json.load(open(os.path.join(os.path.dirname(os.path.abspath(__file__)),'face_sdf_angle_curve.json'),encoding='utf-8'))
KNOTS=DATA['knots']

def set_curve(n,pts):
    m=n.mapping; cur=m.curves[0]
    if len(cur.points)>2:
        while len(cur.points)>2: cur.points.remove(cur.points[-1])
    cur.points[0].location=(pts[0][0],pts[0][1]); cur.points[1].location=(pts[-1][0],pts[-1][1])
    for x,y in pts[1:-1]: cur.points.new(x,y)
    for p in cur.points: p.handle_type='AUTO_CLAMPED'
    m.use_clip=True; m.clip_min_x=0.0; m.clip_max_x=1.0; m.clip_min_y=0.0; m.clip_max_y=1.0; m.update()

for fn in FILES:
    P=os.path.join(B,fn)
    if not os.path.exists(P): continue
    bpy.ops.wm.open_mainfile(filepath=P); nt=bpy.data.materials['脸'].node_tree
    th=nt.nodes['V28 Face SDF Threshold']; off=nt.nodes['V28 Face SDF Threshold + Offset']
    n=nt.nodes.get('FF Face SDF Angle Curve')
    if n is None:
        n=nt.nodes.new('ShaderNodeFloatCurve'); n.name='FF Face SDF Angle Curve'; n.label='Face SDF angle curve (monotone cubic Hermite)'
        n.inputs['Factor'].default_value=1.0; n.location=(th.location.x+260,th.location.y-90)
    set_curve(n,KNOTS)
    for l in list(n.inputs['Value'].links): nt.links.remove(l)
    nt.links.new(th.outputs[0],n.inputs['Value'])
    ctl=nt.nodes.get('FF_CTRL Face SDF Curve Mix')
    if ctl is None:
        # Default 0.7: full coverage-linear calibration looks over-smooth in the noisy SDF areas; keep some original motion.
        ctl=nt.nodes.new('ShaderNodeValue'); ctl.name='FF_CTRL Face SDF Curve Mix'; ctl.label='FF_CTRL / Face SDF Curve Mix (0=linear,1=calibrated)'; ctl.outputs[0].default_value=0.7
    mx=nt.nodes.get('FF Face SDF Curve Blend')
    if mx is None:
        mx=nt.nodes.new('ShaderNodeMix'); mx.name='FF Face SDF Curve Blend'; mx.label='Face SDF angle: linear <-> calibrated (Curve Mix)'; mx.data_type='FLOAT'; mx.blend_type='MIX'
    _fi=next(i for i in mx.inputs if i.identifier=='Factor_Float'); _ai=next(i for i in mx.inputs if i.identifier=='A_Float'); _bi=next(i for i in mx.inputs if i.identifier=='B_Float'); _bo=next(o for o in mx.outputs if o.identifier=='Result_Float')
    for _s in (_fi,_ai,_bi):
        for l in list(_s.links): nt.links.remove(l)
    nt.links.new(ctl.outputs[0],_fi); nt.links.new(th.outputs[0],_ai); nt.links.new(n.outputs[0],_bi)
    for l in list(off.inputs[0].links): nt.links.remove(l)
    nt.links.new(_bo,off.inputs[0])
    sc=bpy.context.scene; sc['ff_face_sdf_angle_curve']='49-knot monotone cubic Hermite Float Curve; x=acos/pi, y=threshold; fitted to inverse shadow-coverage CDF of FF_HSR_FaceMap_W168_SDF_RG alpha'
    print('SDF_ANGLE_CURVE_APPLIED',fn,'knots',len(n.mapping.curves[0].points),'nodes',len(nt.nodes),'links',len(nt.links))
    bpy.ops.wm.save_as_mainfile(filepath=P,compress=True)
