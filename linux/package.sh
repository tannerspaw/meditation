#!/usr/bin/env bash
# Build the native wrapper and a Type 2 AppImage using system WebKitGTK.
set -euo pipefail
cd "$(dirname "$0")/.."
[[ $(uname -m) == x86_64 ]] || { echo "This package targets x86_64." >&2; exit 1; }
export CARGO_TARGET_DIR="${CARGO_TARGET_DIR:-$PWD/build/linux-target}"
version=$(sed -n 's/^version = "\(.*\)"/\1/p' linux/Cargo.toml)
mkdir -p build
runtime="${APPIMAGE_RUNTIME:-$PWD/build/runtime-x86_64}"
if [[ ! -f "$runtime" ]]; then
    curl -fLsS https://github.com/AppImage/type2-runtime/releases/download/continuous/runtime-x86_64 -o "$runtime"
fi
echo "617aa77314d57c8b8e4fae9c3f0b35af7b30d5529cb69e98f64f92510ed98a46  $runtime" | sha256sum -c -
python3 build.py --linux-assets build/linux-assets
convert android/res/mipmap-xxxhdpi/icon.png PNG32:build/linux-icon.png
cargo build --manifest-path linux/Cargo.toml --release --locked
stage=$(mktemp -d "$PWD/build/AppDir.XXXXXX")
mkdir -p "$stage/usr/lib/purrvana"
cc -O2 -shared -fPIC linux/youtube.c -o "$stage/usr/lib/purrvana/youtube.so" \
    $(pkg-config --cflags --libs webkit2gtk-web-extension-4.1)
install -Dm755 "$CARGO_TARGET_DIR/release/purrvana" "$stage/usr/bin/purrvana"
install -Dm644 build/linux-icon.png "$stage/usr/share/icons/hicolor/192x192/apps/purrvana.png"
ln -s usr/share/icons/hicolor/192x192/apps/purrvana.png "$stage/purrvana.png"
ln -s purrvana.png "$stage/.DirIcon"
install -Dm644 linux/purrvana.desktop "$stage/usr/share/applications/purrvana.desktop"
ln -s usr/share/applications/purrvana.desktop "$stage/purrvana.desktop"
install -m755 linux/AppRun "$stage/AppRun"
out="$PWD/build/Purrvana-$version-x86_64.AppImage"
mksquashfs "$stage" "$stage.squashfs" -noappend -all-root -no-progress -comp zstd -processors 2
cat "$runtime" "$stage.squashfs" > "$out"
chmod 755 "$out"
sha256sum "$out"
