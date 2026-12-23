import bpy, os, sys, math, json, traceback
from mathutils import Vector, Matrix
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0,os.path.join(BASE,'scripts'))
import ff_node_utils as U
from ff_node_utils import N, link, math as mth, vmath, smooth, clamp01, mixrgb, col3

def clean_orphans():
    for _ in range(4):
        for m in list(bpy.data.materials):
            if m.users==0: bpy.data.materials.remove(m)
        for ng in list(bpy.data.node_groups):
            if ng.users==0 and not ng.use_fake_user: bpy.data.node_groups.remove(ng)
        for me in list(bpy.data.meshes):
            if me.users==0: bpy.data.meshes.remove(me)
        for cu in list(bpy.data.curves):
            if cu.users==0: bpy.data.curves.remove(cu)
        for im in list(bpy.data.images):
            if im.users==0 and im.name not in ('Render Result','Viewer Node'): bpy.data.images.remove(im)

def contact_shadow_material():
    m=bpy.data.materials.new('FF | Comp Contact Shadow'); m.use_nodes=True; nt=m.node_tree; nt.nodes.clear()
    out=N(nt,'ShaderNodeOutputMaterial','Material Output',(560,20))
    uv=N(nt,'ShaderNodeTexCoord','UV',(-800,40)).outputs['UV']
    sep=N(nt,'ShaderNodeSeparateXYZ','UV XY',(-620,40)); link(nt,uv,sep.inputs[0])
    x=mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',sep.outputs[0],0.5,loc=(-430,120)),2.0,loc=(-250,120))
    y=mth(nt,'MULTIPLY',mth(nt,'SUBTRACT',sep.outputs[1],0.5,loc=(-430,-40)),2.0,loc=(-250,-40))
    d=vmath(nt,'LENGTH',U.combine_xyz(nt,x,y,0.0,loc=(-60,20)),loc=(120,20),name='elliptical distance')
    fall=smooth(nt,d,0.12,1.0,loc=(300,40),name='soft radial falloff')
    alpha=mth(nt,'SUBTRACT',1.0,fall,loc=(480,40)); alpha=mth(nt,'POWER',alpha,1.35,loc=(650,40),name='shadow alpha curve')
    alpha=mth(nt,'MULTIPLY',alpha,0.58,loc=(820,40),name='Contact Shadow opacity')
    em=N(nt,'ShaderNodeEmission','Black shadow',(300,240)); em.inputs['Color'].default_value=(0.0,0.0,0.0,1.0); em.inputs['Strength'].default_value=1.0
    tr=N(nt,'ShaderNodeBsdfTransparent','Transparent',(300,-180)); mx=N(nt,'ShaderNodeMixShader','Alpha over',(850,-80)); link(nt,alpha,mx.inputs[0]); link(nt,tr.outputs[0],mx.inputs[1]); link(nt,em.outputs[0],mx.inputs[2]); link(nt,mx.outputs[0],out.inputs['Surface'])
    m.surface_render_method='BLENDED'; m.use_backface_culling=False
    try: m.show_transparent_back=False
    except Exception: pass
    return m

def main():
    bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'Firefly_HSR_Toon.blend'))
    scene=bpy.context.scene
    char=bpy.data.collections.get('FF | Firefly') or bpy.data.collections.get('FF_HSR_CHARACTER')
    char.name='FF_HSR_CHARACTER'
    # remove the showcase stage completely: the comp asset only carries character + camera rig
    stage=bpy.data.collections.get('FF | Stage')
    if stage:
        for ob in list(stage.objects): bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(stage)
    for c in list(scene.collection.children):
        if c.name not in (char.name,'FF_HSR_COMP_RIG'): scene.collection.children.unlink(c)
    scene.compositing_node_group=None; scene.use_nodes=False
    clean_orphans()
    rig=bpy.data.objects['Firefly_Rig']; mesh=bpy.data.objects['Firefly_Mesh']
    # dedicated root empty: move / rotate / scale the asset by its root
    old_root=bpy.data.objects.get('FF_Character_ROOT')
    if old_root: bpy.data.objects.remove(old_root,do_unlink=True)
    root=bpy.data.objects.new('FF_Character_ROOT',None); char.objects.link(root); root.empty_display_type='PLAIN_AXES'; root.empty_display_size=0.12; root.location=(0,0,0)
    rig.parent=root; rig.matrix_parent_inverse=Matrix.Identity(4)
    root['ff_asset']='FIREFLY · HSR-inspired comp character'; root['ff_units']='meters'; root['ff_howto']='Move FF_Character_ROOT to place the whole character. Append this collection or add the file as an Asset Library.'
    # mesh is already parented to rig; make sure world transforms are unchanged
    for ob in (rig,mesh):
        print('CHAR_OBJ',ob.name,'parent',ob.parent.name if ob.parent else None,'loc',tuple(round(v,3) for v in ob.matrix_world.translation))
    # V9: parent all three rig lights to the root so the whole three-point rig travels with the character
    for ob in list(char.objects):
        if ob.type=='LIGHT':
            ob.parent=root; ob.matrix_parent_inverse=Matrix.Identity(4); print('CHAR_LIGHT_PARENTED',ob.name)
    # camera rig collection
    rc=bpy.data.collections.get('FF_HSR_COMP_RIG');
    if rc:
        for ob in list(rc.objects): bpy.data.objects.remove(ob,do_unlink=True)
        bpy.data.collections.remove(rc)
    rc=bpy.data.collections.new('FF_HSR_COMP_RIG'); scene.collection.children.link(rc)
    # iPhone-matching reference camera: 27 mm full-frame equiv (36 mm sensor), 16:9, f/8.5 full-frame equiv DOF, focus follows head bone
    target=Vector((0.0,-0.01,0.88)); dirv=Vector((0.20,-0.975,0.065)).normalized(); dist=2.70
    camd=bpy.data.cameras.new('FF_Comp_Camera_27mm'); cam=bpy.data.objects.new('FF_Comp_Camera_27mm',camd); rc.objects.link(cam); scene.camera=cam
    cam.location=target+dirv*dist; cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
    camd.lens=27.0; camd.sensor_fit='HORIZONTAL'; camd.sensor_width=36.0; camd.clip_start=0.03; camd.clip_end=100.0
    camd.dof.use_dof=True; camd.dof.aperture_fstop=8.5; camd.dof.aperture_blades=7
    cam['ff_source_film']='IMG_2358.MOV'; cam['ff_source_model']='iPhone 12 Pro Max back camera 5.1mm f/1.6'; cam['ff_focal_35mm_equiv']=27; cam['ff_lens_mm_physical']=5.1; cam['ff_aperture_physical_f']=1.6; cam['ff_fps']=59.994; cam['ff_resolution']='3840x2160'; cam['ff_color_primaries']='BT.2020'; cam['ff_transfer']='ARIB STD-B67 (BT.2100 HLG)'; cam['ff_matrix']='BT.2020 non-constant luminance'; cam['ff_exif_rotation']=180
    cam['ff_note']='27 mm focal on 36 mm sensor equals the iPhone 35mm-format field of view. f/8.5 is the 36mm-format DOF equivalent of physical 5.1 mm f/1.6 (crop 5.29x).'
    # focus empty parented to the head bone so it follows the current head pose
    focus=bpy.data.objects.new('FF_Comp_Focus_Head',None); rc.objects.link(focus); focus.empty_display_type='SPHERE'; focus.empty_display_size=0.035
    focus_target=Vector((0.0,-0.07,1.49))
    focus.parent=rig; focus.parent_type='BONE'; focus.parent_bone='頭'
    try:
        focus.matrix_world=Matrix.Translation(focus_target)
        bpy.context.view_layer.update()
        print('FOCUS_WORLD',tuple(round(v,3) for v in focus.matrix_world.translation))
    except Exception as e:
        print('FOCUS_BONE_ERR',repr(e)); focus.parent=None; focus.location=focus_target
    camd.dof.focus_object=focus
    # optional contact shadow plane, parented to root for easy move; it still lives in the comp rig collection
    bpy.ops.mesh.primitive_plane_add(size=1.0, location=(0.0,-0.015,0.003)); sh=bpy.context.object; sh.name='FF_Comp_ContactShadow';
    for c in list(sh.users_collection): c.objects.unlink(sh)
    rc.objects.link(sh); sh.scale=(0.88,0.58,1.0); sh.parent=root; sh.matrix_parent_inverse=Matrix.Identity(4); sh.location=(0.0,-0.015,0.003)
    sm=contact_shadow_material(); sh.data.materials.clear(); sh.data.materials.append(sm)
    sh['ff_role']='OPTIONAL soft contact shadow for compositing. Hide this object if your plate/platform provides its own shadow.'
    # Scene color and frame spec from exiftool_out.txt: BT.2020 primaries / BT.2100 HLG transfer / 4K UHD / 59.994 fps.
    scene.render.resolution_x=3840; scene.render.resolution_y=2160; scene.render.resolution_percentage=100
    scene.render.fps=60; scene.render.fps_base=1.0001
    scene.frame_start=1; scene.frame_end=4920
    scene.display_settings.display_device='Rec.2100-HLG'; scene.view_settings.view_transform='Standard'; scene.view_settings.look='None'; scene.view_settings.exposure=0.0; scene.view_settings.gamma=1.0
    scene.render.film_transparent=True; scene.render.image_settings.file_format='PNG'; scene.render.image_settings.color_mode='RGBA'; scene.render.image_settings.color_depth='16'; scene.render.image_settings.compression=35
    scene.render.engine='BLENDER_EEVEE'
    try: scene.eevee.taa_render_samples=96
    except Exception: pass
    scene.render.filepath='//renders_comp/FF_Firefly_HLG_'; scene.render.use_file_extension=True
    w=bpy.data.worlds.get('FF_Comp_World') or bpy.data.worlds.new('FF_Comp_World'); scene.world=w; w.use_nodes=True; w.node_tree.nodes['Background'].inputs['Color'].default_value=(0.01,0.012,0.018,1.0); w.node_tree.nodes['Background'].inputs['Strength'].default_value=0.25
    # Asset metadata
    try:
        char.asset_mark(); ad=char.asset_data; ad.description='流萤 仿星铁卡渲角色 V12（MikuMikuToon 4.3.4 主光+补光+轮廓光、参考侧向主光、自动 Face SDF、原贴图头发、骨架+网格、贴图内嵌）。Append 此集合或作为 Asset Library 拖入。'; ad.author='miHoYo / 神帝宇 (model); MikuMikuToon by BVan; V12 lookdev rig'
        for tag in ['firefly','star rail','toon','compositing','hologirl']:
            try: ad.tags.new(tag)
            except Exception: pass
    except Exception as e: print('ASSET_MARK_ERR',repr(e))
    # notes inside the file
    notes=[]
    notes += ['FIREFLY · HSR COMPOSITING ASSET  (Blender 5.1)']
    notes += ['==================================================']
    notes += ['HOW TO BRING INTO ANOTHER .BLEND']
    notes += ['  File > Append (or Link) > this .blend > Collection > FF_HSR_CHARACTER  → character only']
    notes += ['  File > Append (or Link) > this .blend > Collection > FF_HSR_COMP_RIG   → reference camera, focus, optional contact shadow']
    notes += ['  Or add this folder as an Asset Library (Preferences > File Paths > Asset Libraries) and drag FF_HSR_CHARACTER in.']
    notes += ['  All used images are packed. No scripts, add-ons or external textures are required.']
    notes += ['  Move the whole character with the empty FF_Character_ROOT.']
    notes += ['  V6: flat two-tone key shadow + low-weight ambient fill; no Blinn/Rim; 2D XZ face shadow with nose wedge.']
    notes += ['  No outline since V5: the screen-space GN outline overdrew this multi-layer PMX. Material fidelity comes first.']
    notes += ['']
    notes += ['EXIF-DRIVEN CAMERA / COLOR (from exiftool metadata)']
    notes += ['  Source: IMG_2358.MOV, iPhone 12 Pro Max back camera 5.1mm f/1.6, 35mm-equiv 27mm']
    notes += ['  3840x2160 (16:9), 59.994 fps, approx 82 s, Rotation 180 (normalize the plate in your NLE)']
    notes += ['  BT.2020 primaries / BT.2100 HLG / BT.2020 non-constant luminance YCbCr']
    notes += ['  Display Device: Rec.2100-HLG  |  View Transform: Standard  |  Look: None']
    notes += ['  This OCIO display = 1000 nit HLG, reference white 100 nit, Rec.2020 primaries (Blender 5.1 built-in config).']
    notes += ['  Camera FF_Comp_Camera_27mm: 27mm on 36mm sensor; f/8.5 is the 36mm-format DOF equivalent of 5.1mm f/1.6.']
    notes += ['  Film transparent = ON, RGBA 16-bit PNG. For SDR review switch Display Device to sRGB, View Transform Standard.']
    notes += ['']
    notes += ['SELF-EMISSION (community tutorial)']
    notes += ['  Body_Color_A_L is wired exactly as an emission-map overlay: FF_HSR_Body > Special Color A | official overlay > overlay × alpha > Emission Gain.']
    notes += ['  To tune: select body material > group node FF_HSR_Body > Emission Gain (0 = off).'].copy() if False else ['  To tune: select body material > group node FF_HSR_Body > Emission Gain (0 = off).']
    notes += ['']
    notes += ['STAGE COLLECTION IS NOT PART OF THIS ASSET; use Firefly_HSR_Toon.blend for the showcase render.']
    txt=bpy.data.texts.get('FF_COMP_README') or bpy.data.texts.new('FF_COMP_README'); txt.clear(); txt.write('\n'.join(notes))
    scene['ff_comp_source']='IMG_2358.MOV · iPhone 12 Pro Max 5.1mm f/1.6 · 35mm equiv 27mm · 3840x2160 · 59.994fps'
    scene['ff_comp_color']='BT.2020 primaries / BT.2100 HLG / BT.2020 NCL YCbCr · Rec.2100-HLG display · Standard view · None look'
    scene['ff_comp_import']='Append collections FF_HSR_CHARACTER (character) and optionally FF_HSR_COMP_RIG (camera + focus + optional contact shadow). Textures packed.'
    scene['ff_comp_camera']='FF_Comp_Camera_27mm: 27mm on 36mm sensor, DOF f/8.5 (36mm-format equivalent of iPhone f/1.6)'
    scene['ff_comp_duration']='EXIF duration 0:01:22 (~82 s). frame_end 4920 is approximate; use your plate cut for exact range.'
    # tidy selection, asset preview attempt
    bpy.ops.object.select_all(action='DESELECT'); rig.select_set(True); bpy.context.view_layer.objects.active=rig
    out=os.path.join(BASE,'Firefly_HSR_Comp_Asset.blend'); bpy.ops.wm.save_as_mainfile(filepath=out,compress=True); print('COMP_ASSET_SAVED',out,os.path.getsize(out))
    print('FPS_EFFECTIVE',scene.render.fps/scene.render.fps_base,'DISPLAY',scene.display_settings.display_device,scene.view_settings.view_transform,scene.view_settings.look)
    print('COLLECTIONS',[(c.name,len(c.objects)) for c in bpy.data.collections])
    print('PACKED_IMAGES',[(im.name,im.packed_file is not None) for im in bpy.data.images if im.source=='FILE'])

if __name__=='__main__':
    try: main()
    except Exception: traceback.print_exc(); raise