from pathlib import Path
def read(name):return Path('src',name).read_text()
Path('Purrvana.html').write_text('''<!doctype html><meta charset=utf-8>
<meta name="referrer" content="strict-origin-when-cross-origin">
<meta name="viewport" content="width=device-width, initial-scale=1, viewport-fit=cover">
<title>Purrvana</title>
<style>'''+read('mobile.css')+'</style>'+read('dawn.html')+read('ui.html')+read('guide.html')+'<script>\n'+'\n;\n'.join(read(f+'.js') for f in ('three','scene','tracks','audio','youtube','library','loop','guide'))+'</script>')
