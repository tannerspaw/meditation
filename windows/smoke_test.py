"""Smoke-test the Windows package with desktop Chromium and mouse input."""
from pathlib import Path
from shutil import which
import struct
import zlib
from playwright.sync_api import sync_playwright

bundle = Path('build/Purrvana.exe').read_bytes()
assert bundle.startswith(b'MZ')

def unpack(name):
    # .NET 8 bundle entries end with a type byte and a length-prefixed path.
    index = bundle.rindex(bytes([len(name)]) + name.encode('ascii'))
    offset, size, compressed = struct.unpack_from('<QQQ', bundle, index - 25)
    data = bundle[offset:offset + (compressed or size)]
    if compressed:
        data = zlib.decompress(data, -zlib.MAX_WBITS)
    assert len(data) == size and data.startswith(b'MZ'), name
    return data

for dll in ('Microsoft.Web.WebView2.Core.dll', 'Microsoft.Web.WebView2.WinForms.dll',
            'WebView2Loader.dll', 'System.Private.CoreLib.dll'):
    unpack(dll)
html = Path('Purrvana.html').read_bytes()
assert html in unpack('Purrvana.dll')

with sync_playwright() as p:
    browser = p.chromium.launch(executable_path=which('chromium'),
                                args=['--enable-unsafe-swiftshader'])
    page = browser.new_page(viewport={'width': 390, 'height': 844}, reduced_motion='reduce')
    errors = []
    page.on('pageerror', lambda error: errors.append(str(error)))
    url = 'https://purrvana.example/Purrvana.html'
    page.route('**/*', lambda route: route.abort())
    page.route(url, lambda route: route.fulfill(body=html,
                                               content_type='text/html; charset=utf-8'))
    page.goto(url, timeout=90000)
    page.wait_for_selector('#dawn', state='hidden', timeout=90000)
    def check_close(selector):
        button = page.locator(selector)
        box = button.bounding_box()
        mark = button.locator('svg path').bounding_box()
        for pos, size in [('x', 'width'), ('y', 'height')]:
            assert box[size] == 48
            assert abs(box[pos]+box[size]/2 - mark[pos]-mark[size]/2) < 0.1

    page.click('#sound')
    check_close('#collapseMusic')
    page.click('#collapseMusic')
    page.click('#openGuide')
    check_close('#dismiss')
    page.click('#startGuide')
    page.wait_for_selector('#orb')
    page.set_viewport_size({'width': 390, 'height': 640})
    page.click('#sound')
    page.wait_for_selector('#playerBox')
    page.click('#findTrack')
    page.keyboard.type('marten')
    assert page.locator('#trackResults button').count() == 2
    page.keyboard.press('Escape')
    assert page.is_visible('#trackChoice')
    page.keyboard.press('Escape')
    page.wait_for_selector('#playerBox', state='hidden')
    page.click('#endGuide')
    assert not errors, errors
    print('Windows package smoke test passed')
