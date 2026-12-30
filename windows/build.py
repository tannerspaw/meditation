from pathlib import Path


def make_icon():
    import struct

    # ICO supports PNG entries. Reuse the 192px Android launcher artwork.
    Path('build').mkdir(exist_ok=True)
    png = Path('android/res/mipmap-xxxhdpi/icon.png').read_bytes()
    header = struct.pack('<HHHBBBBHHII', 0, 1, 1, 192, 192, 0, 0, 1, 24, len(png), 22)
    Path('build/Purrvana.ico').write_bytes(header + png)


def publish():
    import subprocess
    from tempfile import TemporaryDirectory

    make_icon()
    with TemporaryDirectory(dir='build') as staging:
        output = Path(staging)
        subprocess.run(['dotnet', 'publish', 'windows/Purrvana.csproj', '-c', 'Release',
                        '-o', str(output.resolve())], check=True)
        (output / 'Purrvana.exe').replace('build/Purrvana.exe')


def publish_tauri():
    """Build with MSVC on Windows or cross-compile with MinGW on Linux."""
    import json
    import subprocess
    import sys
    from zipfile import ZipFile, ZIP_DEFLATED

    make_icon()
    gnu = sys.platform != 'win32'
    target = 'x86_64-pc-windows-' + ('gnu' if gnu else 'msvc')
    cmd = ['cargo', 'build', '--manifest-path', 'linux/Cargo.toml', '--release',
           '--locked', '--target', target, '--message-format=json-render-diagnostics']
    exe = loader = None
    with subprocess.Popen(cmd, stdout=subprocess.PIPE, text=True) as cargo:
        for line in cargo.stdout:
            event = json.loads(line)
            if event.get('executable') and event['target']['name'] == 'purrvana':
                exe = Path(event['executable'])
            if event['reason'] == 'build-script-executed' and 'webview2-com-sys' in event['package_id']:
                loader = Path(event['out_dir']) / 'x64/WebView2Loader.dll'
        if cargo.wait():
            raise subprocess.CalledProcessError(cargo.returncode, cmd)
    if not exe or (gnu and not loader):
        raise RuntimeError('Missing Windows executable or WebView2 loader')
    output = Path('build/Purrvana-Windows-Tauri-x64.zip')
    with ZipFile(output, 'w', ZIP_DEFLATED, compresslevel=9) as archive:
        archive.write(exe, 'Purrvana.exe')
        # webview2-com links the loader statically on MSVC and dynamically on GNU.
        if gnu:
            archive.write(loader, 'WebView2Loader.dll')
    print(output)
