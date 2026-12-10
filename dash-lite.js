// dash-lite: penggerak halaman kecil untuk dashboard ini di GitHub Pages.
// Menyediakan dash.calc / dash.data / dash.draw / dash.params / dash.setParams / dash.onData / dash.colors,
// memuat data dari data/az.csv dan data/tp.csv, dan menyimpan filter di alamat (URL) supaya link bisa dibagikan.
(function(){
  const calcs = new Map();      // id -> {inputs, fn}
  const results = new Map();    // id -> {status, data, error}
  const draws = [];             // [name, fn]
  const dataCbs = [];
  const datasets = {};          // name -> rows
  let loaded = false, failed = false;

  function readParams(){
    const q = new URLSearchParams(location.hash.replace(/^#/, ''));
    const o = {}; q.forEach((v, k) => { o[k] = v; }); return o;
  }
  let params = readParams();
  function writeParams(){
    const q = new URLSearchParams();
    Object.keys(params).forEach(k => { if (params[k] != null && params[k] !== '') q.set(k, params[k]); });
    const h = q.toString();
    history.replaceState(null, '', location.pathname + location.search + (h ? '#' + h : ''));
  }

  function compute(){
    calcs.forEach((c, id) => {
      if (failed) { results.set(id, {status: 'error', data: null}); return; }
      if (!loaded) { results.set(id, {status: 'loading', data: null}); return; }
      try { results.set(id, {status: 'ok', data: c.fn(...c.inputs.map(n => datasets[n]))}); }
      catch (e) { console.error('calc ' + id, e); results.set(id, {status: 'error', data: null, error: e}); }
    });
  }
  function runDraw(name, fn){
    document.querySelectorAll('[data-draw="' + name + '"]').forEach(el => {
      try { fn(el); } catch (e) { console.error('draw ' + name, e); }
    });
  }
  let pending = false;
  function refresh(){
    if (pending) return; pending = true;
    requestAnimationFrame(() => { pending = false; compute(); draws.forEach(([n, f]) => runDraw(n, f)); dataCbs.forEach(f => { try { f(); } catch (e) { console.error(e); } }); });
  }

  const dash = window.dash = {
    colors: ['#3b6fd8', '#f08c00'],
    calc(id, def){ calcs.set(id, {inputs: def.inputs || [], fn: def.fn}); results.set(id, {status: 'loading', data: null}); if (loaded) refresh(); },
    data(id){ return results.get(id) || {status: 'loading', data: null}; },
    draw(name, fn){ draws.push([name, fn]); runDraw(name, fn); },
    params(){ return Object.assign({}, params); },
    setParams(obj){
      let changed = false;
      Object.keys(obj).forEach(k => { const v = obj[k] == null || obj[k] === '' ? undefined : String(obj[k]);
        if (params[k] !== v){ changed = true; if (v === undefined) delete params[k]; else params[k] = v; } });
      if (changed){ writeParams(); refresh(); }
    },
    onData(fn){ dataCbs.push(fn); }
  };

  window.addEventListener('hashchange', () => { params = readParams(); refresh(); });
  let rt; window.addEventListener('resize', () => { clearTimeout(rt); rt = setTimeout(refresh, 150); });

  const v = document.querySelector('meta[name="data-version"]');
  const qs = v ? '?v=' + encodeURIComponent(v.content) : '';
  Promise.all(['az', 'tp', 'sldmap'].map(n => fetch('data/' + n + '.csv' + qs).then(r => { if (!r.ok) throw new Error(n + ' ' + r.status); return r.text(); })
    .then(t => { datasets[n] = d3.csvParse(t); })))
    .then(() => { loaded = true; refresh(); })
    .catch(e => { console.error(e); failed = true; refresh(); });
})();
