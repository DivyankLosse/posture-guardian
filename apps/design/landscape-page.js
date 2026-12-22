// Prints one page per palette with every landscape piece stacked, ready to be photographed and cut. See landscape.py.
const L = require('./landscape.js'), fs = require('fs'), out = process.argv[2];
const BANDS = [['far hills', 0, 290, 1800, 350], ['middle hills', 0, 330, 2040, 390], ['near hills', 0, 340, 2400, 460], ['path', 0, 320, 2900, 620]];
const PIECES = ['frond', 'grass', 'bloom', 'cloud'];
const palettes = [0, 1, 2, 3, 4, 5, 6].map(i => [`day${i + 1}`, L.colours(.12 + i * .13)]).concat([['night', L.colours('night')]]);
const manifest = [], sky = {};
for (const [name, c] of palettes) {
  const fill = s => s.replace(/var\(--(\w+)\)/g, (m, k) => c[k] || m), layers = Object.fromEntries(L.layers('a').map(([n, , s]) => [n, s]));
  let y = 0, body = '';
  const put = (key, box, markup) => { const [, , w, h] = box; body += `<svg xmlns="http://www.w3.org/2000/svg" style="position:absolute;left:0;top:${y}px" width="${w}" height="${h}" viewBox="${box.join(' ')}">${L.defs('a')}${markup}</svg>`; if (name == 'day1') manifest.push([key, y, w, h]); y += h };
  for (const [n, ...box] of BANDS) put(n.replace(' ', '-'), box, n == 'path' ? layers[n].replace(/<path[^>]*class="walked"[^>]*>/, '') : layers[n]);
  const parts = L.elements();
  for (const n of PIECES) put(n, parts[n][0].split(' ').map(Number), parts[n][1]);
  fs.writeFileSync(`${out}/${name}.html`, fill(`<body style="margin:0;background:transparent">${body}</body>`));
  sky[name] = Object.fromEntries(['sk1', 'sk2', 'sk3', 'sun', 'glow', 'nearS'].map(k => [k, c[k]]));
  manifest.height = y;
}
fs.writeFileSync(`${out}/manifest.json`, JSON.stringify({ pieces: manifest, height: manifest.height, sky }));
