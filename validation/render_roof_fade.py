from pathlib import Path
import json
import pyxel
from render_show import create_app,ActualImage
from pyxel_goal_game.runtime import app as runtime_app,render
from pyxel_goal_game.firework_presets import FireworkKind

folder=Path("validation/roof-fade-frames");folder.mkdir(exist_ok=True)
fcount=0;rows=[]
for kind,count in ((FireworkKind.LONG_WILLOW,1),(FireworkKind.LONG_WILLOW,3)):
    apps=[create_app(kind,True),create_app(kind,True)]
    w,h=apps[0].profile.width,apps[0].profile.height
    ads=[ActualImage(w,h),ActualImage(w,h)]
    apps[0].renderer.city_fade_band=lambda:None
    band=apps[1].renderer.city_fade_band()
    for a,ad in zip(apps,ads):
        runtime_app.pyxel=render.pyxel=ad
        if count==1:a.launch()
        else:a.schedule_salvo(count)
    flight=min(s.launch_frame+s.flight_frames for s in apps[0].shells)
    m=pyxel.Image(w*2,h)
    peaks=[];most_diff=0;peak_image_age=None
    for frame in range(flight+193):
        for i,(a,ad) in enumerate(zip(apps,ads)):
            ad.frame_count=frame;render.pyxel=runtime_app.pyxel=ad
            a.camera.yaw=a.camera.target_yaw=.15+max(0,frame-flight)*.004
            a.camera.pitch=a.camera.target_pitch=.14
            a.camera.zoom=a.camera.target_zoom=1.46
            a.update()
            if frame>=flight-22 and frame%2==0:
                a.draw();m.blt(i*w,0,ad.image,0,0,w,h)
        if frame>=flight-22 and frame%2==0:
            m.save(str(folder/f"frame-{fcount:04d}.png"),2);fcount+=1
            age=frame-flight
            left=bytes(ads[0].image.data_ptr());right=bytes(ads[1].image.data_ptr())
            diff=sum(x!=y for x,y in zip(left,right))
            if diff>most_diff and age>55:
                most_diff=diff;peak_image_age=age
                m.save(f"validation/roof-fade-{count}-before-after.png",2)
            if age in (70,71,95,96,120,121):
                m.save(f"validation/roof-fade-{count}-age{age:03d}.png",2)
        if frame==flight+75 or frame==flight+110:
            peaks.append({"frame":frame,"total":len(apps[1].particles),
                          "below_fade_cut":sum(p.position.y<=band.cut for p in apps[1].particles)})
    rows.append({"count":count,"roof_clearance":band.cut,"fade_start":band.start,
                 "largest_visual_difference_age":peak_image_age,"differing_pixels":most_diff,
                 "sampled_falling_states":peaks})
    print(rows[-1],flush=True)
Path("validation/roof-fade-replay.json").write_text(json.dumps({"frames":fcount,"scenes":rows},indent=2))
print("FRAMES",fcount)
