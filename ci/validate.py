"""Verify evaluated Akina scene and report host-side update cost. No GPU FPS claims."""
import bpy, time, statistics, json, pathlib, os
s=bpy.context.scene
assert bpy.app.version==(5,3,1)
assert s.render.engine=='BLENDER_EEVEE'
assert not bpy.data.libraries
images=[i for i in bpy.data.images if i.source=='FILE']
assert len(images)==56 and all(i.packed_file and min(i.size)>0 for i in images)
times=[]
for frame in range(1801,1833):
    t=time.perf_counter()
    s.frame_set(frame)
    g=bpy.context.evaluated_depsgraph_get()
    times.append((time.perf_counter()-t)*1000)
    if frame==1802:
        meshes=[o.data for o in g.objects if o.type=='MESH' and o.data]
        geometry=[len(meshes),sum(len(m.vertices) for m in meshes),sum(len(m.polygons) for m in meshes),sum(1 for i in g.object_instances)]
        assert geometry==[146,620730,670366,2817],geometry
    assert s.camera and s.camera.name=='CAM_Above_Hairpin'
result=dict(build=os.getenv('AGE_VARIANT','local'),geometry=geometry,packed=len(images),
            frames=[1802,1832],host_update_median_ms=statistics.median(times[1:]),
            cycles=bpy.app.build_options.cycles,opensubdiv=bpy.app.build_options.opensubdiv)
print(json.dumps(result))
pathlib.Path('akina-report.json').write_text(json.dumps(result,indent=2))
