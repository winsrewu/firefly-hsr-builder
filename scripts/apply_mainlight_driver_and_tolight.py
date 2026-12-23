import bpy,os,math
from mathutils import Vector
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
for fn in ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend']:
    bpy.ops.wm.open_mainfile(filepath=os.path.join(B,fn)); sc=bpy.context.scene; w=sc.world; sun=bpy.data.objects['FF_KeySun']
    # 2026-12-22 sign fix: world.mmt_live_light = +500 * (sin rz sin rx, -cos rz sin rx, cos rx) = - old vector (direction light comes from / to-light)
    if not (w.animation_data and w.animation_data.drivers):
        for i,ex in enumerate(['500*sin(rz)*sin(rx)','-500*cos(rz)*sin(rx)','500*cos(rx)']):
            fc=w.driver_add('[\"mmt_live_light\"]',i); d=fc.driver; d.type='SCRIPTED'; d.expression=ex
            for nm,ix in [('rx',0),('rz',2)]:
                v=d.variables.new(); v.name=nm; v.type='SINGLE_PROP'; v.targets[0].id=sun; v.targets[0].data_path='rotation_euler[%d]'%ix
    print('DRIVER_OK',fn,len(w.animation_data.drivers))
    nt=bpy.data.materials['脸'].node_tree
    if 'V32 Key ToLight' not in nt.nodes:
        a=nt.nodes['V19 Live Light']; vm=nt.nodes.new('ShaderNodeVectorMath'); vm.name='V32 Key ToLight'; vm.label='V32 / Key ToLight = -mmt_live_light'; vm.operation='MULTIPLY'; vm.inputs[1].default_value=(-1,-1,-1); nt.links.new(a.outputs['Vector'],vm.inputs[0]); vm['ff_note']='Vector to light (surface to light) from FF_KeySun driver: -mmt_live_light. Used for face side selection and angle threshold.'
        for l in list(nt.links):
            if l.from_node==a and l.to_node!=vm and l.from_socket.name=='Vector':
                to=l.to_socket; nt.links.remove(l); nt.links.new(vm.outputs['Vector'],to)
        fr=nt.nodes['FF_01_FRAME']; vm.parent=fr; vm.location=(max(n.location.x for n in nt.nodes if n.parent==fr and n!=vm)+280, -80); a.label='MMT live light (world, -to_light)'
        print('VTOLIGHT_ADDED',fn)
    sc['ff_v32']='World mmt_live_light driven by FF_KeySun: -500*sun(+Z). Face V32 Key ToLight negates vector so face side select & SDF threshold use true to_light from main sun; changing FF_KeySun rotation now auto-updates.'
    bpy.ops.wm.save_as_mainfile(filepath=os.path.join(B,fn),compress=True); print('SAVED_V32',fn)
print('DONE')