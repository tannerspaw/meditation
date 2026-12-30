import argparse
import base64
from pathlib import Path

def read(name):
    return Path('src', name).read_text(encoding='utf-8')

def assemble(loop):
    scripts = [read(f'{name}.js') for name in ('three', 'scene', 'tracks', 'audio', 'youtube', 'audioTags', 'library')]
    scripts.extend([loop, read('avatarLoader.js'), read('avatars.js'), read('guide.js')])
    return ('''<!doctype html><meta charset=utf-8>
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Purrvana</title>
<style>''' + read('mobile.css') + '</style>' + read('dawn.html') + read('ui.html')
            + read('guide.html') + '<script>\n' + '\n;\n'.join(scripts) + '</script>')

parser = argparse.ArgumentParser()
parser.add_argument('--android-assets', type=Path)
parser.add_argument('--linux-assets', type=Path)
parser.add_argument('--windows', action='store_true')
parser.add_argument('--windows-tauri', action='store_true')
args = parser.parse_args()
assets = args.android_assets
loop = read('loop.js')
Path('Purrvana.html').write_text(assemble(loop), encoding='utf-8')
desktops = []
if args.windows or args.windows_tauri:
    desktops.append((Path('build/windows-assets'), 'Purrvana.html'))
if args.linux_assets:
    desktops.append((args.linux_assets, 'index.html'))
if assets or desktops:
    # Keep the web download self-contained, but give WebView a small entry page.
    encoded = loop.split("atob('", 1)[1].split("')", 1)[0]
    audio = base64.b64decode(encoded, validate=True)
    page = assemble(read('android-loop.js'))
    if assets:
        (assets / 'loop.ogg').write_bytes(audio)
        (assets / 'Purrvana.html').write_text(page, encoding='utf-8')
    for desktop, entry in desktops:
        desktop.mkdir(parents=True, exist_ok=True)
        # Avoid keeping a second copy of the panorama in JavaScript source.
        prefix = "new T.TextureLoader().load('data:image/png;base64,"
        image = page.split(prefix, 1)[1].split("'", 1)[0]
        (desktop / 'sky.png').write_bytes(base64.b64decode(image, validate=True))
        (desktop / 'loop.ogg').write_bytes(audio)
        desktop_page = page.replace(prefix + image, "new T.TextureLoader().load('sky.png", 1)
        (desktop / entry).write_text(desktop_page, encoding='utf-8')

if args.windows:
    from windows.build import publish
    publish()
if args.windows_tauri:
    from windows.build import publish_tauri
    publish_tauri()
