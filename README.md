# Purrvana

A mobile breathing guide featuring Tanner, an interactive 3D scene, a tap-to-pause flower timer, and a music panel. The Android, Windows and Linux apps bundle the web app and its local audio.

## Download Purrvana 1.2.3

- [Windows x64 · Tauri ZIP](https://github.com/tannerspaw/purrvana/releases/download/v1.2.3/Purrvana-1.2.3-Windows-x64.zip)
- [Android · APK](https://github.com/tannerspaw/purrvana/releases/download/v1.2.3/Purrvana-1.2.3.apk)
- [Linux x86-64 · AppImage](https://github.com/tannerspaw/purrvana/releases/download/v1.2.3/Purrvana-1.2.3-x86_64.AppImage)

Choose **Settings → Character → Import character** to add a seated GLB or try automatic posing with a humanoid VRM. Purrvana saves the model and your selection on this device. See the [character guide](docs/characters.md) for supported files and the authoring skill.

**Android upgrade notice** — Install 1.2.3 directly over 1.2.0, 1.2.1, or 1.2.2. Android requires uninstalling 1.1.9 or earlier first, which erases app data. Keep copies of imported files and save your YouTube links before uninstalling. Purrvana Test is a separate app.

In **Breathe**, **Total** shows elapsed session time below the phase timer. It pauses with the flower and resets when you start a new session. Each phase counts up from 1 by default. Turn off **Count up each phase** to count down. The app remembers your choice on this device.

Use **Pause** on the bottom toolbar or tap the flower to pause the session timer, animations, and any playing music together. **Resume** restarts only music paused by the session.

## Screenshots

<p align="center">
  <a href="docs/screenshots/home.png"><img src="docs/screenshots/home.png" width="234" alt="Tanner at sunset with the Breathe button and Settings gear"></a>
  <a href="docs/screenshots/setup.png"><img src="docs/screenshots/setup.png" width="234" alt="Breathing patterns with phase counting and bell controls"></a>
  <a href="docs/screenshots/timer.png"><img src="docs/screenshots/timer.png" width="234" alt="Flower timer showing the hold phase and 45 seconds of total session time"></a>
</p>

<p align="center">
  <a href="docs/screenshots/music.png"><img src="docs/screenshots/music.png" width="234" alt="Music player with the track title, artist, playback controls and import buttons"></a>
  <a href="docs/screenshots/search.png"><img src="docs/screenshots/search.png" width="234" alt="Library search showing titles, artists and audio or YouTube labels"></a>
  <a href="docs/screenshots/settings.png"><img src="docs/screenshots/settings.png" width="234" alt="Settings with character selection and YouTube link backup and restore"></a>
</p>

## Desktop app data and updates

Purrvana stores your music library, imported characters, and preferences in a separate profile for each user. Replacing the Windows app folder or Linux AppImage leaves that profile in place, so updates normally keep your data.

- **Windows** — Paste `%LOCALAPPDATA%\Purrvana\WebView2` into the File Explorer address bar. The Tauri and .NET builds share this profile.
- **Linux** — Open `~/.local/share/com.tannerspaw.purrvana/` in your file manager. If you set `XDG_DATA_HOME`, open `$XDG_DATA_HOME/com.tannerspaw.purrvana/` instead.

Clearing the profile erases local data. Keep the original audio and character files. The JSON backup covers only your custom YouTube links and their saved labels.

## Back up and restore YouTube links

In **Settings → YouTube links**, choose **Backup** to save a JSON file with your custom video links and any saved titles and channel names. Choose the folder and filename in the system save dialog on Android, Windows, or Linux. Built-in tracks, audio files, and characters are excluded.

Choose **Restore** and select a Purrvana JSON backup (up to 5 MB). Purrvana adds missing links to Music, skips duplicates, and keeps existing tracks. Invalid backups leave the library unchanged.

## Music and saved tracks

Select the magnifying glass beside **Your tracks** to search the library by title, filename, artist or channel. Results show whether a track is audio or YouTube. Type to filter without interrupting playback, then choose a result or press Enter for the first match. Use the back arrow or Escape to return to the player.

Local audio tags are read on device with [music-metadata](https://github.com/Borewit/music-metadata). The player, track picker and search results use the same title and artist. Missing tags fall back to an `Artist - Title` filename when available. You can still search by the original filename.

Leaving Music automatically shrinks the video to 200 × 200 while playback continues. Drag the dotted handle to move it or tap the corners icon to enlarge it. Reopen Music for the full player and volume slider. The × on the video toolbar stops playback. YouTube playback requires connectivity and a video that permits embedding. Imported audio is copied into IndexedDB in the app’s local storage. The speaker and slider control YouTube separately from the meditation bell. The app remembers the level and mute state locally. Some devices may require the system volume controls.

YouTube imports save the video ID and cache the title and channel from YouTube oEmbed or the embedded player. Opening Music requests missing metadata from YouTube. Offline links keep a numbered label until a lookup succeeds. Select an imported track and tap Remove twice to delete the local entry. Uninstalling the Android app or clearing its storage removes the Android library. Keep original files as a backup. The HTML version stores its library separately per browser and origin.

## Web

Run `python3 build.py` to assemble `Purrvana.html` from `src/`. Serve the directory with `python3 -m http.server 9000` and open http://localhost:9000/Purrvana.html in a WebGL-enabled browser.

## Linux

The x86-64 AppImage opens in a resizable 390 × 844 window. It uses the system WebKitGTK 4.1 runtime and GStreamer. See the [Linux guide](linux/README.md) for installation and build instructions.

## Windows

Tauri is the standard Windows build for 64-bit Windows 10 and 11. Extract the entire ZIP, keep `WebView2Loader.dll` next to `Purrvana.exe`, and run `Purrvana.exe`. It uses the [Microsoft Edge WebView2 Evergreen Runtime](https://developer.microsoft.com/microsoft-edge/webview2/), already installed on most systems.

Close any previous build before launching Tauri.

See the [Windows Tauri build guide](windows/TAURI.md) to build from source. The older .NET wrapper remains available through `python build.py --windows`.

## Android

Use a Linux shell with JDK 17 or 21, Python 3, zip, unzip, Android SDK Platform 35 and Build Tools 35.0.0. Set `ANDROID_HOME` to the SDK directory or set `ANDROID_JAR` and `BUILD_TOOLS` directly.

Run `./android/build.sh` to build and verify `build/Purrvana.apk`. The script generates a local testing key in `build/test.keystore` on first use. Keep that file private and reuse it for compatible test updates.

For a release, set `PURRVANA_KEYSTORE` and `PURRVANA_PASSWORD_FILE` to private files outside the checkout and run `bash android/build.sh --release`. This checks the signing certificate against the 1.2.0 fingerprint before signing. Store an encrypted backup of the keystore separately from its password.

The app targets Android 15 and requires Android 8.0 or newer, OpenGL ES 3 and an up-to-date Android System WebView. It uses the Android document picker for audio imports. Back dismisses the open panel, ends an active session, or exits the app.

## Credits

Thanks to [@1Tr0l4U](https://github.com/1Tr0l4U) for creating the original Tanner HTML that Purrvana is based on.

The scene, audio, bells and bundled Three.js come from the supplied Tanner HTML. The launcher icon was adapted from the supplied Tanner artwork. The original audio credits appear in the music panel and source. Check asset permissions before redistribution.
