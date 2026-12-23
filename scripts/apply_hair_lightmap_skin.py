import bpy,os,sys,importlib
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); T=os.path.join(BASE,'textures'); sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register(); ms=importlib.import_module('miku_miku_toon.mmt_shading')
def add_hair_layer(nt):
    if nt.nodes.get('V12 HairLightMap'): print('HAIRLAYER_EXISTS'); return
    sh=nt.nodes['mmt_shading']; uv=nt.nodes['mmt_uv'].outputs['Base UV']; src=nt.nodes['mmt_base_tex']
    def img(path,name):
        im=bpy.data.images.load(path,check_existing=True); im.colorspace_settings.name='Non-Color'; im.pack(); n=nt.nodes.new('ShaderNodeTexImage'); n.name=name; n.image=im; n.extension='EXTEND'; return n
    lm=img(os.path.join(T,'Avatar_Firefly_00_Hair_LightMap.png'),'V12 HairLightMap'); nt.links.new(uv,lm.inputs['Vector'])
    sep=nt.nodes.new('ShaderNodeSeparateColor'); sep.name='V12 HairLightMap Split'; nt.links.new(lm.outputs['Color'],sep.inputs[0])
    def mr(name,src,lo,hi):
        n=nt.nodes.new('ShaderNodeMapRange'); n.name=name; n.clamp=True; n.inputs['From Min'].default_value=0; n.inputs['From Max'].default_value=hi; n.inputs['To Min'].default_value=lo; n.inputs['To Max'].default_value=1.0; nt.links.new(src,n.inputs['Value']); return n
    mrR=mr('V12 HairLM R AO',sep.outputs['Red'],.93,1.0); mrG=mr('V12 HairLM G Detail',sep.outputs['Green'],.93,.596)
    mul=nt.nodes.new('ShaderNodeMath'); mul.name='V12 HairAO×G'; mul.operation='MULTIPLY'; nt.links.new(mrR.outputs['Result'],mul.inputs[0]); nt.links.new(mrG.outputs['Result'],mul.inputs[1])
    aoMix=nt.nodes.new('ShaderNodeMixRGB'); aoMix.name='V12 Hair Base × AO/G'; aoMix.blend_type='MULTIPLY'; aoMix.inputs['Fac'].default_value=1.0; nt.links.new(src.outputs['Color'],aoMix.inputs['Color1']); nt.links.new(mul.outputs[0],aoMix.inputs['Color2'])
    bc=nt.nodes.new('ShaderNodeMath'); bc.name='V12 Ramp U from HL B'; bc.operation='MULTIPLY_ADD'; bc.inputs[1].default_value=.40; bc.inputs[2].default_value=.55; nt.links.new(sep.outputs['Blue'],bc.inputs[0])
    comb=nt.nodes.new('ShaderNodeCombineXYZ'); comb.name='V12 Hair Ramp UV'; nt.links.new(bc.outputs[0],comb.inputs['X']); comb.inputs['Y'].default_value=.5
    rw=img(os.path.join(T,'Avatar_Firefly_00_Hair_Warm_Ramp.png'),'V12 Hair Warm Ramp'); rc=img(os.path.join(T,'Avatar_Firefly_00_Hair_Cool_Ramp.png'),'V12 Hair Cool Ramp'); nt.links.new(comb.outputs[0],rw.inputs['Vector']); nt.links.new(comb.outputs[0],rc.inputs['Vector'])
    rmix=nt.nodes.new('ShaderNodeMixRGB'); rmix.name='V12 Hair Ramp Warm↔Cool'; rmix.inputs['Fac'].default_value=.55; nt.links.new(rw.outputs['Color'],rmix.inputs['Color1']); nt.links.new(rc.outputs['Color'],rmix.inputs['Color2'])
    mm=nt.nodes.new('ShaderNodeMath'); mm.name='V12 Hair Highlight Mask'; mm.operation='MULTIPLY'; nt.links.new(sep.outputs['Blue'],mm.inputs[0]); mm.inputs[1].default_value=.9
    mix=nt.nodes.new('ShaderNodeMixRGB'); mix.name='V12 Hair Base + official Highlight'; mix.blend_type='MIX'; nt.links.new(mm.outputs[0],mix.inputs['Fac']); nt.links.new(aoMix.outputs['Color'],mix.inputs['Color1']); nt.links.new(rmix.outputs['Color'],mix.inputs['Color2']); nt.links.new(mix.outputs['Color'],sh.inputs['Base Color']); print('HAIRLAYER_ADDED')
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,fn)); mm.register(); sc=bpy.context.scene
    add_hair_layer(bpy.data.materials['头发'].node_tree)
    g=next(n for n in bpy.data.materials['皮肤'].node_tree.nodes if n.type=='GROUP' and n.node_tree and n.node_tree.name=='MikuMikuToon_Shading'); g.inputs['Contrast'].default_value=.20; g.inputs['Shadow SSS'].default_value=.08; g.inputs['Brightness'].default_value=1.0; print('SKIN_SOFTENED',fn)
    sun=bpy.data.objects['FF_KeySun']; sun.data.energy=2.7; print('KEYENERGY',sun.data.energy,tuple(sun.data.color))
    try: ms._write_light(sc)
    except Exception as e: print('WL_ERR',e)
    sc.render.use_stamp=False; bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,fn),compress=True); print('V12_SAVED',fn)
print('DONE')