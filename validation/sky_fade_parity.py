from dataclasses import replace
from pathlib import Path
from types import SimpleNamespace
import json
import math
import pyxel
from pyxel_goal_game.camera3d import Camera3D,Vec3
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime import render
from pyxel_goal_game.runtime.effects import build_active_particles_for_burst,GlitterResidue
from pyxel_goal_game.runtime.rust_layer import pack_particles,camera_values
from pyxel_goal_game.runtime.sky_fade import SkyFadeBand,clip_above
from pyxel_goal_game.runtime.state import RuntimeShowState
from pyxel_goal_game.scenery_presets import city_scenery
from pyxel_goal_game.screen_profiles import SCREEN_PROFILES

class Actual:
    Image=pyxel.Image
    frame_count=0
    def __init__(self,w,h):self.im=pyxel.Image(w,h)
    def __getattr__(self,k):return getattr(self.im,k)

bank=build_ring_orientation_bank(seed=20260623)
fixture=Path("validation/wasm-fade-fixture");fixture.mkdir(exist_ok=True)
manifest=[];count=0;pixels=0
for profile in SCREEN_PROFILES.values():
    cam=Camera3D.from_profile(profile)
    scene=city_scenery(profile)
    a,b=Actual(profile.width,profile.height),Actual(profile.width,profile.height)
    p=list(build_active_particles_for_burst(firework_kind=FireworkKind.LONG_WILLOW,
        origin=Vec3(0,18,0),seed=14,orientation_bank=bank))
    inst=render.RuntimeRenderer(SimpleNamespace(camera=cam,particles=p,simulation_frame=0,
          profile=profile,scenery=scene,state=RuntimeShowState()))
    band=inst.city_fade_band()
    roof=scene.ordinary_roof_y;assert roof is not None
    landmark=max(p.y for p in scene.all_points);assert band.cut>roof and band.cut<landmark
    visible_counts=[sum(y>band.floor(i/100) for i in range(100))
                    for y in [band.start+1,band.start,(band.start+band.cut)/2,band.cut]]
    assert visible_counts==[100,100,50,0],visible_counts
    # Guaranteed clipping on a single crossing spanning many frames/roof heights.
    hi=Vec3(-10,band.start+40,0);low=Vec3(10,roof-100,0)
    seg=clip_above(hi,low,band.floor(.4)); assert seg is not None
    assert seg[0]==hi and seg[1].y==band.floor(.4)
    assert clip_above(low,Vec3(1,roof-40,0),band.floor(.4)) is None
    # Fully submerged geometry, including both history and accent, must produce no pixels.
    synthetic=[replace(p[i%len(p)],position=low,previous_position=low,
          life=100,max_life=100,has_trail=True,trail_until_age=90,
          trail_draw_every=1,trail_history_frames=3,
          trail_history=[low,Vec3(1,roof-50,0)],
          accent_origin=low,accent_until_age=12,accent_color=7,sky_fade_phase=i/40)
          for i in range(40)]
    inst.app.particles=synthetic
    render.pyxel=a;a.cls(0);inst.draw_particles_reference()
    b.cls(0);assert inst.rust_particles.draw(b,cam,synthetic,0,band)
    assert not any(a.im.data_ptr()) and not any(b.im.data_ptr())
    # Real high speed: 40 long trails cross plane in one update.
    cross=[replace(q,previous_position=Vec3(-10+0.5*i,hi.y,0),
              position=Vec3(-10+0.5*i,low.y,0),
              trail_history=[Vec3(-10+0.5*i,hi.y,0),Vec3(-10+0.5*i,low.y,0)],
              accent_origin=Vec3(-10+0.5*i,hi.y,0))
              for i,q in enumerate(synthetic)]
    inst.app.particles=cross
    cam.yaw=cam.pitch=0;cam.zoom=1
    render.pyxel=a;a.cls(0);inst.draw_particles_reference()
    b.cls(0);assert inst.rust_particles.draw(b,cam,cross,0,band)
    assert bytes(a.im.data_ptr())==bytes(b.im.data_ptr())
    max_sy=cam.project(Vec3(0,band.cut,0)).sy
    assert not any(bytes(b.im.data_ptr())[(max_sy+1)*profile.width:])
    # Glitter below the cutoff is also invisible.
    inst.app.glitter=[GlitterResidue(low,Vec3(0,0,0),20,20,4)]
    a.cls(0);inst.draw_glitter();assert not any(a.im.data_ptr())
    # Deterministic normal falls over 100+ frames and many rotated camera poses.
    for frame in range(1,141):
        for q in p:q.step()
        inst.app.particles=[q for q in p if q.is_alive()]
        if frame%3 or len(inst.app.particles)<32:continue
        inst.app.simulation_frame=frame
        for angle in ((.1,.1,.45),(.65,-.7,1),(-1.4,1.2,2.2)):
            cam.yaw,cam.pitch,cam.zoom=angle
            render.pyxel=a;a.cls(0);inst.draw_particles_reference()
            b.cls(0);assert inst.rust_particles.draw(b,cam,inst.app.particles,frame,band)
            orig=bytes(a.im.data_ptr());actual=bytes(b.im.data_ptr())
            assert orig==actual,(profile.name,frame,angle,sum(x!=y for x,y in zip(orig,actual)))
            count+=1;pixels+=len(orig)
            if profile.name=="iphone16_balanced" and frame in (45,75,99,117) and angle[2]==2.2:
                name=f"fade-{frame}"
                (fixture/(name+".data")).write_bytes(pack_particles(inst.app.particles).tobytes())
                (fixture/(name+".camera")).write_bytes(camera_values(cam,band).tobytes())
                (fixture/(name+".pixels")).write_bytes(orig)
                manifest.append(dict(name=name,width=profile.width,height=profile.height,frame=frame))
    print(profile.name,"ordinary roof",roof,"landmark",landmark,"cut",band.cut,"start",band.start,"visible phases",visible_counts,flush=True)
(fixture/"manifest.json").write_text(json.dumps(manifest))
print("PASS fade native/reference exact",count,"frames",pixels,"pixels; WASM fixtures",len(manifest))
