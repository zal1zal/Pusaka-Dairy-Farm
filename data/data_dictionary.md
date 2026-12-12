# Kamus Data & Dokumentasi Sumber Dataset — Pusaka Dairy Farm (`A26-CS294`)

> **Kebijakan Penyimpanan Data di Repository:**  
> Seluruh file dataset (`*.csv`, `*.xlsx`, `*.xls`, `*.parquet`, serta isi `data/raw/`, `data/processed/`, `data/synthetic/`, dan `data/knowledge_base/`) **sengaja di-ignore oleh `.gitignore`** agar tidak terunggah ke GitHub. Hal ini dilakukan untuk melindungi privasi/data internal mitra UMKM Pusaka Dairy Farm serta menjaga ukuran repository tetap ringkas sesuai ketentuan **Asah 2026 Capstone Playbook**.

---

## 1. Daftar Dataset, Sumber, & Batasan Penggunaan

| Folder / File (Lokal) | Jenis Data | Sumber / Cara Pembuatan | Batasan & Privasi |
| --- | --- | --- | --- |
| `data/raw/` & `data/processed/` (Workbook Shopee UMKM) | **Data primer UMKM** (export Shopee Seller Center bersih & terverifikasi QC oleh tim Data Science, periode `2026-11-11` s.d. `2026-12-10`) | Export resmi Seller Center Pusaka Dairy Farm yang dibersihkan menjadi 5 sheet (`shopee_daily`, `asal_penjualan`, `ringkasan_periode`, `data_dictionary`, `qc_report`). | Hanya untuk keperluan pengembangan capstone, **tanpa identitas pelanggan (PII)**, tidak di-push ke GitHub. Catatan QC: tanggal `2026-12-10` ditandai `hari_tidak_lengkap=TRUE` (seluruh metrik nol, dikecualikan dari modeling) dan `2026-11-12` & `2026-12-01` memiliki `anomali_potensi_negatif=TRUE`. |
| `data/synthetic/intent_synthetic.csv` | Dataset sintetis klasifikasi intent (720 baris, 6 kelas seimbang) | Dibangkitkan secara lokal via `backend/scripts/generate_intent_synthetic_data.py` | **Data sintetis** (`source: synthetic_template`), bukan percakapan pelanggan asli; digunakan untuk melatih dan menguji `intent_classifier.py`. |
| `data/raw/prdect_id.csv` & `data/processed/sentiment_combined.csv` | **Dataset publik + domain ulasan pelanggan** (5.876 baris: 5.264 ulasan e-commerce Indonesia asli dari **PRDECT-ID** + 612 ulasan domain susu kambing; distribusi tidak seimbang: 48.8% positif, 41.4% negatif, 9.9% netral) | Dataset publik **PRDECT-ID** ([Hugging Face `ZakyF/PRDECT-ID`](https://huggingface.co/datasets/ZakyF/PRDECT-ID) / [Mendeley Data DOI: 10.17632/574v66hf2v.1](https://data.mendeley.com/datasets/574v66hf2v/1)) digabungkan dengan ulasan domain susu kambing & *cold-chain* via `backend/scripts/evaluate_sentiment_models.py`. | **Dataset publik akademik + sintetis domain berlabel jelas** (`source: public_prdect_id` & `synthetic_goat_milk_domain`), disimpan lokal (ter-ignore `.gitignore`). Keterbatasan: ulasan publik bersifat umum lintas kategori e-commerce Indonesia, bukan khusus toko Pusaka Dairy Farm; siap dilatih ulang begitu ulasan primer website/toko tersedia. |
| `data/knowledge_base/products_catalog.json`, `faq_pusaka_dairy.md`, `goat_milk_benefits.md`, `goat_milk_health_references.md` | Materi pengetahuan produk, FAQ, & referensi edukasi nutrisi susu kambing | Disusun tim berdasarkan hasil wawancara UMKM (26 Oktober 2026), informasi produk resmi pemilik UMKM, serta rujukan edukasi nutrisi publik Indonesia: [Kemenkes RI (`keslan.kemkes.go.id`)](https://keslan.kemkes.go.id/view_artikel/2569/manfaat-konsumsi-susu-kambing-bagi-kesehatan), [Alodokter](https://www.alodokter.com/sejumlah-manfaat-susu-kambing), dan [Halodoc](https://www.halodoc.com/artikel/susu-kambing-ampuh-atasi-banyak-penyakit-apa-saja). | Hanya untuk keperluan edukasi nutrisi umum non-medis pada RAG AI Chatbot (bukan klaim pengobatan/diagnosis); tidak mengandung data pribadi pelanggan. |

---

## 2. Ringkasan Skema Kolom Utama

### A. `intent_synthetic.csv` (Intent Classification)
- `text` (`string`): Contoh kalimat pertanyaan pelanggan dalam Bahasa Indonesia.
- `intent` (`enum`): Salah satu dari 6 kelas (`nutrition_education`, `product_package_recommendation`, `dosage_and_serving_guide`, `purchase_and_order_info`, `medical_restricted`, `out_of_context`).
- `template_family` (`string`): ID kelompok template untuk mencegah *data leakage* saat *train/test split*.
- `source` (`string`): Penanda asal data (`synthetic_template`).

### B. Data Penjualan Primer Shopee UMKM (`shopee_daily` & `asal_penjualan`, 30 hari: `2026-11-11` s.d. `2026-12-10`)
- **`shopee_daily` (90 baris = 30 hari x 3 status `dibayar` / `dibuat` / `siap_dikirim`):**
  - `tanggal` (`YYYY-MM-DD`), `status_pesanan` (`str`), `hari` (`str`), `is_weekend` (`bool`).
  - Metrik transaksi & trafik: `penjualan_idr`, `pesanan`, `aov_idr`, `produk_diklik`, `pengunjung`, `konversi_pct`, `pesanan_batal`, `penjualan_batal_idr`, `pesanan_retur`, `penjualan_retur_idr`, `pembeli`, `pembeli_baru`, `pembeli_lama`, `potensi_pembeli`, `repeat_rate_pct`.
  - Kolom turunan & QC: `konversi_hitung_pct` (`pesanan / produk_diklik * 100`), `ctr_produk_pct` (`produk_diklik / pengunjung * 100`), `hari_tidak_lengkap` (`TRUE` pada `2026-12-10`), `anomali_potensi_negatif` (`TRUE` pada `2026-11-12` dan `2026-12-01`).
  - Ringkasan periode (`dibayar`): total penjualan **Rp 8.693.255**, **145 pesanan**, **731 pengunjung**, **844 produk diklik**, **8 pesanan batal**, rata-rata **Rp 299.767,41/hari**.
- **`asal_penjualan` (360 baris = 30 hari x 3 status x 4 sumber):**
  - `sumber` (`Halaman Produk`, `Live Penjual`, `Video Penjual`, `Live & Video Affiliate`), `rasio_penjualan_pct`, `penjualan_idr`, `tayangan`, `produk_diklik`, `pesanan`, `produk_terjual`, `ctr_pct`, `konversi_pct`, `aov_idr`, `pembeli`, `penonton_unik`, `produk_unik_diklik`.

### C. Data Ulasan Sintetis (`sample_reviews.csv` — 612 baris)
- `review_id` (`string`): ID unik ulasan sintetis (`syn-rev-0001` s.d. `syn-rev-0612`).
- `review_text` (`string`): Teks ulasan pembeli Bahasa Indonesia terkait produk susu kambing pasteurisasi beku & pengiriman *cold-chain*.
- `sentiment` (`enum`): Label sentimen (`positive`, `neutral`, `negative`).
- `benefit_topic` (`string`): Topik utama (`rasa_tidak_prengus`, `pengiriman_cold_chain`, `pencernaan`, `vitalitas`, `tulang_sendi`, `pet_care`, `kemasan`, `harga_paket`, `layanan_order`).
- `template_family` (`string`): ID kelompok template (56 kelompok) untuk pembagian data uji berbasis grup (*leakage-safe*).
- `source` (`string`): Penanda asal data (`synthetic_ecommerce_review`).

---

## 3. Cara Meregenerasi Data Lokal untuk Pengembangan
- **Intent dataset sintetis:** jalankan `python backend/scripts/generate_intent_synthetic_data.py` dari root repository.
- **Sentiment dataset sintetis & evaluasi model:** jalankan `python backend/scripts/evaluate_sentiment_models.py` dari root repository.
- **Verifikasi Weekly Report dengan data Shopee UMKM:** jalankan `python backend/scripts/evaluate_weekly_report_shopee.py`.
- **Indeks RAG (setelah menempatkan file `data/knowledge_base/` secara lokal):** jalankan `python backend/scripts/ingest_knowledge_base.py`.

