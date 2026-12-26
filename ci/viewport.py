"""Short playback checks in an actual rendered viewport on the disposable Windows VM."""
import bpy, gpu, os, time, json, statistics, traceback
from pathlib import Path
out=Path(os.environ['AGE_REPORT'])
key=os.environ['AGE_CASE']
night=key.startswith('night')
bpy.context.preferences.view.show_splash=False
def dismiss_startup():
    w=bpy.context.window_manager.windows[0]
    for state in ('PRESS','RELEASE'):
        w.event_simulate(type='ESC',value=state,x=12,y=12)
    return None
bpy.app.timers.register(dismiss_startup,first_interval=0.25)
s=bpy.context.scene
s.render.engine='BLENDER_EEVEE'
area=max((a for a in bpy.context.screen.areas if a.type=='VIEW_3D'),key=lambda a:a.width*a.height)
r=next(item for item in area.regions if item.type=='WINDOW')
v=area.spaces.active
v.overlay.show_overlays=False
v.region_3d.view_perspective='CAMERA'
v.shading.type='RENDERED'
v.shading.use_scene_world_render=True
v.shading.use_scene_lights_render=True
v.shading.use_compositor='ALWAYS'
base=1799 if night else 1
if not night:
    cams=sorted([o for o in s.objects if o.type=='CAMERA'],key=lambda o:o.name)
    origins=[c.location.copy() for c in cams]
    axes=[c.matrix_world.to_3x3().col[2].copy() for c in cams]
    def animate(scene,*_):
        i,j=divmod(max(0,scene.frame_current-1),8)
        i=min(2,i)
        if scene.camera!=cams[i]:scene.camera=cams[i]
        cams[i].location=origins[i]-axes[i]*(j*.08)
    bpy.app.handlers.frame_change_pre.append(animate)
s.frame_set(base)
stage=0
samples={}
start=time.perf_counter()
def draw():
    if bpy.context.area==area and stage==1 and bpy.context.screen.is_animation_playing:
        samples.setdefault(s.frame_current,(time.perf_counter(),s.camera.name,r.width,r.height,tuple(round(x,4) for row in s.camera.matrix_world for x in row)))
        print('DRAW',s.frame_current,flush=True)
handle=bpy.types.SpaceView3D.draw_handler_add(draw,(),'WINDOW','POST_PIXEL')
def tick():
    global start,stage
    elapsed=time.perf_counter()-start
    if stage==0 and elapsed>35:
        print('CI_VIEWPORT',gpu.platform.renderer_get(),r.width,r.height,flush=True)
        assert 'llvmpipe' in gpu.platform.renderer_get().lower()
        with bpy.context.temp_override(area=area,region=r):
            bpy.ops.screen.animation_play(sync=False)
        stage=1
        start=time.perf_counter()
    elif stage==1 and max(samples,default=0)>=base+(7 if night else 23):
        stage=2
        bpy.types.SpaceView3D.draw_handler_remove(handle,'WINDOW')
        with bpy.context.temp_override(area=area,region=r):
            bpy.ops.screen.screenshot_area(filepath=str(out/(key+'.png')))
        bpy.ops.screen.animation_cancel(restore_frame=True)
        result=[]
        for i in range(1 if night else 3):
            first=base+3+8*i
            draws=[samples[f] for f in range(first,first+5)]
            assert len({x[1:4] for x in draws})==1
            assert draws[0][1]==('CAM_Above_Hairpin' if night else cams[i].name)
            intervals=[b[0]-a[0] for a,b in zip(draws,draws[1:])]
            result.append(dict(camera=draws[0][1],size=draws[0][2:4],camera_matrix=[x[4] for x in draws],first=first,
                intervals=intervals,fps=1/statistics.mean(intervals),device=gpu.platform.renderer_get()))
        (out/(key+'.json')).write_text(json.dumps(result,indent=2))
        start=time.perf_counter()
    elif stage==2 and elapsed>5:
        bpy.ops.wm.quit_blender()
        return None
    return .05
def safe():
    try:return tick()
    except Exception:
        traceback.print_exc()
        bpy.ops.wm.quit_blender()
bpy.app.timers.register(safe,first_interval=1.0)
