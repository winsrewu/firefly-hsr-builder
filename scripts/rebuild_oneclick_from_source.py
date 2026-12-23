import bpy,os,sys,importlib,time,traceback
B=os.path.dirname(os.path.dirname(os.path.abspath(__file__))); bpy.ops.wm.open_mainfile(filepath=os.path.join(B,'source_import.blend'))
sys.path.insert(0,os.path.join(B,'refs_v7')); mm=importlib.import_module('miku_miku_toon'); print('MMT_IMPORTED',mm); mm.register(); print('REGISTERED')
print('HASOPS',hasattr(bpy.ops,'mikumikutoon'), [x for x in dir(bpy.ops.mikumikutoon) if 'start' in x.lower()])
ob=max([o for o in bpy.context.scene.objects if o.type=='MESH'],key=lambda o:len(o.data.polygons)); bpy.ops.object.select_all(action='DESELECT'); ob.select_set(True); bpy.context.view_layer.objects.active=ob; print('TARGET',ob.name,len(ob.data.polygons))
t=time.time()
try: r=bpy.ops.mikumikutoon.start_all(); print('START_ALL',r,'secs',round(time.time()-t,1))
except Exception as e: print('START_ERR',repr(e)); traceback.print_exc()
out=os.path.join(B,'refs_v7','mmt_source_test.blend'); bpy.ops.wm.save_as_mainfile(filepath=out); print('SAVED',out,len(ob.data.polygons),len(ob.material_slots),[ (m.name,m.type) for m in ob.modifiers][:10])