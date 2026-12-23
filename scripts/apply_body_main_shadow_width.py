"""Drive the body main-light shadow edge width with FF_CTRL Body Main Shadow Half Width (SDF is not affected)."""
import bpy
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
PROP='FF_CTRL Body Main Shadow Half Width'
DESC='Body MainLight shadow edge half width (default 0.1; lower=harder, 0=binary). Does not affect face SDF.'
def add_v(drv,hub):
    v=drv.variables.get('v')
    if v is None: v=drv.variables.new(); v.name='v'
    v.type='SINGLE_PROP'; t=v.targets[0]; t.id_type='OBJECT'; t.id=hub; t.data_path='["'+PROP+'"]'
for fn in FILES:
    bpy.ops.wm.open_mainfile(filepath=str(ROOT/fn)); hub=bpy.data.objects['FF_PARAM_HUB']
    if PROP not in hub.keys(): hub[PROP]=0.1
    hub.id_properties_ui(PROP).update(description=DESC,min=0.0,max=0.5,soft_min=0.0,soft_max=0.25)
    g=bpy.data.node_groups['FF_GAO_BodyMainLightShadow']
    for nm,expr in [('FF_GAO 1-G-soft','1.0 - v'),('FF_GAO 1-G+soft','1.0 + v')]:
        sock=g.nodes[nm].inputs[0]
        try: sock.driver_remove('default_value')
        except Exception: pass
        fc=sock.driver_add('default_value'); drv=fc.driver; drv.type='SCRIPTED'; add_v(drv,hub); drv.expression=expr
    hub.update_tag(); bpy.context.scene.update_tag(); bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT/fn),compress=True)
    print('BODY_MAIN_SHADOW_HALF_WIDTH',fn,float(hub[PROP]))
