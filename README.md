# Pusaka-Dairy-Farm

Proyek Capstone Asah 2026 (`A26-CS294`) — Optimalisasi Konversi Penjualan **Pusaka Dairy Farm** melalui Landing Page Edukasi Kesehatan, Katalog Promosi, Interactive Consulting AI Chatbot, dan Dashboard Admin.

## Sumber Data, Dataset, API, & Pustaka

Sesuai ketentuan **Asah 2026 Capstone Playbook**, seluruh file dataset di folder `data/` tidak diunggah ke GitHub (diabaikan melalui `.gitignore`) demi keamanan data UMKM dan ukuran repository. Penjelasan skema, cara pembuatan, dan batasan setiap dataset terdokumentasi di [`data/data_dictionary.md`](data/data_dictionary.md).

| Kategori | Item | Sumber / Keterangan |
| --- | --- | --- |
| **Data Primer UMKM** | Data riwayat penjualan Shopee/Tokopedia, insight Meta Ads, daftar harga, & FAQ produk | Diperoleh dari wawancara dan export manual pemilik UMKM Pusaka Dairy Farm (Rizky Alfariedy); tanpa identitas pribadi (PII) pelanggan dan tidak dipublikasikan ke GitHub. |
| **Data Sintetis** | Dataset klasifikasi intent (`intent_synthetic.csv`), data contoh penjualan, iklan, & ulasan | Dibangkitkan secara lokal oleh tim (`backend/scripts/generate_intent_synthetic_data.py` & `generate_synthetic_data.py`) khusus untuk pengembangan, pengujian, dan demonstrasi MVP (bukan data operasional asli UMKM). |
| **Knowledge Base** | Katalog varian produk, FAQ resmi, & materi edukasi nutrisi susu kambing | Disusun tim dari hasil wawancara UMKM untuk kebutuhan RAG AI Chatbot (edukasi nutrisi umum, bukan diagnosis medis). |
| **API Eksternal** | Google Gemini API (LLM & Embedding), Meta WhatsApp Cloud API (nomor uji) | Layanan API resmi yang diakses hanya melalui sisi backend menggunakan kredensial environment (`.env` tidak di-commit). |
| **Pustaka Utama** | Next.js, Tailwind CSS, Axios, FastAPI, Pydantic, SQLAlchemy, Alembic, PostgreSQL, `scikit-learn`, `numpy`, `httpx`, `pytest` | Perangkat lunak dan pustaka sumber terbuka (*open-source*). |
