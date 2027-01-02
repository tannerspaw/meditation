"""Round-trip a custom link between two separate libraries without network access."""
import json
from shutil import which
from playwright.sync_api import sync_playwright

with sync_playwright() as pw:
    browser = pw.chromium.launch(executable_path=which('chromium'), args=['--enable-unsafe-swiftshader'])
    errors = []

    def settings(context):
        page = context.new_page()
        page.set_default_timeout(90000)
        page.on('pageerror', lambda e: errors.append(str(e)))
        page.route('**/*', lambda r: r.fulfill(path='Purrvana.html', content_type='text/html')
                   if r.request.url == 'http://localhost/' else r.abort())
        page.goto('http://localhost/')
        page.wait_for_selector('#dawn', state='hidden')
        page.evaluate('R.render=()=>{}')
        page.evaluate('libraryReady')
        page.click('#preferencesButton')
        return page

    def restore(data, expected):
        page.evaluate("linksStatus.textContent=''")
        with page.expect_file_chooser() as picker:
            page.click('#restoreLinks')
        picker.value.set_files(dict(name='links.json', mimeType='application/json',
                                    buffer=json.dumps(data).encode()))
        page.wait_for_function('text=>linksStatus.textContent.includes(text)', arg=expected, timeout=5000)

    options = dict(viewport={'width': 360, 'height': 720}, reduced_motion='reduce')
    source = browser.new_context(**options)
    page = settings(source)
    page.click('#backupLinks')
    assert 'No custom' in page.inner_text('#linksStatus')
    page.evaluate("""() => {
        importRecord({key:'video:abcdefghijk',video:'abcdefghijk',name:'Dawn & Mist',author:'Café'})
        importRecord({key:'file',name:'Private.wav',audio:new Blob(['test'])})
    }""")
    with page.expect_download() as download:
        page.click('#backupLinks')
    backup = json.loads(download.value.path().read_text())
    assert backup['links'] == [dict(url='https://www.youtube.com/watch?v=abcdefghijk',
                                    title='Dawn & Mist', channel='Café')]
    # Desktop Save As must wait for completion and handle cancellation or failure.
    page.evaluate("""() => {
        window.__TAURI_INTERNALS__ = {invoke: (cmd, args) => new Promise((resolve, reject) => {
            window.save = {cmd, args, resolve, reject}
        })}
    }""")
    for result, message in [
        ("save.resolve(null)", "Backup canceled."),
        ("save.reject('Disk full')", "Could not save backup. Disk full"),
        ("save.resolve('/custom/links.json')", "Saved 1 link to /custom/links.json"),
    ]:
        page.click('#backupLinks')
        assert page.is_disabled('#backupLinks') and page.is_disabled('#restoreLinks')
        assert page.evaluate("save.cmd") == "save_links"
        assert page.evaluate("JSON.parse(save.args.json)") == backup
        page.evaluate(result)
        assert page.inner_text('#linksStatus') == message
        assert page.is_enabled('#backupLinks') and page.is_enabled('#restoreLinks')
    source.close()
    target = browser.new_context(**options)
    page = settings(target)
    restore(dict(backup, links=backup['links']+[dict(url='https://example.org/invalid')]), 'No links added')
    assert page.evaluate('tracks.length===builtInCount')
    restore(backup, 'Added 1 link.')
    restore(backup, 'Skipped 1 duplicate.')
    restore(dict(backup, links=[dict(url='https://youtu.be/ayf8m_niwNw'),
                                dict(url='https://youtu.be/12345678901')]*2), 'Skipped 3 duplicates.')
    assert page.evaluate('current===0 && dock.hidden && localSong.paused')
    page.close()
    page = settings(target)
    assert page.evaluate('tracks.slice(builtInCount).map(t=>t[0])') == ['abcdefghijk','12345678901']
    assert page.evaluate('tracks[builtInCount].slice(1,3)') == ['Dawn & Mist','Café']
    assert not errors, errors
    browser.close()
    print('Backup, validation, duplicate merge, offline labels and persistence passed')
