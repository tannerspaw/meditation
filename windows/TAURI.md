# Windows Tauri test build

This experimental build shares the Rust project in `linux/` with the AppImage. It uses the existing WebView2 profile at `%LOCALAPPDATA%\Purrvana\WebView2` and the same local origin, `https://purrvana.example`. Close the other build before switching. Both builds can modify the same library.

On Windows x64 install Rust stable (MSVC), Visual Studio C++ Build Tools with the Windows SDK, and Python 3. In PowerShell at the repository root run

```powershell
$env:CARGO_TARGET_X86_64_PC_WINDOWS_MSVC_RUSTFLAGS = "-C target-feature=+crt-static"
python build.py --windows-tauri
Expand-Archive build/Purrvana-Windows-Tauri-x64.zip -DestinationPath build/standalone -Force
```

Run `build/standalone/Purrvana.exe` with the Microsoft Edge WebView2 Evergreen Runtime installed. MSVC links the WebView2 loader into the EXE. Cross-building on Linux with the Rust x86_64-pc-windows-gnu target and MinGW-w64 instead packages the loader DLL alongside the EXE. Extract both files together.

With Python Playwright and Chromium available on PATH, `python windows/smoke_test.py --tauri` checks embedded assets and exercises the UI in Chromium. On Windows also check startup, saved imports, YouTube playback, minimizing and restoring, and reopening after exit. The existing .NET build command remains `python build.py --windows`.
