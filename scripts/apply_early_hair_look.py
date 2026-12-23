import bpy,os,sys,importlib,math
from mathutils import Vector
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register()
argv=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
for fn in (argv or ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']):
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); mm.register(); sc=bpy.context.scene; ob=bpy.data.objects['Firefly_Mesh']; me=ob.data
    # 1) smooth only hair loop normals to vertex normals (fix lighting seams)
    mi=next(i for i,s in enumerate(ob.material_slots) if s.material and s.material.name=='头发')
    if not ob.get('ff_v9_hair_normals'):
        new=[tuple(c.vector) for c in me.corner_normals]
        for p in me.polygons:
            if p.material_index==mi:
                for li in p.loop_indices: new[li]=tuple(me.vertices[me.loops[li].vertex_index].normal)
        me.normals_split_custom_set(new); me.update(); ob['ff_v9_hair_normals']=True; print('V9_NORMALS',fn)
    # 2) hair color and highlight from original texture luminance (not repaint)
    m=bpy.data.materials['头发']; nt=m.node_tree; g=nt.nodes.get('mmt_shading') or next(n for n in nt.nodes if n.type=='GROUP' and n.node_tree and n.node_tree.name=='MikuMikuToon_Shading'); g.inputs['Brightness'].default_value=.80; g.inputs['Specular Strength'].default_value=0.0
    if 'V9 Hair Highlight Boost' in nt.nodes:
        for n in ['V9 Hair Highlight Boost','V9 Hair Highlight Mask','V9 Hair Luminance']:
            nd=nt.nodes.get(n)
            if nd: nt.nodes.remove(nd)
    tex=next(n for n in nt.nodes if n.type=='TEX_IMAGE' and n.name=='mmt_base_tex'); bw=nt.nodes.new('ShaderNodeRGBToBW'); bw.name='V9 Hair Luminance'; bw.location=(-120,200); nt.links.new(tex.outputs['Color'],bw.inputs['Color'])
    mr=nt.nodes.new('ShaderNodeMapRange'); mr.name='V9 Hair Highlight Mask'; mr.location=(60,200); mr.clamp=True; mr.inputs['From Min'].default_value=.72; mr.inputs['From Max'].default_value=.77; mr.inputs['To Min'].default_value=0; mr.inputs['To Max'].default_value=1; nt.links.new(bw.outputs['Val'],mr.inputs['Value'])
    mx=nt.nodes.new('ShaderNodeMixRGB'); mx.name='V9 Hair Highlight Boost'; mx.blend_type='MIX'; mx.location=(280,200); mx.inputs['Fac'].default_value=.8; nt.links.new(mr.outputs['Result'],mx.inputs['Fac']); nt.links.new(tex.outputs['Color'],mx.inputs['Color1']); mx.inputs['Color2'].default_value=(1,1,1,1); nt.links.new(mx.outputs['Color'],g.inputs['Base Color']); print('V9_HAIR',fn)
    # 3) key softer and lower
    sun=bpy.data.objects['FF_KeySun']; sun.data.energy=3.2; sun.data.angle=math.radians(12)
    # 4) fill / rim area lights; parent them under FF | Firefly so comp carries them
    coll=bpy.data.collections.get('FF | Firefly') or sc.collection
    def area(name,loc,target,energy,color,size):
        old=bpy.data.objects.get(name)
        if old: bpy.data.objects.remove(old,do_unlink=True)
        d=bpy.data.lights.new(name,'AREA'); d.energy=energy; d.color=color; d.shape='DISK'; d.size=size; d.use_shadow=False; o=bpy.data.objects.new(name,d); coll.objects.link(o); o.location=loc; o.rotation_euler=(Vector(target)-o.location).to_track_quat('-Z','Y').to_euler(); return o
    area('FF_Fill_Area',(1.55,-2.25,1.35),(0,0,1.2),22.0,(0.76,0.84,1.0),2.0)
    area('FF_Rim_Area',(-1.05,1.45,1.85),(0,0,1.4),35.0,(0.82,0.9,1.0),1.5)
    sc.view_settings.exposure=.8; sc.render.use_stamp=False
    # push the 3-light rig into MMT's light vector state, then save
    try:
        ms=importlib.import_module('miku_miku_toon.mmt_shading'); ms._write_light(sc); print('V9_WRITE_LIGHT_OK',fn)
    except Exception as e: print('V9_WRITE_LIGHT_ERR',repr(e))
    ob['ff_v9']='hair normals smoothed; hair Brightness .8 + original-texture highlight boost; key 3.2/12deg; fill 22W; rim 35W; 3-point MMT rig'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('V9_SAVED',fn)
print('DONE')