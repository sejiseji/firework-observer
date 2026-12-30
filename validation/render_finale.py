from pathlib import Path
from statistics import median
import json
from time import perf_counter_ns
import pyxel
from render_show import create_app, ActualImage
from pyxel_goal_game.runtime import app as runtime_app,render
from pyxel_goal_game.firework_presets import FireworkKind

apps=[create_app(FireworkKind.PEONY,gala) for gala in (False,True)]
w,h=apps[0].profile.width,apps[0].profile.height
ads=[ActualImage(w,h),ActualImage(w,h)]
for a,ad in zip(apps,ads):
    runtime_app.pyxel=render.pyxel=ad
    a.schedule_inward_pair_salvo()
    assert len(a.shells)==10
# Identify peak using the actual schedule and preserve same-camera comparisons.
count=[[],[]];times=[[],[]]
top=-1
montage=pyxel.Image(w*2,h)
for f in range(380):
    for i,(a,ad) in enumerate(zip(apps,ads)):
        ad.frame_count=f
        render.pyxel=runtime_app.pyxel=ad
        a.camera.yaw=a.camera.target_yaw=.5
        a.camera.pitch=a.camera.target_pitch=.18
        a.camera.zoom=a.camera.target_zoom=1.3
        a.update()
        assert len(a.particles)<=a.particle_limit
        count[i].append(len(a.particles))
        if i==0:a.renderer.rust_particles.backend="python"
        if f%2==0:
            t=perf_counter_ns();a.draw();times[i].append(perf_counter_ns()-t)
            montage.blt(w*i,0,ad.image,0,0,w,h)
    if f%2==0 and len(apps[1].particles)>top:
        top=len(apps[1].particles)
        montage.save("validation/finale-inward-compare.png",2)
        peak_frame=f
        peak_counts=[len(a.particles) for a in apps]
# Freeze particles even while camera rotates (the runtime's real pause logic).
a=apps[1];ad=ads[1]
ad.frame_count=381;runtime_app.pyxel=render.pyxel=ad
a.launch()
for f in range(381,520):ad.frame_count=f;a.update()
a.toggle_pause()
from dataclasses import asdict
before=[asdict(p) for p in a.particles]
a.camera.target_yaw+=.5
for f in range(520,542):ad.frame_count=f;a.update()
assert before==[asdict(p) for p in a.particles]
assert a.camera.yaw!=.5
a.toggle_pause()
for f in range(542,548):ad.frame_count=f;a.update()
assert before!=[asdict(p) for p in a.particles]
data={"peak_full_schedule":[max(x) for x in count],"peak_comparison_frame":peak_frame,"peak_comparison_counts":peak_counts,
      "full_draw_medians_ms":[round(median(x)/1e6,3) for x in times],"pause_and_camera_verified":True}
Path("validation/finale.json").write_text(json.dumps(data,indent=2))
print(data)
