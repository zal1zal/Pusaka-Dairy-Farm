# Catatan data

Data penjualan asli dari Shopee sudah diterima tim, tapi sesuai arahan
mentor data itu tidak di-upload ke repo ini. File ekspornya disimpan
masing-masing di luar repo, dan yang masuk repo hanya kode untuk
membacanya. Jadi jangan commit file .xlsx ekspor toko atau hasil olahan
yang memuat angka aslinya, folder `data/private/` dan file spreadsheet di
bawah `data/` sudah masuk .gitignore untuk jaga-jaga.

Untuk kebutuhan laporan mingguan, ekspor Shopee dibaca secara lokal pakai
`backend/scripts/load_shopee_weekly_metrics.py`. Arahkan `--input` ke file
ekspor di komputermu (atau set environment variable `SHOPEE_STATS_XLSX`),
lalu hasilnya berupa metrik per minggu yang siap dipakai weekly report.
Output JSON-nya juga disimpan di luar repo.

Data testimoni berlabel untuk sentimen belum ada, jadi model sentimen
sementara masih dilatih dari data sintetis di `data/synthetic/` yang
memang dibuat untuk pengembangan dan dilabeli apa adanya.
