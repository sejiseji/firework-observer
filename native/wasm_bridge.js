// Embedded, dependency-free Rust WASM particle layer. No network fetch.
(() => {
  const stats = window.fireworkRustStats = {backend:"python", calls:0, failed:0, lastMs:0};
  try {
    const bytes = Uint8Array.from(atob("__WASM_BASE64__"), c => c.charCodeAt(0));
    const wasm = new WebAssembly.Instance(new WebAssembly.Module(bytes), {}).exports;
    if (wasm.fw_abi_version() !== 2) throw Error("Mismatched Rust renderer ABI");
    let cameraPtr = wasm.fw_alloc_f64(9), inputPtr = 0, inputCap = 0;
    let outputPtr = 0, outputCap = 0;
    window.fireworkRustRaster = (width,height,frame,camera,input) => {
      if (input.length === 0 || input.length > 10000000) return null;
      try {
        if (input.length > inputCap) {
          if (inputPtr) wasm.fw_free_f64(inputPtr,inputCap);
          inputCap = Math.max(input.length, 512);
          inputPtr = wasm.fw_alloc_f64(inputCap);
        }
        const size = width*height;
        if (size !== outputCap) {
          if (outputPtr) wasm.fw_free_u8(outputPtr,outputCap);
          outputCap=size; outputPtr=wasm.fw_alloc_u8(size);
        }
        if (!inputPtr || !outputPtr || !cameraPtr) throw Error("WASM allocation failed");
        const t=performance.now();
        new Float64Array(wasm.memory.buffer,cameraPtr,9).set(camera);
        new Float64Array(wasm.memory.buffer,inputPtr,input.length).set(input);
        if (!wasm.fw_raster(width,height,frame,cameraPtr,inputPtr,input.length,outputPtr,size)) {
          stats.failed++; return null;
        }
        stats.calls++; stats.lastMs=performance.now()-t;
        return new Uint8Array(wasm.memory.buffer,outputPtr,size).slice();
      } catch (error) { stats.failed++; stats.error=String(error); return null; }
    };
    stats.backend="wasm";
  } catch (error) {
    stats.error=String(error);
  }
})();
