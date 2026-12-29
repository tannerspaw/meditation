# Purrvana

A mobile breathing guide featuring Tanner, an interactive 3D scene, a tap-to-pause flower timer, and a music panel. The Android, Windows and Linux apps bundle the web app and its local audio.

## Screenshots

<p align="center">
  <a href="docs/screenshots/home.png"><img src="docs/screenshots/home.png" width="234" alt="Purrvana home screen with Tanner at sunset and the Breathe button"></a>
  <a href="docs/screenshots/setup.png"><img src="docs/screenshots/setup.png" width="234" alt="Breathing patterns, custom timing and bell settings"></a>
  <a href="docs/screenshots/timer.png"><img src="docs/screenshots/timer.png" width="234" alt="Flower countdown with breathing and bell controls"></a>
</p>

<p align="center">
  <a href="docs/screenshots/music.png"><img src="docs/screenshots/music.png" width="234" alt="Music player with the track title, artist, playback controls and import buttons"></a>
  <a href="docs/screenshots/search.png"><img src="docs/screenshots/search.png" width="234" alt="Library search showing titles, artists and audio or YouTube labels"></a>
</p>

## Music and saved tracks

Select the magnifying glass beside **Your tracks** to search the library by title, filename, artist or channel. Results show whether a track is audio or YouTube. Type to filter without interrupting playback, then choose a result or press Enter for the first match. Use the back arrow or Escape to return to the player.

Local audio tags are read on device with [music-metadata](https://github.com/Borewit/music-metadata). The player, track picker and search results use the same title and artist. Missing tags fall back to an `Artist - Title` filename when available. You can still search by the original filename.

Leaving Music automatically shrinks the video to 200 × 200 while playback continues. Drag the dotted handle to move it or tap the corners icon to enlarge it. Reopen Music for the full player and volume slider. The × on the video toolbar stops playback. YouTube playback requires connectivity and a video that permits embedding. Imported audio is copied into IndexedDB in the app’s local storage. The speaker and slider control YouTube separately from the meditation bell. The app remembers the level and mute state locally. Some devices may require the system volume controls.

YouTube imports save the video ID and cache the title and channel from YouTube oEmbed or the embedded player. Opening Music requests missing metadata from YouTube. Offline links keep a numbered label until a lookup succeeds. Select an imported track and tap Remove twice to delete the local entry. Removing the app or clearing its storage removes the library. Keep original files as a backup. The HTML version stores its library separately per browser and origin.

## Web

Run `python3 build.py` to assemble `Purrvana.html` from `src/`. Serve the directory with `python3 -m http.server 9000` and open http://localhost:9000/Purrvana.html in a WebGL-enabled browser.

## Linux

The x86-64 AppImage opens in a resizable 390 × 844 window. It uses the system WebKitGTK 4.1 runtime and GStreamer. See the [Linux guide](linux/README.md) for installation and build instructions.

## Windows

Run `Purrvana.exe` on 64-bit Windows 10 or 11 (x64). The single executable includes .NET, the web app and local audio. It uses the system [Microsoft Edge WebView2 Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/), already installed on most systems. On first launch .NET unpacks native libraries into its temporary cache.

The resizable window starts with a 390 × 844 content area in logical pixels, reduced as needed to fit the desktop. Purrvana keeps imported tracks and settings in its own WebView2 profile under `%LOCALAPPDATA%\Purrvana\WebView2`. The single-file build reuses the profile from the ZIP version.

To build, install Python 3 and the .NET 8 SDK and run `python build.py --windows` from the repository root. The first build downloads dependencies from NuGet. Run `python windows/smoke_test.py` with Playwright and Chromium installed to check `build/Purrvana.exe` and exercise the embedded UI with mouse input.

## Android

Use a Linux shell with JDK 17 or 21, Python 3, zip, unzip, Android SDK Platform 35 and Build Tools 35.0.0. Set `ANDROID_HOME` to the SDK directory or set `ANDROID_JAR` and `BUILD_TOOLS` directly.

Run `./android/build.sh` to build and verify `build/Purrvana.apk`. The script generates a local testing key in `build/test.keystore` on first use. Keep that file private and reuse it for compatible test updates. Use a separate release key for distribution.

The app targets Android 15 and requires Android 8.0 or newer, OpenGL ES 3 and an up-to-date Android System WebView. It uses the Android document picker for audio imports. Back dismisses the open panel, ends an active session, or exits the app.

## Credits

Thanks to [@1Tr0l4U](https://github.com/1Tr0l4U) for creating the original Tanner HTML that Purrvana is based on.

The scene, audio, bells and bundled Three.js come from the supplied Tanner HTML. The launcher icon was adapted from the supplied Tanner artwork. The original audio credits appear in the music panel and source. Check asset permissions before redistribution.
