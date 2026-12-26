import argparse
import base64
from pathlib import Path

def read(name):
    return Path('src', name).read_text()

def assemble(loop):
    scripts = [read(f'{name}.js') for name in ('three', 'scene', 'tracks', 'audio', 'youtube', 'library')]
    scripts.extend([loop, read('guide.js')])
    return ('''<!doctype html><meta charset=utf-8>
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Purrvana</title>
<style>''' + read('mobile.css') + '</style>' + read('dawn.html') + read('ui.html')
            + read('guide.html') + '<script>\n' + '\n;\n'.join(scripts) + '</script>')

parser = argparse.ArgumentParser()
parser.add_argument('--android-assets', type=Path)
assets = parser.parse_args().android_assets
loop = read('loop.js')
Path('Purrvana.html').write_text(assemble(loop))
if assets:
    # Keep the web download self-contained, but give WebView a small entry page.
    encoded = loop.split("atob('", 1)[1].split("')", 1)[0]
    (assets / 'loop.ogg').write_bytes(base64.b64decode(encoded, validate=True))
    (assets / 'Purrvana.html').write_text(assemble(read('android-loop.js')))
