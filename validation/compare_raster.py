from __future__ import annotations
import json
import math
from pathlib import Path
from statistics import median
from time import perf_counter_ns
from types import SimpleNamespace

import pyxel
from pyxel_goal_game.camera3d import Camera3D, Vec3
from pyxel_goal_game.firework_bursts import build_ring_orientation_bank
from pyxel_goal_game.firework_presets import FireworkKind
from pyxel_goal_game.runtime import render
from pyxel_goal_game.runtime.effects import build_active_particles_for_burst
from pyxel_goal_game.screen_profiles import IPHONE16_BALANCED_PROFILE

class RealImageAdapter:
    Image = pyxel.Image
    def __init__(self, image):
        self.image = image
        self.frame_count = 0
    def __getattr__(self, name):
        return getattr(self.image, name)

def stats(t):
    t=sorted(t)
    return dict(median_ms=round(median(t)/1e6,3),p95_ms=round(t[int((len(t)-1)*.95)]/1e6,3),max_ms=round(max(t)/1e6,3))

def make_particles(n, kinds):
    bank=build_ring_orientation_bank(seed=20260623)
    p=[]
    i=0
    while len(p)<n:
        kind=kinds[i%len(kinds)]
        x=(-1)**i*(i%4)*9
        origin=Vec3(x,50+(i%3)*8, x/3)
        p.extend(build_active_particles_for_burst(firework_kind=kind,origin=origin,seed=121+i,orientation_bank=bank))
        i+=1
    p=p[:n]
    for _ in range(22):
        for item in p: item.step()
    return p

def run():
    output=[]
    for kinds, label in [((FireworkKind.KIKU,FireworkKind.GRAND_SPHERE,FireworkKind.PEONY),"mixed"),
                           ((FireworkKind.LONG_WILLOW,),"long trails")]:
        for n in (192,600,1200,2400):
            camera=Camera3D.from_profile(IPHONE16_BALANCED_PROFILE)
            image1=pyxel.Image(camera.width,camera.height)
            image2=pyxel.Image(camera.width,camera.height)
            ref_ad, rust_ad=RealImageAdapter(image1),RealImageAdapter(image2)
            p=make_particles(n,kinds)
            renderer=render.RuntimeRenderer(SimpleNamespace(camera=camera,particles=p,simulation_frame=0))
            assert renderer.rust_particles.backend=='native',renderer.rust_particles.reason
            t1=[];t2=[];update=[];diffs=[];mx=0
            for i in range(64):
                camera.yaw=0.4+i*0.03
                camera.pitch=0.18+math.sin(i*0.12)*0.16
                camera.zoom=0.85+0.1*(i%5)
                renderer.app.simulation_frame=i
                for j in ((0,1) if i%4 in (0,3) else (1,0)):
                    if j==0:
                        image1.cls(0);render.pyxel=ref_ad
                        start=perf_counter_ns()
                        renderer.draw_particles_reference()
                        t1.append(perf_counter_ns()-start)
                    else:
                        image2.cls(0);render.pyxel=rust_ad
                        start=perf_counter_ns()
                        assert renderer.rust_particles.draw(rust_ad,camera,p,i),renderer.rust_particles.reason
                        t2.append(perf_counter_ns()-start)
                a,b=bytes(image1.data_ptr()),bytes(image2.data_ptr())
                d=sum(x!=y for x,y in zip(a,b,strict=True))
                if d and not mx:
                    image1.save(str(Path("validation") / f"first-diff-{label}-{n}-ref.png"))
                    image2.save(str(Path("validation") / f"first-diff-{label}-{n}-rust.png"))
                mx=max(mx,d);diffs.append(d)
            for _ in range(20):
                start=perf_counter_ns()
                for item in p:item.step()
                update.append(perf_counter_ns()-start)
            row=dict(workload=label,particles=n,comparison_frames=len(diffs),different_frames=sum(d>0 for d in diffs),max_different_pixels=mx,total_different_pixels=sum(diffs),python_draw=stats(t1),rust_draw=stats(t2),python_update=stats(update))
            print(row,flush=True);output.append(row)
    Path("validation/projection-raster-profile.json").write_text(json.dumps(output,indent=2)+"\n")

if __name__=="__main__":
    run()
