"""Optional batched Rust particle renderer. Seeded simulation remains Python.

The image is one transparent Pyxel layer. Native receives one packed f64 array
and writes directly into the Pyxel image; browser may use the optional WASM
bridge. Missing/unsupported backend or any error returns to the original path.
"""

from __future__ import annotations

import math
import os
import sys
from array import array
from pathlib import Path
from typing import Any


def camera_values(camera: Any, fade_band: Any = None) -> array:
    return array(
        "d",
        (
            math.cos(camera.yaw),
            math.sin(camera.yaw),
            math.cos(camera.pitch),
            math.sin(camera.pitch),
            camera.camera_distance,
            camera.focal,
            camera.zoom,
            fade_band.cut if fade_band is not None else -1e9,
            fade_band.start if fade_band is not None else -1e9,
        ),
    )


def pack_particles(particles: list[Any]) -> array:
    packed = []
    for p in particles:
        a, b = p.position, p.previous_position
        c = p.accent_origin
        hist = p.trail_history if p.trail_history_frames > 0 else ()
        packed.extend(
            (
                a.x,
                a.y,
                a.z,
                b.x,
                b.y,
                b.z,
                c.x if c is not None else 0,
                c.y if c is not None else 0,
                c.z if c is not None else 0,
                p.life,
                p.max_life,
                p.color,
                p.fade_mid,
                p.fade_dark,
                p.tip_color,
                p.has_trail,
                p.trail_until_age,
                p.trail_strength,
                p.trail_draw_every,
                p.trail_sparse_step,
                p.trail_sparse_phase,
                p.accent_until_age if c is not None else 0,
                p.accent_color,
                len(hist),
                p.sky_fade_phase,
            )
        )
        for point in hist:
            packed.extend((point.x, point.y, point.z))
    return array("d", packed)


class RustParticleLayer:
    def __init__(self) -> None:
        self.backend = "python"
        self.image = None
        self.function = None
        self.reason = ""
        if os.environ.get("FIREWORK_FORCE_PYTHON") == "1":
            return
        try:
            if sys.platform == "emscripten":
                import js

                if getattr(js.window, "fireworkRustRaster", None) is not None:
                    self.function = js.window.fireworkRustRaster
                    self.backend = "wasm"
                return
            import ctypes

            suffix = {"darwin": ".dylib", "win32": ".dll"}.get(sys.platform, ".so")
            library = Path(__file__).with_name("rust_native") / ("firework_raster" + suffix)
            if not library.is_file():
                return
            self.dll = ctypes.CDLL(str(library))
            if self.dll.fw_abi_version() != 2:
                self.reason = "Mismatched Rust renderer ABI"
                return
            fn = self.dll.fw_raster
            fn.argtypes = [
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_int,
                ctypes.c_void_p,
                ctypes.c_void_p,
                ctypes.c_size_t,
                ctypes.c_void_p,
                ctypes.c_size_t,
            ]
            fn.restype = ctypes.c_int
            self.function = fn
            self.backend = "native"
        except Exception as error:
            self.reason = str(error)
            self.backend = "python"

    def draw(
        self, pyxel: Any, camera: Any, particles: list[Any], frame: int, fade_band: Any = None
    ) -> bool:
        if self.backend == "python" or len(particles) < 32:
            return False
        try:
            w, h = camera.width, camera.height
            if self.image is None or self.image.width != w or self.image.height != h:
                self.image = pyxel.Image(w, h)
            c = camera_values(camera, fade_band)
            packed = pack_particles(particles)
            if self.backend == "native":
                import ctypes

                ptr = self.image.data_ptr()
                ok = self.function(
                    w,
                    h,
                    frame,
                    c.buffer_info()[0],
                    packed.buffer_info()[0],
                    len(packed),
                    ctypes.addressof(ptr),
                    w * h,
                )
                if not ok:
                    return False
            else:
                from pyodide.ffi import to_js

                result = self.function(w, h, frame, to_js(memoryview(c)), to_js(memoryview(packed)))
                if result is None:
                    return False
                pix = bytes(result.to_py())
                if len(pix) != w * h:
                    return False
                # Convert palette indices 0..15 to Pyxel's supported hex rows.
                hex_chars = bytes.maketrans(bytes(range(16)), b"0123456789abcdef")
                rows = pix.translate(hex_chars).decode("ascii")
                self.image.set(0, 0, [rows[i : i + w] for i in range(0, len(rows), w)])
            pyxel.blt(0, 0, self.image, 0, 0, w, h, 0)
            return True
        except Exception as error:
            # Never strand gameplay if a platform cannot load or transfer a buffer.
            self.reason = str(error)
            self.backend = "python"
            return False
