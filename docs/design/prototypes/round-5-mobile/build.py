"""index.html links ../../instructor/web; index-standalone.html embeds the images (not committed)."""
import base64, json, pathlib
h = pathlib.Path(__file__).parent
web = h/'../../instructor/web'
s = (h/'index.src.html').read_text().replace('{{css}}', (h/'app.css').read_text()).replace('{{landscape}}', (h/'../round-4/landscape.js').read_text()).replace('{{js}}', (h/'app.js').read_text())
names = [p.stem for p in web.glob('*.webp') if p.stem != 'portrait']
link = {n: f'../../instructor/web/{n}.webp' for n in names}
data = {n: 'data:image/webp;base64,'+base64.b64encode((web/f'{n}.webp').read_bytes()).decode() for n in names}
assert '/*IMG*/{}' in s
(h/'index.html').write_text(s.replace('/*IMG*/{}', json.dumps(link)))
(h/'index-standalone.html').write_text(s.replace('/*IMG*/{}', json.dumps(data)))
