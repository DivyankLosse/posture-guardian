// Writes each layer to layers/ and each reusable part to elements/, at the midday palette.
const L=require('./landscape.js'),fs=require('fs'),path=require('path');
const c=L.colours(.5),fill=s=>s.replace(/var\(--(\w+)\)/g,(m,k)=>c[k]||m);
L.layers('a').forEach(([n,d,s],i)=>{const body=n=='sun'?`<g transform="translate(400 170)">${s}</g>`:s;
 fs.writeFileSync(path.join(__dirname,'layers',`${i+1}-${n.replace(/ /g,'-')}.svg`),fill(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 ${L.W} ${L.H}">${L.defs('a')}${body}</svg>`))});
fs.mkdirSync(path.join(__dirname,'elements'),{recursive:true});
for(const [n,[box,body]] of Object.entries(L.elements()))fs.writeFileSync(path.join(__dirname,'elements',n+'.svg'),fill(`<svg xmlns="http://www.w3.org/2000/svg" viewBox="${box}">${n=='sun'?L.defs('a'):''}${body}</svg>`));
