"""Turn off Face SDF toon shading and object-cast shadows on eye-area materials.

Hair and the rest of the character must not darken 眼睛 / 眼白 / 眉毛 / 表情
through a cast shadow. These materials also use their own brightness control
instead of Face SDF toon shading. This stage removes the previous eyelash
raycast tint, removes the eye Face SDF texture path, and zeros the specular
branch of FF_Toon_Shading that reads EEVEE shadow maps.
"""
import bpy
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
FILES = ['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend',
         'Firefly_HSR_Comp_Asset.blend','Firefly_HSR_Tune.blend']
EYE = ('眼睛','眼白','眉毛','表情')
LEGACY_MOD = 'FF_EyeLashRayShadow'
LEGACY_GROUP = 'FF_EYE_LashRayShadow'
LEGACY_ATTRS = ('FF_LASH_CASTER','FF_EYE_RECEIVER','FF_LashRayShadow')
LEGACY_NODES = ('FF_GN Lash Shadow Attr','FF_GN Lash Shadow Tint')


def apply(fn):
    bpy.ops.wm.open_mainfile(filepath=str(ROOT / fn))
    sc = bpy.context.scene
    removed = {'modifiers': 0, 'attributes': 0, 'objects': 0, 'nodes': 0}
    for ob in bpy.data.objects:
        for mod in list(ob.modifiers):
            if mod.name == LEGACY_MOD or (mod.type == 'NODES' and mod.node_group and
                                          mod.node_group.name == LEGACY_GROUP):
                ob.modifiers.remove(mod)
                removed['modifiers'] += 1
    for me in bpy.data.meshes:
        for attr_name in LEGACY_ATTRS:
            attr = me.attributes.get(attr_name)
            if attr is not None:
                me.attributes.remove(attr)
                removed['attributes'] += 1
    helper = bpy.data.objects.get('FF_LashLightDirection')
    if helper is not None:
        bpy.data.objects.remove(helper, do_unlink=True)
        removed['objects'] += 1
    old_group = bpy.data.node_groups.get(LEGACY_GROUP)
    if old_group is not None:
        bpy.data.node_groups.remove(old_group)
    for name in EYE:
        m = bpy.data.materials[name]
        nt = m.node_tree
        N, L = nt.nodes, nt.links
        for node_name in LEGACY_NODES:
            nd = N.get(node_name)
            if nd is not None:
                N.remove(nd)
                removed['nodes'] += 1
        for nd in list(N):
            if nd.bl_idname == 'ShaderNodeAttribute' and nd.attribute_name == 'FF_LashRayShadow':
                N.remove(nd)
                removed['nodes'] += 1
        sh = N['mmt_shading']
        base = N['mmt_base_tex']
        # Reconnect the real base texture after removing the raycast multiply.
        for link in list(sh.inputs['Base Color'].links):
            L.remove(link)
        L.new(base.outputs['Color'], sh.inputs['Base Color'])
        # MMT_Sub_BaseColor's diffuse -> Shader to RGB -> luminance term is the
        # only part of FF_Toon_Shading that consumes EEVEE shadow attenuation.
        for link in list(sh.inputs['Specular Strength'].links):
            L.remove(link)
        sh.inputs['Specular Strength'].default_value = 0.0
        for node_name in ('FF_EYE Face SDF','FF_EYE Face SDF UV'):
            nd = N.get(node_name)
            if nd is not None:
                N.remove(nd)
                removed['nodes'] += 1
        for link in list(sh.inputs['Face SDF'].links):
            L.remove(link)
        sh.inputs['Use Face SDF'].default_value = 0.0
        m['ff_object_shadow_exempt'] = True
    for key in list(sc.keys()):
        if key == 'ff_eyelash_gn_shadow':
            del sc[key]
    sc['ff_eye_shadow_exclusion'] = (
        '眼睛/眼白/眉毛/表情: no Face SDF toon; no object cast shadow. '
        'Base Color is the material texture and Specular Strength is 0 (EEVEE shadow-fed path disabled).')
    sc['ff_eye_face_sdf_disabled'] = (
        '眼睛/眼白/眉毛/表情: Use Face SDF=0; no eye Face SDF texture nodes. '
        'Eye Region Brightness and main-light energy drive their brightness.')
    bpy.context.view_layer.update()
    bpy.ops.wm.save_as_mainfile(filepath=str(ROOT / fn), compress=True)
    print('EYE_OBJECT_SHADOW_OFF', fn, removed)


for _fn in FILES:
    apply(_fn)
