"""Build flat PDF.js assets for Android WebView, cloud, and packaged desktop."""
from pathlib import Path
import json,base64,shutil
lib=Path('.runtime/node_modules/pdfjs-dist')
assert json.loads((lib/'package.json').read_text())['version']=='5.4.624'
web=Path('src/web')
for src,dest in [('pdf.min.mjs','pdf311.js'),('pdf.worker.min.mjs','worker311.js')]:
    shutil.copyfile(lib/'legacy/build'/src,web/dest)
data={}
with (web/'pdf311.txt').open('w',encoding='utf8') as out:
    out.write('pdfjs-dist 5.4.624\n'+(lib/'LICENSE').read_text('utf8'))
    for folder in ['cmaps','standard_fonts']:
        for p in sorted((lib/folder).iterdir()):
            if p.name.startswith('LICENSE'):
                out.write('\n'+folder+'/'+p.name+'\n'+p.read_text('utf8'))
            elif p.suffix in ('.ttf','.pfb','.bcmap'):
                data[p.name]=base64.b64encode(p.read_bytes()).decode()
(web/'assets311.txt').write_text(json.dumps(data,separators=(',',':')),'utf8')
print(len(data),'font resources')
