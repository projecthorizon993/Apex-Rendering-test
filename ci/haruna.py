"""Inspect the three Haruna cameras without executing embedded code or saving the file."""
import bpy, json, pathlib, time, statistics, os
s=bpy.context.scene
assert not bpy.data.texts and not bpy.data.libraries and not bpy.data.images
assert len(s.objects)==19382
assert sum(len(m.polygons) for m in bpy.data.meshes)==1670963
s.render.engine='BLENDER_EEVEE'
cams=sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda o:o.name)
assert len(cams)==3
results=[]
for c in cams:
    s.camera=c
    origin=c.location.copy()
    forward=c.matrix_world.to_3x3().col[2].copy()
    times=[]
    for i in range(41):
        t=time.perf_counter()
        c.location=origin-forward*(i*.08)
        s.frame_set(1+i)
        bpy.context.evaluated_depsgraph_get()
        times.append(1000*(time.perf_counter()-t))
    results.append(dict(camera=c.name,host_update_median_ms=statistics.median(times[10:])))
report=dict(build=os.getenv('AGE_VARIANT','local'),objects=len(s.objects),cameras=results)
print(json.dumps(report))
pathlib.Path('haruna-report.json').write_text(json.dumps(report,indent=2))
