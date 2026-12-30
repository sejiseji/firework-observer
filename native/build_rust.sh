#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
out="src/pyxel_goal_game/runtime/rust_native"
mkdir -p "$out"
case "$(uname -s)" in
  Darwin) ext=dylib ;;
  Linux) ext=so ;;
  MINGW*|MSYS*|CYGWIN*) ext=dll ;;
  *) echo "Unsupported native OS; Python fallback remains available"; exit 1 ;;
esac
rustc --edition=2021 --crate-type cdylib -O native/firework_raster.rs -o "$out/firework_raster.$ext"
rustc --edition=2021 --target wasm32-unknown-unknown --crate-type cdylib \
  -C panic=abort -C strip=symbols -O native/firework_raster.rs -o native/firework_raster.wasm
