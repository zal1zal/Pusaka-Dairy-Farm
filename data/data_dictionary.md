# Kamus Data & Dokumentasi Sumber Dataset — Pusaka Dairy Farm (`A26-CS294`)

> **Kebijakan Penyimpanan Data di Repository:**  
> Seluruh file dataset (`*.csv`, `*.xlsx`, `*.xls`, `*.parquet`, serta isi `data/raw/`, `data/processed/`, `data/synthetic/`, dan `data/knowledge_base/`) **sengaja di-ignore oleh `.gitignore`** agar tidak terunggah ke GitHub. Hal ini dilakukan untuk melindungi privasi/data internal mitra UMKM Pusaka Dairy Farm serta menjaga ukuran repository tetap ringkas sesuai ketentuan **Asah 2026 Capstone Playbook**.

---

## 1. Daftar Dataset, Sumber, & Batasan Penggunaan

| Folder / File (Lokal) | Jenis Data | Sumber / Cara Pembuatan | Batasan & Privasi |
| --- | --- | --- | --- |
| `data/raw/` | Data primer mentah (export penjualan Shopee/Tokopedia & insight Meta Ads) | Export manual dari Seller Center & Meta Ads oleh pemilik UMKM (Rizky Alfariedy) | Hanya untuk keperluan pengembangan capstone, **tanpa identitas pelanggan (PII)**, dilarang disebarluaskan atau di-push ke GitHub. |
| `data/processed/` | Data bersih hasil *data wrangling* & *train/test split* | Dihasilkan dari notebook `notebooks/data-science/01_data_gathering_assessing_cleaning.ipynb` | Turunan data primer/olahan lokal; tidak di-push ke GitHub. |
| `data/synthetic/intent_synthetic.csv` | Dataset sintetis klasifikasi intent (720 baris, 6 kelas) | Dibangkitkan secara lokal via `backend/scripts/generate_intent_synthetic_data.py` | **Data sintetis** (`source: synthetic_template`), bukan percakapan pelanggan asli; digunakan untuk melatih dan menguji `intent_classifier.py`. |
| `data/synthetic/sample_sales.csv` & `sample_ads_insights.csv` | Dataset sintetis penjualan & insight Meta Ads | Dibangkitkan via `backend/scripts/generate_synthetic_data.py` | **Data sintetis/dummy** untuk pengembangan & pengujian Dashboard Penjualan serta Time Series Forecasting tanpa memakai data operasional asli. |
| `data/synthetic/sample_reviews.csv` | Dataset sintetis/uji ulasan pelanggan | Disusun tim DS & AI untuk pengujian sentimen & priority alert | **Data sintetis/publik berlabel jelas**; digunakan untuk eksperimen perbandingan `TF-IDF + Logistic Regression` vs `IndoBERT`. |
| `data/knowledge_base/products_catalog.json`, `faq_pusaka_dairy.md`, `goat_milk_benefits.md` | Materi pengetahuan produk, FAQ, & edukasi nutrisi susu kambing | Disusun tim berdasarkan hasil wawancara UMKM (26 Oktober 2026) & informasi produk resmi pemilik UMKM | Hanya untuk keperluan edukasi produk non-medis pada RAG AI Chatbot; tidak mengandung data pribadi pelanggan. |

---

## 2. Ringkasan Skema Kolom Utama

### A. `intent_synthetic.csv` (Intent Classification)
- `text` (`string`): Contoh kalimat pertanyaan pelanggan dalam Bahasa Indonesia.
- `intent` (`enum`): Salah satu dari 6 kelas (`nutrition_education`, `product_package_recommendation`, `dosage_and_serving_guide`, `purchase_and_order_info`, `medical_restricted`, `out_of_context`).
- `template_family` (`string`): ID kelompok template untuk mencegah *data leakage* saat *train/test split*.
- `source` (`string`): Penanda asal data (`synthetic_template`).

### B. Data Penjualan (`sample_sales.csv` / Export Seller Center)
- `order_date` (`YYYY-MM-DD`): Tanggal transaksi.
- `product_name` (`string`): Nama varian produk susu kambing pasteurisasi beku.
- `quantity` (`integer`): Jumlah unit terjual.
- `total_price_idr` (`integer`): Total nilai transaksi dalam Rupiah.
- `channel` (`string`): Kanal marketplace (`Shopee` / `Tokopedia`).
- `buyer_region` (`string`, opsional): Wilayah/kota pembeli secara agregat (tanpa nama, alamat lengkap, atau nomor telepon).

### C. Data Ulasan (`sample_reviews.csv`)
- `review_text` (`string`): Teks ulasan pembeli (sudah dianonimkan).
- `sentiment` (`enum`): Label sentimen (`positif`, `netral`, `negatif`).
- `benefit_topic` (`string`): Topik manfaat yang disebut (mis. `tulang_sendi`, `vitalitas`, `pencernaan`, `pet_care`, `pengiriman`).

---

## 3. Cara Meregenerasi Data Lokal untuk Pengembangan
- **Intent dataset sintetis:** jalankan `python backend/scripts/generate_intent_synthetic_data.py` dari root repository.
- **Indeks RAG (setelah menempatkan file `data/knowledge_base/` secara lokal):** jalankan `python backend/scripts/ingest_knowledge_base.py`.

