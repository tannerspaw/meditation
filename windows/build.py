from pathlib import Path


def publish():
    import struct
    import subprocess
    from tempfile import TemporaryDirectory

    # ICO supports PNG entries. Reuse the 192px Android launcher artwork.
    Path('build').mkdir(exist_ok=True)
    png = Path('android/res/mipmap-xxxhdpi/icon.png').read_bytes()
    header = struct.pack('<HHHBBBBHHII', 0, 1, 1, 192, 192, 0, 0, 1, 24, len(png), 22)
    Path('build/Purrvana.ico').write_bytes(header + png)
    with TemporaryDirectory(dir='build') as staging:
        output = Path(staging)
        subprocess.run(['dotnet', 'publish', 'windows/Purrvana.csproj', '-c', 'Release',
                        '-o', str(output.resolve())], check=True)
        (output / 'Purrvana.exe').replace('build/Purrvana.exe')
