import bpy,os
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
for fn in FILES:
 bpy.ops.wm.open_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn)); nt=bpy.data.materials['皮肤'].node_tree; sh=nt.nodes['mmt_shading']; sh.inputs['Hue'].default_value=(1.00343653,1.04571075,1.03735997,1.0)
 bi=next(i for i,s in enumerate(sh.inputs) if s.name=='Brightness'); path='nodes["mmt_shading"].inputs['+str(bi)+'].default_value'
 old=[fc for fc in (nt.animation_data.drivers if nt.animation_data else []) if fc.data_path==path]
 for fc in old: nt.animation_data.drivers.remove(fc)
 fc=nt.driver_add(path); d=fc.driver; d.type='SCRIPTED'; d.expression='e / 2.7'; v=d.variables.new(); v.name='e'; v.type='SINGLE_PROP'; v.targets[0].id=bpy.data.objects['FF_KeySun']; v.targets[0].data_path='data.energy'
 print('SKIN_SAVED',fn,'hue',tuple(round(x,4) for x in sh.inputs['Hue'].default_value[:3]),'bright',sh.inputs[bi].default_value)
 bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=os.path.join(os.path.dirname(os.path.dirname(os.path.abspath(__file__))),fn),compress=True)
