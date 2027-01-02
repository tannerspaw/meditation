# Purrvana for Linux

This x86-64 build uses Tauri 2, GTK 3 and the system WebKitGTK 4.1 runtime. The resizable window starts at 390 × 844 logical pixels and fits shorter screens. The bundled track, artwork and HTML are inside the AppImage. Audio decoding uses GStreamer. WebGL 2 and a working graphics driver are required.

## Run

On Debian 13 or Ubuntu 24.04, install any missing runtime packages with the following command.

```sh
sudo apt install libwebkit2gtk-4.1-0 gstreamer1.0-plugins-base gstreamer1.0-plugins-good gstreamer1.0-libav
```

From the directory containing the downloaded AppImage, run

```sh
chmod +x Purrvana-1.2.3-x86_64.AppImage
./Purrvana-1.2.3-x86_64.AppImage
```

If FUSE is unavailable, use `./Purrvana-1.2.3-x86_64.AppImage --appimage-extract-and-run`. Tracks and settings are local to the Linux WebKit profile. YouTube requires internet access and embedding support.

## Build from source

Install Rust 1.94 or newer, Python 3, ImageMagick, curl, squashfs-tools, pkg-config, build-essential, libgtk-3-dev and libwebkit2gtk-4.1-dev. Run `linux/package.sh` from the repository root. The script checks the Type 2 runtime SHA-256 before packaging. To use a cached copy, set APPIMAGE_RUNTIME to the full path to the matching x86-64 runtime.
