import bpy, os, sys, time
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
NOTES="""FIREFLY · 仿崩铁三渲二 · V7 — MikuMikuToon 4.3.4 one-click shading
================================================================

【本版采用的现成插件】
  MikuMikuToon 4.3.4（BVan，GPL-3.0-or-later，Blender Extensions 官方扩展）。
  角色材质由该插件 One-Click Toon 重建：MikuMikuToon_Shading 节点组 + 自动烘焙 Face SDF
  (mmt_face_sdf_流萤3.0_mesh 1024×1024 Non-Color)。旧版自制 FF_HSR_Face/Body/Hair 不再使用。
  原图不再手工上色：脸/头发/衣服/表情 + mc1/mc3/toon2/toon3 球面/Toon 贴图全部来自提供的 PMX 源。

【集合】
  FF | Firefly : Firefly_Rig、Firefly_Mesh（V7 MMT 材质）、FF_KeySun（真正的主光 Sun）
  FF | Stage   : 背景、圆盘、光翼、光环、粒子、FF_Hero_Camera、合成器 Bloom

【主阴影】
  FF_KeySun 是 MikuMikuToon 的 Shadow Toon 主光：方向 TO light = (-0.52, -0.58, 0.63)。
  MMT 以 Blender 原生 EEVEE 灯光/阴影算主阴影；脸上的阴影来自自动烘焙的 Face SDF（随灯光方向变化）。
  场景里没有旧版手写的颊影/鼻影规则。材质的 MikuMikuToon_Shading 上仍可调 Brightness、Contrast、
  Shadow SSS、Rim Light Mask 等；Use Face SDF 只在脸部材质上为 1。

【V5 仍保留的修正】
  PMX 的 袖子.001 / 袖子内侧 / 鞋子饰内侧 单面标记已恢复（否则里衬会盖住肩披/宝石/白袖口）。
  已删除遮盖外裙的 裙子内侧 (1144 面)。未添加描边反壳/几何节点描边；mmt_outline 由 MMT 插件添加。

【贴图】
  头发.png / 脸.png / 衣服.png / 表情.png / mc1.png / mc3.png / toon2.png / toon3.png 以及
  mmt_face_sdf_流萤3.0_mesh 全部打包。此版未使用 Avatar_* 那套 HSR 官方 LightMap/Ramp。

【渲染】
  默认相机 FF_Hero_Camera，1440×1800，Eevee，Standard，Exposure +0.8（与 MMT 主光/阴影配套）。
  Compositor 为 FF_Compositor（FF | Soft Bloom）。MikuMikuToon 水印 stamp 已关闭，署名见此处与 README。
  如要重跑 One-Click：启用 MikuMikuToon 4.3.4 扩展，选中 Firefly_Mesh 后点 One-Click Toon。
  之后重新设置 FF_KeySun、Standard / exposure +0.8，并关闭 render→stamp（否则会盖插件水印）。

【注意】
  PMX 模型使用规则随源目录；仅用于学习/非商业展示，请勿二次配布模型。
  这是纯平涂 Toon 层：若要融入实拍，请用 RGBA 角色层独立合成，按实拍曝光/色温柔和匹配。"""
bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'stage_scene.blend'))
scene=bpy.context.scene
scene.render.use_stamp=False
scene.render.resolution_x=1440; scene.render.resolution_y=1800; scene.render.resolution_percentage=100
try: scene.eevee.taa_render_samples=96
except Exception: pass
scene.render.filepath='//renders/hero.png'
scene.frame_start=1; scene.frame_end=1; scene.frame_set(1)
# Pack every image that is used so the blend is standalone; also keep portable relative sys paths.
for im in bpy.data.images:
    if im.source=='FILE' and im.users>0 and not im.packed_file:
        im.pack(); im.filepath='//textures/'+os.path.basename(im.filepath)
        print('PACKED',im.name,im.packed_file is not None)
for im in bpy.data.images:
    if im.source=='FILE' and im.users>0:
        print('USED_IMG',im.name,bool(im.packed_file))
# in-file readme
txt=bpy.data.texts.get('FF_README') or bpy.data.texts.new('FF_README'); txt.clear(); txt.write(NOTES)
scene['ff_readme']='Text Editor → FF_README (中文说明 + 参数入口)'
scene['ff_key_light_dir']='FF_KeySun Sun: direction TO light (-0.52,-0.58,0.63); MMT Shadow Toon uses native EEVEE light'
scene['ff_render_engine']='Eevee / Standard / Exposure +0.8 / FF_Compositor Bloom / MikuMikuToon 4.3.4 (BVan)'
scene['ff_plugin']='MikuMikuToon 4.3.4 by BVan (GPL-3.0-or-later), Blender Extensions'
# remove unused leftovers safely
for ng in list(bpy.data.node_groups):
    if ng.users==0 and not ng.name.startswith('FF_'): bpy.data.node_groups.remove(ng)
for me in list(bpy.data.meshes):
    if me.users==0: bpy.data.meshes.remove(me)
for m in list(bpy.data.materials):
    if m.users==0: bpy.data.materials.remove(m)
# tidy selection
bpy.ops.object.select_all(action='DESELECT'); ob=bpy.data.objects['Firefly_Mesh']; ob.select_set(True); bpy.context.view_layer.objects.active=ob
out=os.path.join(BASE,'Firefly_HSR_Toon.blend')
bpy.ops.wm.save_as_mainfile(filepath=out, compress=True)
print('FINAL_SAVED',out,os.path.getsize(out))