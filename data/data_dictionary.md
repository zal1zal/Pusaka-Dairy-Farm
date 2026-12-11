# Data Dictionary — Pusaka Dairy Farm

> Data asli (`data/raw/`, `data/processed/`) **tidak di-commit** (lihat `.gitignore`), karena itu data bisnis milik UMKM.
> Data sintetis ada di `data/synthetic/`, dengan kolom `is_synthetic = True`.

## 1. Sumber

| Dataset | Sumber | Periode | Lokasi |
|---|---|---|---|
| Statistik toko Shopee (asli) | Export Shopee Seller Centre | 11 Nov – 10 Des 2026 (29 hari efektif) | `data/raw/` (lokal) |
| `shopee_daily` (bersih) | Hasil `notebooks/data-science/01_...ipynb` | sama | `data/processed/` (lokal) |
| `sample_sales.csv` | `backend/scripts/generate_synthetic_data.py` | 90 hari sintetis | `data/synthetic/` |

## 2. `shopee_daily` / `sample_sales.csv`

Format panjang: satu baris untuk tiap kombinasi **tanggal × status_pesanan**.

| Kolom | Tipe | Deskripsi |
|---|---|---|
| `tanggal` | date (YYYY-MM-DD) | Tanggal kejadian |
| `status_pesanan` | str | `dibuat` / `siap_dikirim` / `dibayar`. Tiap status dihitung pada tanggal kejadiannya sendiri, jadi angkanya **tidak bersarang per hari**. Bandingkan antarstatus di level periode. |
| `hari` | str | Nama hari (Senin … Minggu) |
| `is_weekend` | bool | Sabtu/Minggu |
| `penjualan_idr` | int | Total penjualan (Rp) |
| `pesanan` | int | Jumlah pesanan |
| `aov_idr` | float | Penjualan per pesanan (Rp) |
| `produk_diklik` | int | Jumlah klik produk |
| `pengunjung` | int | Total pengunjung toko (sama untuk semua status) |
| `konversi_pct` | float | Konversi Shopee = pesanan ÷ produk diklik × 100 (**bukan** ÷ pengunjung) |
| `pesanan_batal` | int | Pesanan dibatalkan |
| `penjualan_batal_idr` | int | Nilai pesanan dibatalkan (Rp) |
| `pesanan_retur`, `penjualan_retur_idr` | int | Pengembalian (hanya ada di data asli) |
| `pembeli`, `pembeli_baru`, `pembeli_lama` | int | Jumlah pembeli (hanya ada di data asli) |
| `potensi_pembeli` | int | Definisinya tidak dijelaskan Shopee dan ada nilai −1. **Jangan dijadikan fitur utama.** |
| `repeat_rate_pct` | float | Tingkat pembelian berulang (%) |
| `konversi_hitung_pct` | float | Turunan: pesanan ÷ produk diklik × 100 |
| `ctr_produk_pct` | float | Turunan: produk diklik ÷ pengunjung × 100 |
| `hari_tidak_lengkap` | bool | TRUE jika semua metrik inti bernilai 0, misalnya hari export yang belum terisi. **Kecualikan dari analisis/modeling.** |
| `anomali_potensi_negatif` | bool | TRUE jika `potensi_pembeli` < 0 |
| `is_synthetic` | bool | Hanya ada di data sintetis. Selalu TRUE. |

Kolom **wajib** untuk upload CSV ke dashboard: `tanggal, status_pesanan, penjualan_idr, pesanan, produk_diklik, pengunjung`.

## 3. `shopee_asal_penjualan`

Penjualan per sumber: Halaman Produk, Live Penjual, Video Penjual, Live & Video Affiliate, Iklan Shopee. Kolom utamanya `tanggal, status_pesanan, sumber, penjualan_idr, pesanan, produk_diklik, ctr_pct, konversi_pct, tayangan, penonton_unik`. Total per sumber cocok dengan `shopee_daily` (selisih 0 IDR).

## 4. Catatan Kualitas

- 10-12-2026 bernilai nol semua, sehingga dikecualikan. Data efektif 29 hari.
- 05-12-2026 adalah hari lengkap dengan penjualan Rp0. Ini data asli dan menjadi kandidat outlier saat forecasting.
- `potensi_pembeli` bernilai −1 pada 12-11 dan 01-12.
- Belum tersedia: data per produk, demografi pembeli, ulasan, data Meta Ads, dan riwayat yang lebih dari 1 bulan.

## 5. Cara Pakai

```python
from app.services.ml.sales_validator import validate_sales_file
from app.services.ml.sales_processor import parse_shopee_raw, parse_clean_csv, build_sales_summary

res = validate_sales_file(filename, content)          # cek dulu
df  = parse_shopee_raw(content) if res.file_type == "shopee_raw" else parse_clean_csv(content)
summary = build_sales_summary(df, status="dibuat", is_synthetic=bool(res.warnings))
```
Bentuk output: `contracts/examples/sales/sales_summary_response.json`.
