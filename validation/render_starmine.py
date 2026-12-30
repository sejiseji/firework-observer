from datetime import datetime,timezone
from pathlib import Path
from statistics import median
from time import perf_counter_ns
import json
import pyxel
from render_show import create_app,ActualImage
from pyxel_goal_game.runtime import app as runtime_app,render
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime.starmine import STARMINE_REPEAT_FRAMES

fdir=Path("validation/starmine-frames");fdir.mkdir(exist_ok=True)
utc=timezone.utc
a=create_app(FireworkKind.KIKU,True)
a.starmine_mode=False;a.next_starmine_frame=0;a.newyear_burst=None;a.newyear_due_frame=None
a.seasonal_clock=lambda:datetime(2027,1,1,0,0,tzinfo=utc)
w,h=a.profile.width,a.profile.height
ad=ActualImage(w,h);runtime_app.pyxel=render.pyxel=ad
a.toggle_starmine()
counts=[];letters=[];draw=[];update=[];active_bursts=[]
fcount=0
for frame in range(STARMINE_REPEAT_FRAMES):
    ad.frame_count=frame
    a.camera.yaw=a.camera.target_yaw=.25+frame*.002
    a.camera.pitch=a.camera.target_pitch=.14
    a.camera.zoom=a.camera.target_zoom=1.38
    start=perf_counter_ns();a.update();update.append(perf_counter_ns()-start)
    n=len(a.particles);count=a.newyear_burst.particle_count if a.newyear_burst else 0
    assert n+count<=2400
    counts.append(n);letters.append(count)
    assert len(a.shells)<=22
    if frame%2==0:
        start=perf_counter_ns();a.draw();draw.append(perf_counter_ns()-start)
        ad.image.save(str(fdir/f"frame-{fcount:04d}.png"),2);fcount+=1
        if frame in (146,252,362,416,554,580):
            ad.image.save(f"validation/starmine-{frame:03d}.png",2)
assert max(letters)>0
# Verify exact boundary in live draw and update; no system clock modification.
a.seasonal_clock=lambda:datetime(2027,1,10,14,59,59,tzinfo=utc)
ad.frame_count=STARMINE_REPEAT_FRAMES;a.start_new_year()
ad.frame_count+=47
assert a.new_year_allowed()
ad.im=ad.image
ad.image.cls(0);a.renderer.draw_new_year()
assert any(ad.image.data_ptr())
a.seasonal_clock=lambda:datetime(2027,1,10,15,0,0,tzinfo=utc)
ad.image.cls(0);a.renderer.draw_new_year()
assert not any(ad.image.data_ptr())
a.update_new_year();assert a.newyear_burst is None
a.start_new_year();assert a.newyear_burst is None
# New run then OFF must cancel only not-yet-launched STAR shells.
a.starmine_mode=False;a.toggle_starmine();a.update()
assert a.shells and sum(q.show_source=="starmine" for q in a.shells)<=22
ad.frame_count+=20;a.update();air=sum(q.has_started(a.simulation_frame) for q in a.shells)
a.toggle_starmine();assert sum(q.show_source=="starmine" and not q.has_started(a.simulation_frame) for q in a.shells)==0
# Paused simulation clock must prevent forward STAR scheduling and keep pending shells.
a.toggle_starmine();a.update();a.toggle_pause()
before=(a.simulation_frame,len(a.shells),a.state.seed_base)
ad.frame_count+=90;a.update();assert before==(a.simulation_frame,len(a.shells),a.state.seed_base)
data={"frames":fcount,"peak_firework_particles":max(counts),"peak_letter_particles":max(letters),
      "max_total":max(x+y for x,y in zip(counts,letters)),"full_draw_median_ms":round(median(draw)/1e6,3),
      "full_draw_p95_ms":round(sorted(draw)[int(len(draw)*.95)]/1e6,3),"update_median_ms":round(median(update)/1e6,3),
      "JST_test_clock_only":True,"date_gate_live_draw_checked":True,"pending_stop_checked":True,
      "pause_checked":True,"airborne_on_toggle_off":air}
Path("validation/starmine-replay.json").write_text(json.dumps(data,indent=2))
print(data,flush=True)
