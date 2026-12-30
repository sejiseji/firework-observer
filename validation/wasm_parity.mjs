import fs from "node:fs";import assert from "node:assert/strict";
const dir=process.argv[2]||"validation/wasm-fixture/";
const m=JSON.parse(fs.readFileSync(dir+"manifest.json"));
const w=new WebAssembly.Instance(new WebAssembly.Module(fs.readFileSync("native/firework_raster.wasm")),{}).exports;
let pixels=0;
for (const r of m){
 const a=fs.readFileSync(dir+r.name+".data"), c=fs.readFileSync(dir+r.name+".camera"), p=fs.readFileSync(dir+r.name+".pixels");
 const cp=w.fw_alloc_f64(9), dp=w.fw_alloc_f64(a.length/8), op=w.fw_alloc_u8(p.length);
 new Uint8Array(w.memory.buffer,cp,c.length).set(c);new Uint8Array(w.memory.buffer,dp,a.length).set(a);
 assert(w.fw_raster(r.width,r.height,r.frame,cp,dp,a.length/8,op,p.length));
 assert(Buffer.from(new Uint8Array(w.memory.buffer,op,p.length)).equals(p),r.name);
 w.fw_free_f64(cp,9);w.fw_free_f64(dp,a.length/8);w.fw_free_u8(op,p.length);pixels+=p.length;
}
console.log("PASS WebAssembly/reference exact", m.length,"frames",pixels,"pixels");
