# Purrvana

A mobile breathing guide featuring Tanner, an interactive 3D scene, a tap-to-pause flower timer, and a music panel. The Android app bundles the web app and its local audio. YouTube playback requires connectivity and a video that permits embedding. Imported files and links last for the current session.

## Web

Run `python3 build.py` to assemble `Purrvana.html` from `src/`. Serve the directory with `python3 -m http.server 9000` and open http://localhost:9000/Purrvana.html in a WebGL-enabled browser.

## Android

Use a Linux shell with JDK 17 or 21, Python 3, zip, unzip, Android SDK Platform 35 and Build Tools 35.0.0. Set `ANDROID_HOME` to the SDK directory or set `ANDROID_JAR` and `BUILD_TOOLS` directly.

Run `./android/build.sh` to build and verify `build/Purrvana.apk`. The script generates a local testing key in `build/test.keystore` on first use. Keep that file private and reuse it for compatible test updates. Use a separate release key for distribution.

The app targets Android 15 and requires Android 8.0 or newer, OpenGL ES 3 and an up-to-date Android System WebView. It uses the Android document picker for audio imports. Back dismisses the open panel, ends an active session, or exits the app.

## Assets

The scene, audio, bells and bundled Three.js come from the supplied Tanner HTML. The launcher icon was adapted from the supplied Tanner artwork. The original audio credits appear in the music panel and source. Check asset permissions before redistribution.
