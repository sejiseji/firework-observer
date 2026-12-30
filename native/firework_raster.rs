//! Batched particle-layer projection and pixel rasterizer (no dependencies).
//! Rust changes only the display; Python keeps the seeded simulation.
//
// Record: position xyz, previous xyz, accent xyz (unused if no accent),
// life, max_life, color, fade_mid, fade_dark, tip_color, trail enabled,
// trail_until, trail_strength, trail_every, sparse_step, sparse_phase,
// accent_until, accent_color, history length, stable sky-visibility phase, then history xyz triples.
const HEADER: usize = 25;
#[derive(Clone,Copy)]
struct Point { x: i64, y: i64, depth: f64 }
#[derive(Clone,Copy)]
struct Camera { c: [f64;9], w:i64, h:i64 }
impl Camera {
    fn project(self, p: &[f64]) -> Point {
        let [cy,sy,cp,sp,distance,focal,zoom,_,_] = self.c;
        let rx = p[0]*cy - p[2]*sy;
        let rz = p[0]*sy + p[2]*cy;
        let ry = p[1]*cp - rz*sp;
        let depth = (p[1]*sp + rz*cp + distance).max(1.0);
        let scale = focal / depth * zoom;
        Point { x: (self.w.div_euclid(2) as f64 + rx*scale).round_ties_even().clamp(-1.0e8,1.0e8) as i64,
                y: (self.h.div_euclid(2) as f64 - ry*scale).round_ties_even().clamp(-1.0e8,1.0e8) as i64,
                depth }
    }
    fn fade(self)->bool {self.c[8]>self.c[7]}
    fn floor(self,phase:f64)->f64 {
        if self.fade() {self.c[7] + phase.clamp(0.0,1.0)*(self.c[8]-self.c[7])}
        else {-1.0e308}
    }
    fn shade(self,color:u8,y:f64,mid:u8,dark:u8)->u8 {
        if !self.fade() {return color;}
        let amount=(y-self.c[7])/(self.c[8]-self.c[7]);
        if amount<0.28 {dark} else if amount<0.62 && color!=dark {mid} else {color}
    }
    fn world_line(self,buf:&mut [u8],a:&[f64],b:&[f64],floor:f64,color:u8,mid:u8,dark:u8) {
        let mut u=[a[0],a[1],a[2]];
        let mut v=[b[0],b[1],b[2]];
        if u[1]<=floor && v[1]<=floor {return;}
        if u[1]<floor {
            let t=(floor-u[1])/(v[1]-u[1]);
            u=[u[0]+(v[0]-u[0])*t,floor,u[2]+(v[2]-u[2])*t];
        } else if v[1]<floor {
            let t=(floor-v[1])/(u[1]-v[1]);
            v=[v[0]+(u[0]-v[0])*t,floor,v[2]+(u[2]-v[2])*t];
        }
        self.line(buf,self.project(&u),self.project(&v),self.shade(color,u[1].min(v[1]),mid,dark));
    }
    fn pixel(self, buf:&mut [u8], x:i64,y:i64,color:u8) {
        if (0..self.w).contains(&x) && (0..self.h).contains(&y) {
            buf[(y*self.w+x) as usize] = color;
        }
    }
    fn line(self, buf:&mut [u8], mut a:Point,mut b:Point,color:u8) {
        // Pyxel draws along the major axis, with symmetric endpoint reversal.
        // Integer half ties are rounded toward the endpoint's minor-axis sign.
        let steep = (b.y-a.y).abs() > (b.x-a.x).abs();
        if steep { std::mem::swap(&mut a.x,&mut a.y); std::mem::swap(&mut b.x,&mut b.y); }
        if a.x>b.x {std::mem::swap(&mut a,&mut b);}
        let dx=b.x-a.x; let dy=b.y-a.y;
        if dx==0 {
            let (x,y) = if steep {(a.y,a.x)} else {(a.x,a.y)};
            self.pixel(buf,x,y,color); return
        }
        let lo = a.x.max(0);
        let hi = b.x.min(if steep { self.h-1 } else {self.w-1});
        for x in lo..=hi {
            let y = a.y + dy.signum()*(((x-a.x)*dy.abs()+dx/2)/dx);
            let (px,py)=if steep {(y,x)} else {(x,y)};
            self.pixel(buf,px,py,color);
        }
    }
}
fn draw_color(r:&[f64])->u8 {
    let ratio=r[9]/r[10];
    (if ratio>0.55 {r[11]} else if ratio>0.25 {r[12]} else {r[13]}) as u8
}
fn render(camera:Camera, frame:i32, data:&[f64], out:&mut [u8])->bool {
    let mut offsets=Vec::new();
    let mut offset=0;
    while offset<data.len() {
        if data.len()-offset<HEADER {return false;}
        let r=&data[offset..offset+HEADER];
        if r.iter().any(|v| !v.is_finite()) || r[10]<=0.0 || r[18]<1.0 ||
          [11,12,13,14].iter().any(|i| !(1.0..=15.0).contains(&r[*i])) {return false;}
        let n=r[23] as usize;
        if n>1024 || r[23] != n as f64 || data.len()-offset-HEADER<n*3 {return false;}
        if r[21]>0.0 && !(1.0..=15.0).contains(&r[22]) {return false;}
        if data[offset+HEADER..offset+HEADER+n*3].iter().any(|v| !v.is_finite()) {return false;}
        offsets.push((offset,camera.project(&r[..3])));
        offset += HEADER+n*3;
    }
    offsets.sort_by(|a,b| b.1.depth.total_cmp(&a.1.depth));
    out.fill(0);
    for (offset,current) in offsets {
        let r=&data[offset..offset+HEADER];
        let age=r[10]-r[9];
        let color=draw_color(r); let floor=camera.floor(r[24]);
        let mid=r[12] as u8; let dark=r[13] as u8;
        if r[21]>0.0 && age<r[21] {
            let accent=if age<(r[21] as i64/2) as f64 {r[22]} else {r[12]};
            if camera.fade() {
                camera.world_line(out,&r[6..9],&r[..3],floor,accent as u8,mid,dark);
            } else {camera.line(out,camera.project(&r[6..9]),current,accent as u8);}
        }
        if r[15]!=0.0 && age<r[16] && frame.rem_euclid(r[18] as i32)==0 {
            let n=r[23] as usize;
            if n>=2 {
                let count=n-1;
                let cutoff=(count as f64*0.45) as usize;
                let step=(r[19] as usize).max(1);
                let phase=r[20] as usize;
                let hist=&data[offset+HEADER..offset+HEADER+n*3];
                let fading = camera.fade() && hist.chunks_exact(3).any(|p|p[1]<camera.c[8]);
                let points:Vec<Point>=if fading {Vec::new()} else {hist.chunks_exact(3).map(|p|camera.project(p)).collect()};
                for idx in 0..count {
                    if idx<cutoff && (idx+phase)%step!=0 {continue;}
                    let c=if count<=1 {color} else {
                        let ratio=idx as f64/(count-1) as f64;
                        if ratio<0.33 {r[13] as u8} else if ratio<0.72 {r[12] as u8} else {color}
                    };
                    if fading {
                        camera.world_line(out,&hist[idx*3..idx*3+3],&hist[(idx+1)*3..(idx+2)*3],floor,c,mid,dark);
                    } else {camera.line(out,points[idx],points[idx+1],c);}
                }
            }
            if camera.fade() {
                camera.world_line(out,&r[3..6],&r[..3],floor,color,mid,dark);
            } else {camera.line(out,camera.project(&r[3..6]),current,color);}
            if r[17]>=2.0 && r[1]>floor {
                camera.pixel(out,current.x,current.y,camera.shade(r[14] as u8,r[1],mid,dark));
            }
        } else if r[1]>floor {camera.pixel(out,current.x,current.y,camera.shade(color,r[1],mid,dark));}
    }
    true
}
#[no_mangle]
pub extern "C" fn fw_abi_version()->u32 { 2 }
/// C ABI used by ctypes on desktop and JS (WASM). Pointers refer to live caller buffers.
#[no_mangle]
pub unsafe extern "C" fn fw_raster(w:i32,h:i32,frame:i32,cam:*const f64,
 data:*const f64,len:usize,out:*mut u8,out_len:usize)->i32 {
    if w<1 || h<1 || w>4096 || h>4096 || out_len!=w as usize*h as usize ||
       len>10_000_000 || cam.is_null() || out.is_null() || (len>0 && data.is_null()) {return 0;}
    let c: [f64;9]=std::slice::from_raw_parts(cam,9).try_into().unwrap();
    if c.iter().any(|v| !v.is_finite()) || c[4]<=0.0 || c[5]<=0.0 || c[6]<=0.0 {return 0;}
    let d=if len==0 {&[]} else {std::slice::from_raw_parts(data,len)};
    let buf=std::slice::from_raw_parts_mut(out,out_len);
    render(Camera{c,w:w as i64,h:h as i64},frame,d,buf) as i32
}
/// Allocate typed storage for WASM interop. JS owns the allocation until it calls free.
#[no_mangle]
pub extern "C" fn fw_alloc_f64(n:usize)->*mut f64 {
    if n==0 || n>10_000_000 {return std::ptr::null_mut();}
    Box::into_raw(vec![0.0;n].into_boxed_slice()) as *mut f64
}
#[no_mangle]
pub unsafe extern "C" fn fw_free_f64(p:*mut f64,n:usize) {
    if !p.is_null() {drop(Box::from_raw(std::ptr::slice_from_raw_parts_mut(p,n)));}
}
#[no_mangle]
pub extern "C" fn fw_alloc_u8(n:usize)->*mut u8 {
    if n==0 || n>16_777_216 {return std::ptr::null_mut();}
    Box::into_raw(vec![0u8;n].into_boxed_slice()) as *mut u8
}
#[no_mangle]
pub unsafe extern "C" fn fw_free_u8(p:*mut u8,n:usize) {
    if !p.is_null() {drop(Box::from_raw(std::ptr::slice_from_raw_parts_mut(p,n)));}
}
#[cfg(test)]
mod tests {
    use super::*;
    #[test]fn diagonal_symmetry() {
        let cam=Camera{w:5,h:5,c:[1.,0.,1.,0.,1.,1.,1.,-1e9,-1e9]};
        let a=Point{x:0,y:3,depth:1.};
        let b=Point{x:4,y:1,depth:1.};
        let mut p=vec![0;25];let mut q=p.clone();
        cam.line(&mut p,a,b,7);cam.line(&mut q,b,a,7);
        assert_eq!(p,q); assert_eq!(p[11],7);assert_eq!(p[7],0);assert_eq!(p[8],7);
    }
    #[test]fn clipping() {
        let cam=Camera{w:5,h:5,c:[1.,0.,1.,0.,1.,1.,1.,-1e9,-1e9]};
        let mut q=vec![0;25];
        cam.line(&mut q,Point{x:-500000,y:2,depth:1.},Point{x:500000,y:2,depth:1.},7);
        assert_eq!(q.iter().filter(|&&c|c==7).count(),5);
    }
}
