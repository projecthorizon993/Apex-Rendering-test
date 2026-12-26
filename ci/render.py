"""Timed EEVEE stills on the CI graphics backend. No blend writes."""
import bpy, gpu, time, json, os, statistics
from pathlib import Path
from mathutils import Vector
import numpy as np
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
gpu.init()
driver=[gpu.platform.backend_type_get(),gpu.platform.renderer_get()]
print('CI_DEVICE',driver,flush=True)
assert 'llvmpipe' in driver[1].lower(),driver
s.render.resolution_x=320
s.render.resolution_y=180
s.render.resolution_percentage=100
s.render.image_settings.file_format='PNG'
s.eevee.taa_render_samples=1
s.render.use_persistent_data=True
s.render.use_file_extension=True
night=Path(bpy.data.filepath).name.startswith('akina')
label=os.environ['AGE_CASE']
out=Path(os.environ['AGE_REPORT'])
cams=[s.camera] if night else sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda o:o.name)
rows=[]
for n,cam in enumerate(cams):
    s.camera=cam
    pos=cam.location.copy()
    times=[]
    for j in range(4):
        if not night: cam.location=pos-cam.matrix_world.to_3x3().col[2]*(j*.08)
        s.frame_set((1801 if night else 1)+j)
        t=time.perf_counter()
        assert bpy.ops.render.render()=={'FINISHED'}
        times.append(time.perf_counter()-t)
        print('FRAME',label,cam.name,j,times[-1],flush=True)
    path=out/(label+'-'+str(n)+'.png')
    bpy.data.images['Render Result'].save_render(str(path),scene=s)
    image=bpy.data.images.load(str(path),check_existing=False)
    pix=np.empty(len(image.pixels),dtype=np.float32)
    image.pixels.foreach_get(pix)
    rgb=pix.reshape(-1,4)[:,:3]
    assert tuple(image.size)==(320,180) and np.isfinite(rgb).all() and rgb.std()>1e-5
    rows.append(dict(camera=cam.name,backend=driver,warmup=times[0],seconds=times[1:],
        median_seconds=statistics.median(times[1:]),mean_rgb=float(rgb.mean())))
    bpy.data.images.remove(image)
    cam.location=pos
(out/(label+'.json')).write_text(json.dumps(rows,indent=2))
