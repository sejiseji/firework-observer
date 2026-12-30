from __future__ import annotations
import math
import json
from pathlib import Path
from types import SimpleNamespace
import pyxel
from pyxel_goal_game.camera3d import Camera3D,Vec3
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.runtime.effects import build_active_particles_for_burst
from pyxel_goal_game.runtime.rust_layer import camera_values,pack_particles
from pyxel_goal_game.runtime import render
from pyxel_goal_game.screen_profiles import CLASSIC_PROFILE, IPHONE16_BALANCED_PROFILE,IPHONE16_LARGE_PROFILE

class Actual:
    Image=pyxel.Image
    frame_count=0
    def __init__(self,w,h):self.im=pyxel.Image(w,h)
    def __getattr__(self,k):return getattr(self.im,k)

bank=build_ring_orientation_bank(seed=20260623)
count=0
pixel_count=0
f=Path("validation/wasm-fixture");f.mkdir(exist_ok=True)
manifest=[]
for profile in (CLASSIC_PROFILE,IPHONE16_BALANCED_PROFILE,IPHONE16_LARGE_PROFILE):
    a,b=Actual(profile.width,profile.height),Actual(profile.width,profile.height)
    c=Camera3D.from_profile(profile)
    for k in FireworkKind:
        for seed in (1,29,137):
            p=build_active_particles_for_burst(firework_kind=k,origin=Vec3(0,18,0),seed=seed,orientation_bank=bank)
            inst=render.RuntimeRenderer(SimpleNamespace(camera=c,particles=p,simulation_frame=0))
            for frame in (1,5,12,25,45,80):
                for t in p:
                    while t.age<frame:t.step()
                inst.app.particles=[t for t in p if t.is_alive()]
                c.yaw=seed+frame*.48
                c.pitch=(-1.2,-.3,.4,1.2)[(seed+frame)%4]
                c.zoom=(.45,1.0,1.7,2.2)[(seed+2*frame)%4]
                inst.app.simulation_frame=frame
                if len(inst.app.particles)<32:continue
                render.pyxel=a;a.cls(0);inst.draw_particles_reference()
                b.cls(0)
                assert inst.rust_particles.draw(b,c,inst.app.particles,frame)
                original=bytes(a.im.data_ptr());actual=bytes(b.im.data_ptr())
                if original!=actual:
                    d=sum(x!=y for x,y in zip(original,actual,strict=True))
                    print("DIFF",profile.name,k,seed,frame,d,flush=True)
                    raise AssertionError("pixels differ")
                count+=1;pixel_count+=len(original)
                if profile is IPHONE16_BALANCED_PROFILE and seed==29 and frame in (5,25):
                    n=f"{k.name.lower()}-{frame}"
                    (f/(n+".data")).write_bytes(pack_particles(inst.app.particles).tobytes())
                    (f/(n+".camera")).write_bytes(camera_values(c).tobytes())
                    (f/(n+".pixels")).write_bytes(original)
                    manifest.append({"name":n,"width":profile.width,"height":profile.height,"frame":frame})
(f/"manifest.json").write_text(json.dumps(manifest))
print("PASS native/reference exact", count,"frames",pixel_count,"pixels; wasm fixtures",len(manifest))
