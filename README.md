# Monitoring Gangguan ULP Pandeglang

Dashboard gangguan Permanen (REKAP ALL ZONE) dan temporer (REKAP RECLOSETEMPORER) khusus ULP Pandeglang, UP3 Banten Selatan, termasuk tabel gangguan per segmen SLD.

- `index.html`: halaman dashboard (grafik memakai d3 dari CDN jsDelivr).
- `dash-lite.js`: memuat data, menghitung ulang, dan menyimpan filter di alamat halaman, jadi tampilan yang sedang difilter bisa dibagikan lewat link.
- `data/az.csv`, `data/tp.csv`: event ULP Pandeglang (data 1 Jan 2025 – 8 Des 2026) dari logsheet DCC UP2D Banten, sudah disaring dengan aturan yang sama dengan dashboard.

Untuk memperbarui data, ganti kedua file CSV dengan kolom yang sama, lalu commit dan push.
