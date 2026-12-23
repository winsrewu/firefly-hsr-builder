"""Drive FF_CTRL Head Forward from the rendered head bone (頭), including parent/armature transforms."""
import bpy, os
from pathlib import Path
from mathutils import Vector
ROOT=Path(__file__).resolve().parents[1]
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
PROP='FF_CTRL Head Forward'; BONE='頭'; ARMATURE='Firefly_Rig'
for fn in FILES:
    p=ROOT/fn; bpy.ops.wm.open_mainfile(filepath=str(p)); arm=bpy.data.objects[ARMATURE]; hub=bpy.data.objects['FF_PARAM_HUB']
    pb=arm.pose.bones[BONE]; lf=pb.matrix.to_3x3().inverted() @ Vector((0.0,-1.0,0.0))
    for i in range(3):
        if hub.animation_data:
            for fc in list(hub.animation_data.drivers):
                if fc.data_path=='["FF_CTRL Head Forward"]' and fc.array_index==i: hub.animation_data.drivers.remove(fc)
        fc=hub.driver_add('["FF_CTRL Head Forward"]',i); d=fc.driver; d.type='SCRIPTED'
        terms=[]; expr=''
        for c in range(3):
            if abs(lf[c])<1e-12: continue
            # String paths index posebone.matrix transposed relative to Python: matrix[col][row]
            nm='m%d%d'%(i,c); v=d.variables.new(); v.name=nm; v.type='SINGLE_PROP'; v.targets[0].id=arm; v.targets[0].data_path='pose.bones["'+BONE+'"].matrix[%d][%d]'%(c,i)
            terms.append('%s*(%.9g)'%(nm,lf[c]))
        d.expression=' + '.join(terms) if terms else '0.0'
        assert d.is_valid,(fn,i,d.expression)
    hub.id_properties_ui(PROP).update(description='Auto-driven from the 頭 bone (world-space forward); follows head/neck/root animation. Read-only.')
    bpy.context.scene.update_tag(); bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True)
    print('HEAD_FORWARD_BONE_DRIVER',fn,list(hub[PROP]))
