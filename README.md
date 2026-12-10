# Monitoring Gangguan ULP Pandeglang

Dashboard gangguan Permanen (REKAP ALL ZONE) dan temporer (REKAP RECLOSETEMPORER) khusus ULP Pandeglang, UP3 Banten Selatan, termasuk tabel gangguan per segmen SLD.

- `index.html`: halaman dashboard (grafik memakai d3 dari CDN jsDelivr).
- `dash-lite.js`: memuat data, menghitung ulang, dan menyimpan filter di alamat halaman, jadi tampilan yang sedang difilter bisa dibagikan lewat link.
- `data/az.csv`, `data/tp.csv`: event ULP Pandeglang (data 1 Jan 2025 – 8 Des 2026) dari logsheet DCC UP2D Banten, sudah disaring dengan aturan yang sama dengan dashboard.

## Update data otomatis

Workflow `.github/workflows/update-data.yml` berjalan setiap hari pukul 06.00 WIB (bisa juga dijalankan manual: tab **Actions** → **Update data harian** → **Run workflow**):

1. `tools/update_data.py` mengunduh logsheet utama (REKAP ALL ZONE dan REKAP RECLOSETEMPORER) dan spreadsheet ANEV.
   Penyebab: dari logsheet bila sudah diketahui; bila kosong / tidak diketahui, dari spreadsheet ANEV
   (permanen dicocokkan lewat KODE APKT, temporer lewat tanggal + penyulang + section + jam); bila tidak ada di keduanya = "Gangguan Tidak Diketahui".
2. `tools/filter_pdg.js` menyaring event ULP Pandeglang dengan aturan yang sama dengan halaman (SLD, section milik ULP lain), menulis `data/*.csv` dan memperbarui tanggal data di judul.
3. Bila ada data baru, hasilnya di-commit dan GitHub Pages menampilkan versi terbaru.

Kedua spreadsheet harus tetap bisa dibuka oleh siapa saja yang memiliki link. Bila unduhan gagal, data lama tidak diubah dan GitHub mengirim email pemberitahuan.
