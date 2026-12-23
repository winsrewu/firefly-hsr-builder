"""Make clothing/body-accessory materials respond to FF_KeySun.data.energy, preserving baseline at 2.7 (skin/hair/eyes already driven)."""
import bpy, os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
def add_driver(nt,path,expr,base):
    old=[fc for fc in (nt.animation_data.drivers if nt.animation_data else []) if fc.data_path==path]
    for fc in old: nt.animation_data.drivers.remove(fc)
    fc=nt.driver_add(path); d=fc.driver; d.type='SCRIPTED'; d.expression=expr
    v=d.variables.new(); v.name='e'; v.type='SINGLE_PROP'; v.targets[0].id=bpy.data.objects['FF_KeySun']; v.targets[0].data_path='data.energy'
    print(' CLOTHES_DRIVER',nt.name,path,expr,'base',base)
for fn in FILES:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(ROOT,fn)); sc=bpy.context.scene; n=0
    for m in bpy.data.materials:
        nt=m.node_tree
        if nt is None or nt.nodes.get('mmt_shading') is None or nt.nodes.get('FF_GAO BodyMainLightShadow') is None: continue
        # skin has its own energy driver from apply_neck_target_and_driver; leave it alone
        pathbase='nodes["mmt_shading"].inputs['
        if any(pathbase in fc.data_path for fc in (nt.animation_data.drivers if nt.animation_data else [])): continue
        bi=next(i for i,s2 in enumerate(nt.nodes['mmt_shading'].inputs) if s2.name=='Brightness')
        base=float(nt.nodes['mmt_shading'].inputs[bi].default_value)
        add_driver(nt,'nodes["mmt_shading"].inputs['+str(bi)+'].default_value','%.8g * e / 2.7'%base,base); n+=1
    sc['ff_main_light_strength']=str(sc.get('ff_main_light_strength',''))+'; garment mmt_shading.Brightness=b*e/2.7 for %d mats'%n
    print('CLOTHES_ENERGY_DRIVEN',fn,n)
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(ROOT,fn),compress=True)
