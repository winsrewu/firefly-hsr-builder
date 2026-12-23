""" stage: add the official Firefly EyeShadow submesh (asset-tree Face_1) via a mask view layer + compositor multiply.

Input is produced by bootstrap_eyeshadow_from_pmx from the required user PMX snapshot (semantic 眼睛1 islands); no source mesh is stored in the repo.
Run inside Blender:  ... --python scripts/apply_eyeshadow.py -- --eye-obj <obj> --eye-scale 1.0
"""
import bpy, os, sys, types, json
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]; sys.path.insert(0,str(ROOT/'scripts'))
from firefly_source import cmd_eyeshadow
FILES=['Firefly_HSR_Lookdev.blend','Firefly_HSR_Toon.blend','Firefly_HSR_Physics.blend','Firefly_HSR_Tune.blend']
SCALE=1.0272

def argv():
    return sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []

def main():
    args=argv(); tree=None; objarg=None
    if '--asset-tree' in args: tree=Path(args[args.index('--asset-tree')+1]).resolve()
    if '--eye-obj' in args: objarg=Path(args[args.index('--eye-obj')+1]).resolve()
    if tree is not None:
        objfile=ROOT/'tmp'/'eyeshadow_from_asset_tree.obj'; objfile.parent.mkdir(exist_ok=True)
        cmd_eyeshadow(types.SimpleNamespace(asset_tree=str(tree),out=str(objfile),metadata=None))
        jpath=tree/'Material'/'Firefly_00_Mat_Face.json'; md=json.loads(jpath.read_text(encoding='utf-8'))
        ec=md['m_SavedProperties']['m_Colors']['_EyeShadowColor']; color=(ec['r'],ec['g'],ec['b'],ec.get('a',1.0))
    elif objarg is not None:
        objfile=objarg; color=(0.375,0.389,0.443,1.0) # current EyeShadow default (linear RGB)
    else:
        raise SystemExit('apply_eyeshadow requires --asset-tree <dir> or --eye-obj <obj>')
    eye_meta=json.loads(Path(objfile).with_suffix('.json').read_text(encoding='utf-8')) if objarg is not None and Path(objfile).with_suffix('.json').is_file() else None
    scale=float(args[args.index('--eye-scale')+1]) if '--eye-scale' in args else (SCALE if tree is not None else 1.0)
    for fn in FILES:
        p=ROOT/fn; bpy.ops.wm.open_mainfile(filepath=str(p)); sc=bpy.context.scene; rig=bpy.data.objects['Firefly_Rig']; ob=bpy.data.objects['Firefly_Mesh']; cg=sc.compositing_node_group
        if cg is None: raise RuntimeError('no compositor: '+fn)
        # idempotent cleanup of prior EyeShadow layer
        old=bpy.data.objects.get('FF_EyeShadow')
        if old is not None:
            oldmesh=old.data; bpy.data.objects.remove(old,do_unlink=True)
        vl=sc.view_layers.get('FF_EyeShadowMask')
        if vl is not None: sc.view_layers.remove(vl)
        for nn in [n for n in cg.nodes if n.name.startswith('FF EyeShadow · ')]:
            cg.nodes.remove(nn)
        # import the extracted submesh and align it from the official asset-tree coordinates to 
        bpy.ops.wm.obj_import(filepath=str(objfile)); o=bpy.context.selected_objects[0]; o.name='FF_EyeShadow'; o.data.name='FF_EyeShadow_Mesh'
        o.scale*=scale; bpy.context.view_layer.update(); bpy.context.view_layer.objects.active=o; o.select_set(True); bpy.ops.object.transform_apply(location=False,rotation=True,scale=True)
        # Restore the source PMX facial shape keys (OBJ cannot carry shape-key data) and drive their values from Firefly_Mesh.
        if eye_meta and eye_meta.get('shape_keys'):
            _keys={}
            for _kd in eye_meta['shape_keys']:
                _kb=o.shape_key_add(name=_kd['name'],from_mix=False)
                for _i,_co in enumerate(_kd['co']): _kb.data[_i].co=_co
                _kb.slider_min=_kd.get('slider_min',0.0); _kb.slider_max=_kd.get('slider_max',1.0)
                if _kd['name']!='Basis': _kb.value=_kd.get('value',0.0)
                _keys[_kd['name']]=_kb
            for _kd in eye_meta['shape_keys']:
                if _kd.get('relative_key') and _kd['relative_key'] in _keys: _keys[_kd['name']].relative_key=_keys[_kd['relative_key']]
            for _kd in eye_meta['shape_keys']:
                _nm=_kd['name']
                if _nm=='Basis': continue
                _fc=_keys[_nm].driver_add('value'); _d=_fc.driver; _d.type='SCRIPTED'; _d.expression='v'
                _v=_d.variables.new(); _v.name='v'; _v.type='SINGLE_PROP'; _v.targets[0].id_type='OBJECT'; _v.targets[0].id=ob
                _v.targets[0].data_path='data.shape_keys.key_blocks[%s].value'%json.dumps(_nm,ensure_ascii=False)
            print('EYESHADOW_SHAPEKEYS',fn,len(_keys),'drivers',len(_keys)-1)
        mcoll=bpy.data.collections.get('FF | EYE_SHADOW') or bpy.data.collections.new('FF | EYE_SHADOW')
        if mcoll.name not in sc.collection.children: sc.collection.children.link(mcoll)
        for c in list(o.users_collection): c.objects.unlink(o)
        mcoll.objects.link(o)
        o.parent=rig; o.parent_type=ob.parent_type; o.parent_bone=ob.parent_bone; o.matrix_parent_inverse=ob.matrix_parent_inverse.copy(); o.matrix_world=ob.matrix_world.copy()
        vg=o.vertex_groups.new(name='頭'); vg.add(list(range(len(o.data.vertices))),1.0,'REPLACE')
        mod=o.modifiers.new('mmd_armature','ARMATURE'); mod.object=rig; mod.use_vertex_groups=True
        mat=bpy.data.materials.get('FF_EyeShadow') or bpy.data.materials.new('FF_EyeShadow'); mat.use_nodes=True; nt=mat.node_tree; nt.nodes.clear()
        outm=nt.nodes.new('ShaderNodeOutputMaterial'); em=nt.nodes.new('ShaderNodeEmission'); em.inputs['Color'].default_value=(1,1,1,1); nt.links.new(em.outputs[0],outm.inputs['Surface']); mat.surface_render_method='DITHERED'
        # Material-only coverage AOV: unlike RenderLayer Alpha it is written only by this visible EyeShadow surface, so root-collection objects that occlude it cannot make the mask full-screen.
        aovm=nt.nodes.new('ShaderNodeOutputAOV'); aovm.name='AOV_FF_EyeShadowMask'; aovm.aov_name='FF_EyeShadowMask'; aovm.inputs['Value'].default_value=1.0
        o.data.materials.clear(); o.data.materials.append(mat)
        mv=sc.view_layers.new('FF_EyeShadowMask'); mv.use=True; bpy.context.view_layer.update()
        aov=mv.aovs.add(); aov.name='FF_EyeShadowMask'; aov.type='VALUE'
        for vl in sc.view_layers:
            for lc in vl.layer_collection.children:
                ismask=(lc.collection is mcoll)
                if vl.name=='FF_EyeShadowMask': lc.exclude=(not ismask)
                else: lc.exclude=bool(lc.exclude) or ismask
        # compositor: apply mask * official color at final image (after bg restore)
        rl=cg.nodes.new('CompositorNodeRLayers'); rl.name='FF EyeShadow · Mask Layer'; rl.label='FF EyeShadow · Mask Layer'; rl.scene=sc; rl.layer='FF_EyeShadowMask'
        go=cg.nodes['Group Output']; oldlink=go.inputs['Image'].links[0]; prev=oldlink.from_socket; cg.links.remove(oldlink)
        mx=cg.nodes.new('ShaderNodeMix'); mx.name='FF EyeShadow · multiply'; mx.label='FF EyeShadow · multiply'; mx.data_type='RGBA'; mx.blend_type='MULTIPLY'
        fac=next(i for i in mx.inputs if i.identifier=='Factor_Float'); aa=next(i for i in mx.inputs if i.identifier=='A_Color'); bb=next(i for i in mx.inputs if i.identifier=='B_Color'); oc=next(x for x in mx.outputs if x.identifier=='Result_Color')
        cg.links.new(prev,aa); cg.links.new(rl.outputs['FF_EyeShadowMask'],fac); bb.default_value=color; cg.links.new(oc,go.inputs['Image'])
        # colour is a hub control; drive the compositor multiply B_Color RGB from FF_CTRL EyeShadow Colour
        hub=bpy.data.objects.get('FF_PARAM_HUB')
        if hub is None: raise RuntimeError('FF_PARAM_HUB missing before EyeShadow colour control')
        ESHC='FF_CTRL EyeShadow Colour'
        if ESHC not in hub.keys(): hub[ESHC]=list(color)
        hub.id_properties_ui(ESHC).update(description='EyeShadow multiply colour (RGB used; default 0.375,0.389,0.443). Alpha field is ignored.',subtype='COLOR',min=0.0,max=1.0,soft_min=0.0,soft_max=1.0)
        for _ci in range(3):
            _cfc=bb.driver_add('default_value',_ci); _cd=_cfc.driver; _cd.type='SCRIPTED'; _cd.expression='v'
            _cv=_cd.variables.new(); _cv.name='v'; _cv.type='SINGLE_PROP'; _cv.targets[0].id_type='OBJECT'; _cv.targets[0].id=hub; _cv.targets[0].data_path='["FF_CTRL EyeShadow Colour"][%d]'%_ci
        sc['ff_eyeshadow']='EyeShadow submesh 50f/%dv, scale %s, visibility AOV FF_EyeShadowMask in mask view layer, compositor multiply _EyeShadowColor %s'%(len(o.data.vertices),scale,color)
        o['ff_eyeshadow_role']='PMX-native eye-shadow islands from required 眼睛1 material; independent of official source layout'; o['ff_eyeshadow_scale']=scale
        for s in (ob,): s['ff_eyeshadow_added']=1
        bpy.context.view_layer.update(); bpy.ops.wm.save_as_mainfile(filepath=str(p),compress=True); print('EYESHADOW_APPLIED',fn,'verts',len(o.data.vertices),'faces',len(o.data.polygons),'color',tuple(color))
if __name__=='__main__': main()