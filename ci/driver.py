import bpy,gpu,time
print("initializing backend",flush=True)
gpu.init()
print("DEVICE",gpu.platform.renderer_get(),gpu.platform.backend_type_get(),flush=True)
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
s.render.resolution_percentage=5
s.eevee.taa_render_samples=1
for i in range(2):
    t=time.perf_counter()
    print(bpy.ops.render.render(),time.perf_counter()-t,flush=True)
