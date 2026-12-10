// Saring event ULP Pandeglang memakai aturan di index.html (btsPdg, SLD, section milik ULP lain),
// tulis data/az.csv dan data/tp.csv, lalu perbarui tanggal data di index.html.
// Pemakaian: node tools/filter_pdg.js <folder hasil update_data.py>
const fs = require('fs'), path = require('path');
const root = path.join(__dirname, '..'), src = process.argv[2] || 'build';
const htmlFile = path.join(root, 'index.html');
let html = fs.readFileSync(htmlFile, 'utf8');

const blocks = [...html.matchAll(/<script>([\s\S]*?)<\/script>/g)].map(m => m[1]);
global.window = {}; global.document = {querySelectorAll: () => []};
global.dash = {params: () => ({dari: 'x'}), setParams: () => {}, calc: () => {}, draw: () => {}, onData: () => {}, colors: []};
for (const b of blocks) if (/window\.btsPdg\s*=|window\.btsSegKey\s*=/.test(b)) eval(b);
if (typeof window.btsPdg !== 'function' || !window.btsSLD) throw new Error('aturan Pandeglang tidak ditemukan di index.html');

function parse(t){
  const rows = []; let row = [], f = '', q = false;
  for (let i = 0; i < t.length; i++){
    const c = t[i];
    if (q){ if (c === '"'){ if (t[i + 1] === '"'){ f += '"'; i++; } else q = false; } else f += c; }
    else if (c === '"') q = true; else if (c === ','){ row.push(f); f = ''; }
    else if (c === '\n' || c === '\r'){ if (c === '\r' && t[i + 1] === '\n') i++; row.push(f); rows.push(row); row = []; f = ''; }
    else f += c;
  }
  if (f !== '' || row.length){ row.push(f); rows.push(row); }
  const h = rows.shift(); return {h, rows: rows.filter(r => r.length > 1).map(r => Object.fromEntries(h.map((k, i) => [k, r[i] ?? ''])))};
}
const esc = v => /[",\n\r]/.test(v) ? '"' + v.replace(/"/g, '""') + '"' : v;
let last = '';
for (const [name, file] of [['az', 'all_zone_bts.csv'], ['tp', 'temporer_bts.csv']]){
  const {h, rows} = parse(fs.readFileSync(path.join(src, file), 'utf8').replace(/^﻿/, ''));
  const keep = rows.filter(r => window.btsPdg(r));
  keep.forEach(r => { if (r.tanggal > last) last = r.tanggal; });
  if (keep.length < 50) throw new Error(name + ': hanya ' + keep.length + ' event Pandeglang, data tampaknya rusak');
  fs.writeFileSync(path.join(root, 'data', name + '.csv'), [h.join(','), ...keep.map(r => h.map(k => esc(r[k])).join(','))].join('\n') + '\n');
  console.log(name, rows.length, '->', keep.length);
}
// tanggal data di subjudul dan versi data (untuk cache browser)
const bln = ['Jan', 'Feb', 'Mar', 'Apr', 'Mei', 'Jun', 'Jul', 'Agu', 'Sep', 'Okt', 'Nov', 'Des'];
const [y, m, d] = last.split('-').map(Number);
html = html.replace(/data 1 Jan 2025 – [^<•]*? dari logsheet/, `data 1 Jan 2025 – ${d} ${bln[m - 1]} ${y} dari logsheet`);
const ver = new Date().toISOString().slice(0, 10);
html = html.replace(/<meta name="data-version" content="[^"]*">/, `<meta name="data-version" content="${ver}">`)
  .replace(/dash-lite\.js\?v=[^"]*"/, `dash-lite.js?v=${ver}"`);
fs.writeFileSync(htmlFile, html);
console.log('data terakhir', last);
