"""index.html links ../../instructor/web; index-standalone.html embeds the images (not committed)."""
import base64, pathlib, re
h = pathlib.Path(__file__).parent
s = (h/'index.src.html').read_text().replace('{{landscape}}', (h/'landscape.js').read_text())
(h/'index.html').write_text(s.replace('{{web}}', '../../instructor/web/'))
web = {p.name: 'data:image/webp;base64,'+base64.b64encode(p.read_bytes()).decode() for p in (h/'../../instructor/web').glob('*.webp')}
s = re.sub(r'\{\{web\}\}([\w-]+\.webp)', lambda m: web[m[1]], s)
used = {n: u for n, u in web.items() if n != 'portrait.webp'}
import json
s = s.replace("const WEB='{{web}}'", "const IMG="+json.dumps(used)).replace('${WEB}${n}.webp', '${IMG[n+".webp"]}').replace('${WEB}pose-${k}.webp', '${IMG["pose-"+k+".webp"]}')
assert '{{' not in s
(h/'index-standalone.html').write_text(s)
