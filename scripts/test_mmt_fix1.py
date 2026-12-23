import bpy,bmesh,sys,os,importlib,math
from mathutils import Vector
BASE=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); sys.path.insert(0,os.path.join(BASE,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); mm.register(); bpy.ops.wm.open_mainfile(filepath=os.path.join(BASE,'refs_v7','mmt_source_test.blend')); mm.register()
ob=bpy.data.objects['流萤3.0_mesh']; me=ob.data
mi=next(i for i,s in enumerate(ob.material_slots) if s.material and s.material.name=='裙子内侧')
bm=bmesh.new(); bm.from_mesh(me); bm.faces.ensure_lookup_table(); fs=[f for f in bm.faces if f.material_index==mi]; bmesh.ops.delete(bm,geom=fs,context='FACES'); bm.to_mesh(me); bm.free(); me.update(); print('SKIRT_LINING_REMOVED',len(fs))
for nm in ['袖子.001','袖子内侧','鞋子饰内侧']:
    m=bpy.data.materials.get(nm); m.use_backface_culling=True; print('CULLSET',nm)
sc=bpy.context.scene
ld=Vector((-.52,-.58,.63)).normalized(); sl=bpy.data.lights.new('FF_KeySun','SUN'); so=bpy.data.objects.new('FF_KeySun',sl); sc.collection.objects.link(so); so.rotation_euler=ld.to_track_quat('Z','Y').to_euler(); sl.energy=5.0; sl.angle=math.radians(8)
sc.world.use_nodes=True; sc.world.node_tree.nodes['Background'].inputs['Color'].default_value=(.03,.04,.055,1); sc.world.node_tree.nodes['Background'].inputs['Strength'].default_value=1.0
sc.view_settings.exposure=0.8
w=bpy.data.worlds.new('W2') if False else None
sc.render.engine='BLENDER_EEVEE'; sc.render.resolution_percentage=100; sc.render.image_settings.file_format='PNG'; sc.render.image_settings.color_mode='RGB'
try: sc.eevee.taa_render_samples=16
except Exception: pass
cd=bpy.data.cameras.new('C'); cam=bpy.data.objects.new('C',cd); sc.collection.objects.link(cam); sc.camera=cam; cd.type='ORTHO'
# face
cd.ortho_scale=.46; cam.location=(.34,-3,1.58); cam.rotation_euler=(Vector((.04,0,1.555))-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x=1000; sc.render.resolution_y=1000; sc.render.filepath=os.path.join(BASE,'refs_v7','mmt_fix_face.png'); bpy.ops.render.render(write_still=True)
# front
cd.ortho_scale=1.88; cam.location=(0,-4,0.825); cam.rotation_euler=(Vector((0,0,0.825))-cam.location).to_track_quat('-Z','Y').to_euler(); sc.render.resolution_x=720; sc.render.resolution_y=1000; sc.render.filepath=os.path.join(BASE,'refs_v7','mmt_fix_front.png'); bpy.ops.render.render(write_still=True)
bpy.ops.wm.save_as_mainfile(filepath=os.path.join(BASE,'refs_v7','mmt_fix.blend')); print('RENDERED')