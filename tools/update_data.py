"""Perbarui data/az.csv dan data/tp.csv dari dua spreadsheet Google.

Link 1 (data utama): logsheet DCC UP2D Banten, sheet REKAP ALL ZONE dan REKAP RECLOSETEMPORER.
Link 2 (penyebab):   spreadsheet ANEV, sheet PERMANEN, PERMANENT 2025, TEMPORER, TEMPORER 2025.

Penyebab (ANEV): dari link 1 bila sudah diketahui; bila kosong / "Belum diisi" / "Gangguan Tidak Diketahui",
diambil dari link 2; bila tidak ada di keduanya ditulis "Gangguan Tidak Diketahui".

Pemakaian:  python tools/update_data.py [--link1 file.xlsx] [--link2 file.xlsx] [--out dir]
Tanpa --link1/--link2 file diunduh langsung dari Google Sheets (harus bisa dibuka siapa saja yang punya link).
Hasil semua UP3 Banten Selatan ditulis ke <out>/all_zone_bts.csv dan <out>/temporer_bts.csv;
penyaringan ULP Pandeglang dilakukan oleh tools/filter_pdg.js memakai aturan di index.html.
"""
import argparse, io, os, re, sys, urllib.request
import numpy as np, pandas as pd

LINK1 = '1_TFNCZ08TGUbBNzyS4WkNoGZ-ULqmw8XtCjkYvdOnaE'
LINK2 = '1wdUkkv675ZCt1u-_x9kUrClKxz8Yw88esIP36M5Gw3o'
UNK = 'Gangguan Tidak Diketahui'


def download(sheet_id):
    url = f'https://docs.google.com/spreadsheets/d/{sheet_id}/export?format=xlsx'
    req = urllib.request.Request(url, headers={'User-Agent': 'Mozilla/5.0 (data-update)'})
    with urllib.request.urlopen(req, timeout=300) as r:
        data = r.read()
    if not data.startswith(b'PK'):
        sys.exit(f'Gagal mengunduh {sheet_id}: bukan file xlsx (cek akses "siapa saja yang memiliki link").')
    return io.BytesIO(data)


def clean(s):
    return s.fillna('').astype(str).str.replace(r'\s+', ' ', regex=True).str.strip().replace({'nan': '', 'NaN': ''})


num = lambda s: pd.to_numeric(s, errors='coerce')


# ---------------------------------------------------------------- link 1
def build_main(book):
    x = pd.read_excel(book, sheet_name=['REKAP ALL ZONE', 'REKAP RECLOSETEMPORER'], header=None)
    az = x['REKAP ALL ZONE'].iloc[6:]; tp = x['REKAP RECLOSETEMPORER'].iloc[6:]
    bts = lambda d: d[(d[2].astype(str).str.strip() == 'BTS') | (d[3].astype(str).str.upper().str.contains('BANTEN SELATAN'))].copy()
    az = bts(az); tp = bts(tp)
    A = pd.DataFrame({'tgl': pd.to_datetime(az[0], errors='coerce'), 'ulp': az[4].astype(str).str.strip().str.upper(),
        'penyulang': az[5].astype(str).str.strip().str.upper(), 'proteksi': az[6].astype(str).str.strip().str.upper(),
        'section': az[7], 'dur_rct': num(az[17]), 'relay': az[27], 'anev': az[33].astype(str).str.strip(), 'jtm': az[34],
        'ens_kwh': num(az[40]), 'ens_rp': num(az[41]), 'zona': az[48].astype(str).str.strip(), 'saidi': num(az[57]),
        'saifi': num(az[58]), 'ket_rc': az[20]})
    T = pd.DataFrame({'tgl': pd.to_datetime(tp[0], errors='coerce'), 'ulp': tp[4].astype(str).str.strip().str.upper(),
        'penyulang': tp[5].astype(str).str.strip().str.upper(), 'proteksi': tp[6].astype(str).str.strip().str.upper(),
        'section': tp[7], 'status': tp[16].astype(str).str.strip(), 'relay': tp[22], 'ens_kwh': num(tp[28]), 'anev': tp[30],
        'zona': tp[34].astype(str).str.strip(), 'ket_ar': tp[35], 'kinerja': tp[36], 'saidi': num(tp[39]), 'saifi': num(tp[40])})
    T['tgl'] = T['tgl'].fillna(pd.to_datetime(tp[8], errors='coerce')).fillna(
        pd.to_datetime(tp[10].astype(str).str[:10], format='%d/%m/%Y', errors='coerce'))
    T['tahun'] = num(tp[33]); T['zona'] = T.zona.str.title()
    keep = T.ulp.isin(['MALINGPING', 'LABUAN', 'RANGKASBITUNG', 'PANDEGLANG'])
    T = T[keep]; tp = tp[keep]

    def base(d):
        return pd.DataFrame({'tanggal': d.tgl.dt.strftime('%Y-%m-%d'),
            'tahun': d.tgl.dt.year.map(lambda v: '' if pd.isna(v) else str(int(v))), 'bulan': d.tgl.dt.strftime('%Y-%m'),
            'ulp': d.ulp, 'penyulang': d.penyulang, 'proteksi': d.proteksi, 'section': clean(d.section).str.upper(),
            'zona': clean(d.zona).str.title(), 'relay': clean(d.relay), 'penyebab': clean(d.anev).mask(lambda s: s == '', 'Belum diisi')})
    a = base(A); a['jenis_jtm'] = clean(A.jtm); a['durasi_menit'] = A.dur_rct.round(1); a['ket_rc'] = clean(A.ket_rc)
    a['ens_kwh'] = A.ens_kwh.round(2); a['ens_rp'] = A.ens_rp.round(0); a['saidi'] = A.saidi.round(5); a['saifi'] = A.saifi.round(6)
    t = base(T); t['tahun'] = np.where(t.tahun.fillna('') == '', T.tahun.map(lambda v: '' if pd.isna(v) else str(int(v))), t.tahun)
    t['status'] = clean(T.status); t['ket_ar'] = clean(T.ket_ar); t['ens_kwh'] = T.ens_kwh.round(2)
    t['saidi'] = T.saidi.round(5); t['saifi'] = T.saifi.round(6)
    t['dobel_all_zone'] = np.where(T.kinerja.astype(str).str.startswith('PINDAH'), 'YA', 'TIDAK')
    a = a.fillna(''); t = t.fillna('')
    a.insert(0, 'id', ['AZ-%04d' % i for i in range(1, len(a) + 1)]); t.insert(0, 'id', ['TP-%04d' % i for i in range(1, len(t) + 1)])
    tm = lambda s: s.map(lambda v: v.strftime('%H:%M') if hasattr(v, 'strftime') else ('' if pd.isna(v) else str(v)[:5]))
    a.insert(3, 'jam', tm(az[9]).values); a['cuaca'] = clean(az[35]).values; a['uraian'] = clean(az[32]).values; a['lokasi'] = clean(az[44]).values
    t.insert(3, 'jam', tm(tp[9]).values); t['rct_menit'] = pd.to_numeric(tp[15], errors='coerce').round(1).values; t['uraian'] = clean(tp[29]).values
    kode = clean(az[37]).str.replace('*', '', regex=False).str.upper().values
    # round-trip lewat CSV supaya format angka sama dengan file yang dipakai halaman
    a = pd.read_csv(io.StringIO(a.to_csv(index=False)), dtype=str, keep_default_na=False)
    t = pd.read_csv(io.StringIO(t.to_csv(index=False)), dtype=str, keep_default_na=False)
    # koreksi pengguna: PMR/REC MMJ milik ULP Malingping; P. Salada milik ULP Malingping kecuali SSO BIMA (Pandeglang)
    for d in (a, t):
        m = d.section.isin(['PMR MMJ', 'REC MMJ']); d.loc[m, 'ulp'] = 'MALINGPING'; d.loc[d.section == 'REC MMJ', 'section'] = 'PMR MMJ'
        s = d.penyulang == 'SALADA'; d.loc[s, 'ulp'] = 'MALINGPING'; d.loc[s & (d.section == 'SSO BIMA'), 'ulp'] = 'PANDEGLANG'
    return a, t, kode


# ---------------------------------------------------------------- link 2 (ANEV)
def hm(s):
    return s.map(lambda v: v.strftime('%H:%M') if hasattr(v, 'strftime') else ('' if pd.isna(v) else str(v).strip()[:5].rjust(5, '0')))


def seck(s):
    return clean(s).str.upper().str.replace(r'\b(PMR|SSO|REC|LBS|GH|RMU|CBO|PMT)\b', '', regex=True).str.replace(r'[^A-Z0-9]', '', regex=True)


def is_unk(s):
    return s.fillna('').astype(str).str.strip().str.lower().isin(['gangguan tidak diketahui', 'belum diisi', ''])


def apply_anev(a, t, kode, anev_book):
    x = pd.read_excel(anev_book, sheet_name=['PERMANEN', 'PERMANENT 2025', 'TEMPORER', 'TEMPORER 2025'], header=None)

    def src(d, tgl, jam, peny, sec, anev, kd=None):
        d = d.iloc[3:]
        o = pd.DataFrame({'tgl': pd.to_datetime(d[tgl], errors='coerce').dt.strftime('%Y-%m-%d').fillna(''), 'jam': hm(d[jam]),
                          'peny': clean(d[peny]).str.upper(), 'sec': seck(d[sec]), 'anev': clean(d[anev])})
        o['kode'] = clean(d[kd]).str.replace('*', '', regex=False).str.upper() if kd is not None else ''
        return o[(o.anev != '') & (o.peny != '')]
    NP = pd.concat([src(x['PERMANEN'], 4, 16, 9, 11, 27, 30), src(x['PERMANENT 2025'], 0, 9, 5, 7, 33, 37)])
    NT = pd.concat([src(x['TEMPORER'], 4, 16, 9, 11, 37), src(x['TEMPORER 2025'], 0, 9, 5, 7, 30)])

    def lookup(N, keys):
        m = {}
        for k, g in N.groupby(keys):
            kn = g.anev[~is_unk(g.anev)]
            m[k] = (kn if len(kn) else g.anev).iloc[-1]
        return m
    by_k = lookup(NP[NP.kode != ''], 'kode'); by_j = lookup(NP, ['tgl', 'peny', 'jam']); by_s = lookup(NP, ['tgl', 'peny', 'sec'])
    asec = seck(a.section)
    def pick_a(i):
        r = a.iloc[i]; k = kode[i]
        if k and k in by_k: return by_k[k]
        if (r.tanggal, r.penyulang, r.jam) in by_j: return by_j[(r.tanggal, r.penyulang, r.jam)]
        return by_s.get((r.tanggal, r.penyulang, asec.iloc[i]))
    tj = lookup(NT, ['tgl', 'peny', 'sec', 'jam']); tj2 = lookup(NT, ['tgl', 'peny', 'jam']); ts = lookup(NT, ['tgl', 'peny', 'sec'])
    tsec = seck(t.section)
    def pick_t(i):
        r = t.iloc[i]; s = tsec.iloc[i]
        for m, k in [(tj, (r.tanggal, r.penyulang, s, r.jam)), (tj2, (r.tanggal, r.penyulang, r.jam)), (ts, (r.tanggal, r.penyulang, s))]:
            if k in m: return m[k]
        return None
    norm = lambda v: re.sub(r'\s+', ' ', v).strip() if isinstance(v, str) else None
    for d, pick in [(a, pick_a), (t, pick_t)]:
        l2 = pd.Series([norm(pick(i)) for i in range(len(d))], index=d.index)
        new = pd.Series(UNK, index=d.index)
        k2 = ~is_unk(l2); new[k2] = l2[k2]
        k1 = ~is_unk(d.penyebab); new[k1] = d.penyebab[k1]
        d['penyebab'] = new
    return a, t


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--link1'); ap.add_argument('--link2'); ap.add_argument('--out', default='build')
    o = ap.parse_args()
    a, t, kode = build_main(o.link1 or download(LINK1))
    a, t = apply_anev(a, t, kode, o.link2 or download(LINK2))
    os.makedirs(o.out, exist_ok=True)
    a.to_csv(os.path.join(o.out, 'all_zone_bts.csv'), index=False); t.to_csv(os.path.join(o.out, 'temporer_bts.csv'), index=False)
    print('permanen', len(a), 'temporer', len(t), 'tanggal terakhir', max(a.tanggal.max(), t.tanggal.max()))


if __name__ == '__main__':
    main()
