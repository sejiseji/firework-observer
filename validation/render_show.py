from __future__ import annotations
import json, math
from pathlib import Path
from random import Random
from dataclasses import replace
from types import SimpleNamespace
from statistics import median
from time import perf_counter_ns

import pyxel
from pyxel_goal_game.camera3d import Camera3D
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime import app as runtime_app, render
from pyxel_goal_game.runtime.app import RuntimeApp, RING_ORIENTATION_BANK_SEED,RUNTIME_RANDOM_SEED
from pyxel_goal_game.runtime.mobile_ui import MobilePanelDraft
from pyxel_goal_game.runtime.state import RuntimeShowState
from pyxel_goal_game.runtime.ufo import initial_ufo_state
from pyxel_goal_game.screen_profiles import IPHONE16_BALANCED_PROFILE
from pyxel_goal_game.ambient_box_stars import build_box_star_field
from pyxel_goal_game.wire_box import WireBox

class ActualImage:
    Image=pyxel.Image
    def __init__(self,w,h):
        self.image=pyxel.Image(w,h)
        self.frame_count=0
    def __getattr__(self,n):
        return getattr(self.image,n)

def create_app(kind,gala):
    a=RuntimeApp.__new__(RuntimeApp)
    a.profile=IPHONE16_BALANCED_PROFILE
    a.state=RuntimeShowState(profile_name=a.profile.name,selected_firework_kind=kind)
    a.camera=Camera3D.from_profile(a.profile)
    a.camera.yaw=a.camera.target_yaw=.4
    a.camera.pitch=a.camera.target_pitch=.12
    a.camera.zoom=a.camera.target_zoom=1.35
    a.box=WireBox.from_profile(a.profile)
    a.ring_orientation_bank=build_ring_orientation_bank(seed=RING_ORIENTATION_BANK_SEED,count=24)
    a._paused_frame_offset=0;a._pause_simulation_frame=0;a._pause_runtime_frame=0
    a.gala_mode=gala
    a.particles=[];a.glitter=[];a.shells=[];a.mini_bursts=[]
    a.preview_rng=Random(RUNTIME_RANDOM_SEED)
    a.last_launched_kind=kind
    a.next_persistent_salvo_frame=0;a.mobile_salvo_count_choice=1
    a.debug=False;a.mobile_panel_open=False
    a.mobile_panel_draft=MobilePanelDraft.from_state(a.state)
    a.scenery=a.load_scenery();a.star_field=build_box_star_field(a.profile)
    a.ufo_state=initial_ufo_state(enabled=a.state.toggles.ufo_enabled)
    a.handle_runtime_input=lambda a:None
    a.renderer=render.RuntimeRenderer(a)
    a.audio=SimpleNamespace(play_explosion=lambda frame:None)
    assert a.renderer.rust_particles.backend=="native"
    return a

def stats(t):
    t=sorted(t)
    return {"median_ms":round(median(t)/1e6,3),"p95_ms":round(t[int((len(t)-1)*.95)]/1e6,3),"max_ms":round(max(t)/1e6,3)}

def run():
    W,H=IPHONE16_BALANCED_PROFILE.width,IPHONE16_BALANCED_PROFILE.height
    fdir=Path("validation/show-frames");fdir.mkdir(exist_ok=True)
    output=[];fcount=0
    for kind in (FireworkKind.GRAND_SPHERE,FireworkKind.LONG_WILLOW,FireworkKind.MULTI_RING):
        apps=[create_app(kind,False),create_app(kind,True)]
        ads=[ActualImage(W,H) for _ in apps]
        montage=pyxel.Image(W*2,H)
        baseline_times=[];gala_times=[];update_ref=[];update_gala=[]
        counts=[[],[]];burst_frame=-1;captures={}
        for a,ad in zip(apps,ads,strict=True):
            runtime_app.pyxel=ad;render.pyxel=ad;a.launch()
        # Same public launch schedule; retained choices and random seed.
        assert apps[0].shells[0].burst_position==apps[1].shells[0].burst_position
        flight=apps[0].shells[0].flight_frames
        burst_frame=flight
        for frame in range(flight+132):
            for i,(a,ad) in enumerate(zip(apps,ads,strict=True)):
                ad.frame_count=frame;render.pyxel=ad;runtime_app.pyxel=ad
                a.camera.yaw=a.camera.target_yaw=.4+max(0,frame-flight)*.007
                start=perf_counter_ns();a.update();(update_ref if i==0 else update_gala).append(perf_counter_ns()-start)
                counts[i].append(len(a.particles))
                if frame>=flight-42 and (frame%2==0):
                    if i==0: a.renderer.rust_particles.backend="python"
                    start=perf_counter_ns();a.draw();(baseline_times if i==0 else gala_times).append(perf_counter_ns()-start)
                    montage.blt(i*W,0,ad.image,0,0,W,H)
            if frame>=flight-42 and frame%2==0:
                montage.save(str(fdir/f"frame-{fcount:04d}.png"),2);fcount+=1
                age=frame-flight
                if age in (20,21,40,41,65,66,86,87):
                    name=f"{kind.name.lower()}-{age:03d}"
                    montage.save(str(Path("validation")/(name+"-compare.png")),2)
                    captures[name]=[len(a.particles) for a in apps]
        row={"kind":kind.name,"flight_frames":flight,"peak_particles":[max(c) for c in counts],"captured_particles":captures,"normal_python_full_draw":stats(baseline_times),"gala_rust_full_draw":stats(gala_times),"normal_python_update":stats(update_ref),"gala_python_update":stats(update_gala)}
        output.append(row);print(row,flush=True)
    Path("validation/show-replay.json").write_text(json.dumps({"frames":fcount,"scenes":output},indent=2)+"\n")
    print("FRAMES",fcount,flush=True)

if __name__=="__main__":run()
