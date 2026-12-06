# Pemetaan Fitur, Tech Stack, Bonus (Side Quest), dan PIC — Pusaka Dairy Farm (`A26-CS294`)

Dokumen ini memetakan seluruh fitur dari **Project Plan (`A26-CS294`)**, **Dokumen Wawancara & Use Case UMKM**, serta **Checklist Tech Stack (Main Quest & Side Quest/Bonus)** pada arsitektur **Modular Monolith** ke struktur file repository.

---

## 1. Ringkasan Arsitektur & Anggota Tim

- **Arsitektur:** Modular Monolith (Decoupled Frontend + Modular Monolith Backend)
- **Frontend:** Next.js (App Router + TypeScript), Tailwind CSS, Modern UI Components, Axios
- **Backend:** FastAPI, Pydantic (schema validation), SQLAlchemy + Alembic, Swagger/OpenAPI (`/docs`)
- **Database:** PostgreSQL
- **Hosting & Deployment:** Render (`render.yaml` untuk Next.js `frontend/`, FastAPI `backend/`, dan Managed PostgreSQL)
- **AI / Gen-AI & Data Science:** Python (`scikit-learn`, `transformers`/IndoBERT, Time Series Forecasting, Embedding + ChromaDB/FAISS, LLM API, Pandas/NumPy)

| ID Peserta | Nama | Learning Path | Peran Utama & Fokus |
| --- | --- | --- | --- |
| `DS002B6Y1240` | Muhammad Raky Meirizal | Data Science Specialist | Data Wrangling, EDA, Dashboard Hasil Penjualan, Time Series Forecasting |
| `DS002B6Y1227` | Muhammad Rafi As Shafy | Data Science Specialist | Data Preparation, Dashboard Admin (Interaksi), Sentimen & Priority Alert, Koordinator Testing & Evaluasi |
| `FS004B6Y0385` | Cokorda Bagus Laksmana Iswara | Full Stack AI Engineer | Next.js Frontend, FastAPI Core API, PostgreSQL + Alembic, Error Prevention, Deployment |
| `AE318B6Y1845` | Andiko Ramadani | Next-Gen AI Engineer | Model Intent Classification, Perbandingan Model Sentimen, Guardrails, AI Summarizer & Weekly Report, OpenAPI/Swagger |
| `AE002B6Y0557` | Faizal Ali | Next-Gen AI Engineer | Knowledge Base, RAG Pipeline, Prompt Engineering, WhatsApp Test Integration, Panduan Pengguna |

---

## 2. Pemetaan 20 Fitur Project Plan (Wajib & Tambahan)

| No | Fitur / Hasil Kerja | Status | PIC | Tech Stack | Frontend (`frontend/`) | Backend API & Service (`backend/app/`) | PostgreSQL Models (`backend/app/models/`) | Data / Notebook / Kontrak / Docs |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| 1 | **Landing Page UMKM** | Wajib | Cokorda | Next.js (App Router), TypeScript, Tailwind CSS | `src/app/(customer)/page.tsx`, `src/app/(customer)/layout.tsx`, `src/components/layout/Navbar.tsx`, `src/components/layout/Footer.tsx` | — | — | `frontend/public/assets/` |
| 2 | **Interactive Consulting AI Chatbot** | Wajib | Andiko, Faizal | FastAPI, Pydantic, RAG (Embedding + ChromaDB/FAISS), Intent Classifier (`>= 4` kelas), LLM API | `src/components/chatbot/ChatWidget.tsx`, `src/components/chatbot/ChatMessage.tsx`, `src/components/chatbot/QuickPromptChips.tsx`, `src/services/chatbotService.ts`, `src/types/chat.ts` | `api/v1/chat.py`, `api/v1/intent.py`, `schemas/chat.py`, `schemas/intent.py`, `services/ai/intent_classifier.py`, `services/ai/embedding_service.py`, `services/ai/vector_store.py`, `services/ai/rag_service.py`, `services/ai/llm_client.py`, `prompts/consultant_prompt.py` | `chat_history.py` | `data/knowledge_base/*`, `backend/scripts/ingest_knowledge_base.py`, `notebooks/gen-ai/01_preprocessing_and_class_balance.ipynb`, `notebooks/gen-ai/02_intent_classification_comparison.ipynb`, `contracts/examples/chatbot/*` |
| 3 | **Dashboard Admin** (statistik visitor, chat, klik Beli, CTR) | Wajib | Rafi | Next.js, TypeScript, Tailwind CSS, Axios, FastAPI, Pydantic, PostgreSQL | `src/app/admin/page.tsx`, `src/app/admin/login/page.tsx`, `src/components/layout/AdminSidebar.tsx`, `src/components/dashboard/StatCard.tsx`, `src/components/dashboard/InteractionChart.tsx`, `src/components/feedback/EmptyState.tsx`, `src/services/trackingService.ts`, `src/types/tracking.ts` | `api/v1/auth.py`, `api/v1/tracking.py`, `schemas/auth.py`, `schemas/tracking.py`, `services/core/auth_service.py`, `services/core/tracking_service.py`, `core/security.py` | `admin_user.py`, `interaction.py` | `contracts/examples/tracking/*` |
| 4 | **Dashboard Hasil Penjualan** (insight demografi, intensitas, tren & upload CSV/Excel) | Wajib | Raky | Next.js, Axios, FastAPI, Pydantic, Pandas/OpenPyXL, PostgreSQL | `src/app/admin/penjualan/page.tsx`, `src/components/dashboard/SalesChart.tsx`, `src/components/dashboard/CsvUploader.tsx`, `src/services/salesService.ts`, `src/types/sales.ts` | `api/v1/sales.py`, `schemas/sales.py`, `services/ml/sales_validator.py`, `services/ml/sales_processor.py` | `sales_record.py` | `notebooks/data-science/02_exploratory_data_analysis_sales_ads.ipynb`, `contracts/examples/sales/sales_summary_response.json` |
| 5 | **Data Processing & Preparation** (+ cadangan synthetic data) | Wajib | Raky, Rafi | Python, Pandas, NumPy, Jupyter Notebook, Alembic | — | `backend/scripts/generate_synthetic_data.py`, `backend/scripts/seed_db.py` | `backend/alembic/` | `notebooks/data-science/01_data_gathering_assessing_cleaning.ipynb`, `data/data_dictionary.md`, `data/raw/`, `data/processed/`, `data/synthetic/*` |
| 6 | **Deployment** (web responsif online) | Wajib | Cokorda | Docker, Docker Compose, **Render** (`render.yaml` untuk FE Next.js, BE FastAPI, & PostgreSQL) | `frontend/Dockerfile`, `frontend/.dockerignore`, `frontend/.env.example`, `frontend/next.config.mjs` | `backend/Dockerfile`, `backend/.dockerignore`, `backend/.env.example`, `api/v1/health.py`, `core/database.py`, `alembic.ini` | Seluruh `backend/app/models/*` | `render.yaml`, `docker-compose.yml`, `.env.example`, `.gitignore` |
| 7 | **Halaman Panduan Pengguna** (+ panduan update knowledge base) | Wajib | Faizal | Next.js, Markdown Documentation | `src/app/(customer)/panduan/page.tsx` | — | — | `docs/user-guide.md`, `README.md` |
| 8 | **Testing & Evaluation** | Wajib | Semua Anggota (Koord: Rafi) | Pytest, FastAPI TestClient, Manual E2E & Mobile Testing | — | `backend/tests/conftest.py`, `backend/tests/test_catalog_tracking.py`, `backend/tests/test_chat_guardrails.py`, `backend/tests/test_intent.py`, `backend/tests/test_sales_forecast.py`, `backend/tests/test_sentiment_alert.py` | — | `backend/scripts/evaluate_out_of_context.py`, `docs/testing-and-evaluation.md`, `docs/umkm-demo-feedback.md` |
| 9 | **Forecasting Penjualan** (Time Series) | Tambahan | Raky | Python Time Series (`statsmodels` / `prophet` / `scikit-learn`), FastAPI, Pydantic, Chart UI | `src/components/dashboard/ForecastChart.tsx` (di `src/app/admin/penjualan/page.tsx`) | `api/v1/forecast.py`, `schemas/forecast.py`, `services/ml/forecasting_service.py` | `sales_record.py` | `notebooks/data-science/03_sales_forecasting_timeseries.ipynb`, `contracts/examples/sales/forecast_response.json` |
| 10 | **Customer Services Page** | Tambahan | Cokorda | Next.js, Tailwind CSS | `src/app/(customer)/customer-service/page.tsx` | — | — | — |
| 11 | **Halaman Katalog Produk** (info produk, harga, tombol "Beli" ke Shopee/Tokopedia) | Tambahan | Cokorda | Next.js, Axios, FastAPI, Pydantic, PostgreSQL | `src/app/(customer)/katalog/page.tsx`, `src/components/catalog/ProductCard.tsx`, `src/components/catalog/ProductFilter.tsx`, `src/components/catalog/MarketplaceBuyButton.tsx`, `src/services/catalogService.ts`, `src/types/catalog.ts` | `api/v1/catalog.py`, `schemas/catalog.py`, `services/core/catalog_service.py` | `product.py` | `contracts/examples/catalog/*` |
| 12 | **Halaman Edukasi Manfaat Produk** | Tambahan | Cokorda, Faizal (konten) | Next.js, Tailwind CSS, Markdown Knowledge Base | `src/app/(customer)/edukasi/page.tsx` | — | — | `data/knowledge_base/goat_milk_benefits.md` |
| 13 | **Etalase Sentimen Testimoni Pelanggan** (`TF-IDF + LR` vs `IndoBERT`) | Tambahan | Rafi, Andiko | `scikit-learn` (TF-IDF + LR), Transformers (IndoBERT), FastAPI, PostgreSQL, Next.js | `src/app/admin/sentimen/page.tsx`, `src/components/sentiment/TestimonialCard.tsx`, `src/components/sentiment/SentimentFilter.tsx`, `src/services/sentimentService.ts`, `src/types/sentiment.ts` | `api/v1/sentiment.py`, `schemas/sentiment.py`, `services/core/review_service.py`, `services/ml/sentiment_service.py` | `review.py` | `notebooks/gen-ai/03_sentiment_tfidf_lr_vs_indobert.ipynb`, `contracts/examples/sentiment/sentiment_showcase_response.json` |
| 14 | **Deteksi & Priority Alert Ulasan Negatif** | Tambahan | Rafi | Python NLP Rules/Classifier, FastAPI, PostgreSQL, Next.js Alert UI | `src/components/sentiment/PriorityAlertBanner.tsx` | `api/v1/sentiment.py`, `services/ml/priority_alert_service.py` | `review.py` | `contracts/examples/sentiment/priority_alerts_response.json` |
| 15 | **Prompt Input Constraint** | Tambahan | Andiko | Python Guardrails, Structured Prompting, FastAPI | — | `services/ai/guardrails.py`, `prompts/guardrail_prompt.py`, `backend/scripts/evaluate_out_of_context.py` | — | `backend/tests/test_chat_guardrails.py` |
| 16 | **Dokumentasi API** (Swagger/OpenAPI) | Tambahan | Andiko | FastAPI OpenAPI / Swagger UI (`/docs`), YAML Contract | — | `backend/app/main.py`, `backend/app/api/v1/router.py` | — | `contracts/openapi.yaml`, `docs/api-documentation.md` |
| 17 | **Error Prevention** (input invalid, timeout, kuota LLM habis, empty state) | Tambahan | Cokorda, Andiko | Next.js Error Boundary, Axios Interceptors, FastAPI Exception Handlers, Pydantic | `src/app/error.tsx`, `src/app/not-found.tsx`, `src/components/feedback/LoadingState.tsx`, `src/components/feedback/ErrorAlert.tsx`, `src/services/api.ts` | `core/exceptions.py`, `core/middleware.py`, `schemas/common.py` | — | — |
| 18 | **AI Summarizer Tren Pertanyaan Customer** | Tambahan | Andiko, Faizal | LLM API, FastAPI, PostgreSQL, Next.js | `src/app/admin/laporan/page.tsx`, `src/services/reportService.ts`, `src/types/report.ts` | `api/v1/reports.py`, `schemas/report.py`, `services/ai/summarizer_service.py`, `prompts/summarizer_prompt.py` | `chat_history.py`, `weekly_report.py` | `contracts/examples/reports/faq_trends_response.json` |
| 19 | **AI Generator Laporan Performa Mingguan** | Tambahan | Andiko, Rafi | LLM API, FastAPI, PostgreSQL, Next.js | `src/app/admin/laporan/page.tsx`, `src/services/reportService.ts`, `src/types/report.ts` | `api/v1/reports.py`, `services/ai/weekly_report_service.py`, `prompts/weekly_report_prompt.py` | `weekly_report.py` | `contracts/examples/reports/weekly_report_response.json` |
| 20 | **WhatsApp Test Integration** | Tambahan | Faizal | WhatsApp Cloud API (test number), FastAPI Webhook | — | `api/v1/whatsapp.py`, `schemas/whatsapp.py`, `services/ai/whatsapp_service.py` | — | — |

---

## 3. Pemetaan Checklist Tech Stack: Main Quest (Wajib) & Side Quest (Bonus)

> **Status saat ini:** Seluruh poin di bawah sudah memiliki **wadah file & struktur folder yang siap diimplementasikan** (file kode masih berupa placeholder kosong 0-byte sebelum tim memulai coding).

### A. Front-End & Back-End (Full-Stack)

| Kategori | Item Checklist Tech Stack | Tech Stack yang Dipakai | PIC | Status Struktur | Lokasi File di Repository |
| --- | --- | --- | --- | --- | --- |
| **Main Quest** | Menyelesaikan 1 masalah UMKM jelas untuk pengguna spesifik | Next.js + FastAPI + PostgreSQL | Cokorda | ✅ Siap | `frontend/src/app/(customer)/page.tsx`, `frontend/src/app/admin/page.tsx` |
| **Main Quest** | Minimal 2 fitur utama yang menjawab masalah | Landing Page + Katalog, AI Chatbot, Dashboard Admin | Cokorda, Andiko, Faizal, Rafi | ✅ Siap | `frontend/src/app/(customer)/page.tsx`, `frontend/src/components/chatbot/ChatWidget.tsx`, `frontend/src/app/admin/page.tsx` |
| **Main Quest** | Merespons aksi pengguna sesuai input | Next.js + Axios + FastAPI | Cokorda | ✅ Siap | `frontend/src/services/*.ts`, `backend/app/api/v1/*.py` |
| **Main Quest** | Umpan balik jelas (berhasil, gagal, sedang diproses) | React State + Tailwind UI | Cokorda | ✅ Siap | `frontend/src/components/feedback/LoadingState.tsx`, `EmptyState.tsx`, `ErrorAlert.tsx` |
| **Main Quest** | Mudah digunakan pelaku UMKM dengan panduan jelas | Next.js + Markdown Guide | Faizal, Cokorda | ✅ Siap | `frontend/src/app/(customer)/panduan/page.tsx`, `docs/user-guide.md` |
| **Main Quest** | Dapat diakses publik online via browser termasuk ponsel | Responsive Web (Next.js) + FastAPI di **Render** | Cokorda | ✅ Siap | `render.yaml`, `frontend/Dockerfile`, `backend/Dockerfile`, `docker-compose.yml` |
| **Side Quest (Bonus)** | FE dan BE terpisah (*decoupled*) via networking calls | Next.js (`frontend/`) + FastAPI (`backend/`) | Cokorda | ✅ Siap | `frontend/src/services/api.ts`, `backend/app/main.py` |
| **Side Quest (Bonus)** | Module bundler untuk proyek Frontend | Next.js (Webpack / Turbopack) | Cokorda | ✅ Siap | `frontend/next.config.mjs`, `frontend/package.json` |
| **Side Quest (Bonus)** | RESTful API mengikuti URL konvensi (`/api/v1/resource`) | **Adaptasi:** FastAPI `/api/v1/...` (mengganti Express sesuai kesepakatan tim) | Cokorda | ⚠️ Adaptasi Framework | `backend/app/api/v1/router.py`, `backend/app/api/v1/*.py` |
| **Side Quest (Bonus)** | CSS Framework & Modern UI Components | Tailwind CSS + UI Components (`ui/`) | Cokorda | ✅ Siap | `frontend/tailwind.config.ts`, `frontend/postcss.config.mjs`, `frontend/src/components/ui/` |
| **Side Quest (Bonus)** | Manajemen networking calls menggunakan Axios | Axios | Cokorda | ✅ Siap | `frontend/src/services/api.ts`, `frontend/src/services/*.ts` |
| **Side Quest (Bonus)** | Penyimpanan data persisten & riwayat hasil inferensi Gen AI | PostgreSQL + SQLAlchemy + Alembic | Cokorda | ✅ Siap | `backend/app/core/database.py`, `backend/app/models/*.py`, `backend/alembic/` |
| **Side Quest (Bonus)** | Layanan Gen AI diakses lewat Backend (API key aman di server) | FastAPI (`services/ai/llm_client.py`) | Cokorda, Andiko, Faizal | ✅ Siap | `backend/app/api/v1/chat.py`, `backend/app/services/ai/llm_client.py` |
| **Side Quest (Bonus)** | Hasil tim DS (dasbor, prediksi, rekomendasi) tampil di web | Next.js Admin Pages + Chart Components | Cokorda, Raky, Rafi | ✅ Siap | `frontend/src/app/admin/penjualan/page.tsx`, `sentimen/page.tsx`, `laporan/page.tsx` |
| **Side Quest (Bonus)** | Schema Validation & penanganan kegagalan aplikasi/AI | **Pydantic** (setara Joi di Python) + Global Exception Handler | Cokorda, Andiko | ✅ Siap | `backend/app/schemas/*.py`, `backend/app/core/exceptions.py`, `frontend/src/app/error.tsx` |
| **Side Quest (Bonus)** | App Mockup, desain responsif, Git/GitHub, Kontrak API, Deploy free tier | Figma/Mockups, Git, OpenAPI/JSON Contracts, **Render Free Tier** | Semua Anggota | ✅ Siap | `docs/mockups/`, `.gitignore`, `contracts/openapi.yaml`, `contracts/examples/`, `render.yaml` |

### B. Gen AI (Next-Gen AI Engineer)

| Kategori | Item Checklist Tech Stack | Tech Stack yang Dipakai | PIC | Status Struktur | Lokasi File di Repository |
| --- | --- | --- | --- | --- | --- |
| **Main Quest** | Menjelaskan masalah, target pengguna, kondisi awal, sumber data, & tabel perbandingan `>= 2` model di README | Markdown Documentation | Andiko, Faizal | ✅ Siap (Isi di akhir) | `README.md` |
| **Main Quest** | Membangun model AI sendiri sesuai data DS + preprocessing + perbandingan `>= 2` model/konfigurasi | Python (`scikit-learn` / `transformers`), Jupyter | Andiko | ✅ Siap | `notebooks/gen-ai/01_preprocessing_and_class_balance.ipynb`, `02_intent_classification_comparison.ipynb` |
| **Main Quest** | Fitur tambahan generatif AI via API proprietary (Gemini/ChatGPT/dll.) | LLM API (`llm_client.py`) | Faizal, Andiko | ✅ Siap | `backend/app/services/ai/llm_client.py`, `rag_service.py`, `summarizer_service.py`, `weekly_report_service.py` |
| **Main Quest** | Serving model AI via REST API (FastAPI/Flask) online | FastAPI + Pydantic | Andiko, Faizal | ✅ Siap | `backend/app/main.py`, `backend/app/api/v1/intent.py`, `chat.py`, `reports.py` |
| **Side Quest (Bonus)** | Cek & tangani *class imbalance*, augmentasi/hyperparameter tuning, uji *hold-out test* (`F1-score`) | Python ML/NLP, Jupyter | Andiko | ✅ Siap | `notebooks/gen-ai/01_preprocessing_and_class_balance.ipynb`, `02_intent_classification_comparison.ipynb` |
| **Side Quest (Bonus)** | Model tambahan: klasifikasi sentimen ulasan (`TF-IDF + LR` vs `IndoBERT`) | `scikit-learn` & HuggingFace `transformers` | Andiko, Rafi | ✅ Siap | `notebooks/gen-ai/03_sentiment_tfidf_lr_vs_indobert.ipynb`, `backend/app/services/ml/sentiment_service.py` |
| **Side Quest (Bonus)** | Sistem RAG (generation + embedding + vector DB) | Embedding Model + ChromaDB / FAISS + LLM API | Faizal | ✅ Siap | `backend/app/services/ai/embedding_service.py`, `vector_store.py`, `rag_service.py`, `backend/scripts/ingest_knowledge_base.py` |
| **Side Quest (Bonus)** | Klasifikasi intent `>= 4` kelas untuk routing alur (RAG / pembelian / keluhan) | Custom Intent Classifier + FastAPI | Andiko, Faizal | ✅ Siap | `backend/app/api/v1/intent.py`, `backend/app/services/ai/intent_classifier.py` |
| **Side Quest (Bonus)** | Prompt terstruktur (template, *few-shot*) sesuai gaya bahasa usaha | Structured Prompt Templates | Faizal, Andiko | ✅ Siap | `backend/app/prompts/consultant_prompt.py`, `guardrail_prompt.py`, `summarizer_prompt.py`, `weekly_report_prompt.py` |
| **Side Quest (Bonus)** | Membatasi chatbot tolak pertanyaan di luar konteks + uji `>= 10` pertanyaan *out-of-context* | Guardrails + Automated Eval Script | Andiko, Faizal | ✅ Siap | `backend/app/services/ai/guardrails.py`, `backend/scripts/evaluate_out_of_context.py`, `backend/tests/test_chat_guardrails.py` |
| **Side Quest (Bonus Opsional)** | SLM/LLM *open-source* di-host lokal sebagai komponen generation | Opsional di `llm_client.py` | Andiko, Faizal | ✅ Didukung (Opsional) | `backend/app/services/ai/llm_client.py` |
| **Side Quest (Bonus)** | Kontrak API, error handling input invalid/kuota/lambat, Swagger/OpenAPI, integrasi WhatsApp Cloud API | OpenAPI/Swagger, FastAPI Exceptions, WhatsApp Cloud API | Andiko, Faizal | ✅ Siap | `contracts/openapi.yaml`, `backend/app/core/exceptions.py`, `api/v1/whatsapp.py`, `services/ai/whatsapp_service.py`, `docs/api-documentation.md` |

### C. Data Science (Data Science Specialist)

| Kategori | Item Checklist Tech Stack | Tech Stack yang Dipakai | PIC | Status Struktur | Lokasi File di Repository |
| --- | --- | --- | --- | --- | --- |
| **Main Quest** | Analisis masalah UMKM, pertanyaan bisnis, & *data wrangling* (Gathering, Assessing, Cleaning) | Python, Pandas, NumPy, Jupyter | Raky, Rafi | ✅ Siap | `notebooks/data-science/01_data_gathering_assessing_cleaning.ipynb` |
| **Main Quest** | Mengolah & menganalisis data untuk menjawab pertanyaan bisnis + menyajikan rekomendasi | Python, Pandas, Matplotlib/Seaborn, Jupyter | Raky, Rafi | ✅ Siap | `notebooks/data-science/02_exploratory_data_analysis_sales_ads.ipynb` |
| **Main Quest** | Menyediakan data/hasil analisis yang siap dipakai tim lain + cara penggunaannya | CSV/JSON, Markdown Data Dictionary | Raky, Rafi | ✅ Siap | `data/data_dictionary.md`, `data/processed/`, `data/synthetic/*` |
| **Side Quest (Bonus)** | Dasbor interaktif memantau bisnis (indikator, filter, unggah file CSV/Excel, integrasi web) | Next.js Dashboard + FastAPI + Pandas | Raky, Rafi, Cokorda | ✅ Siap | `frontend/src/app/admin/page.tsx`, `admin/penjualan/page.tsx`, `CsvUploader.tsx`, `backend/app/api/v1/sales.py`, `services/ml/sales_validator.py`, `sales_processor.py` |
| **Side Quest (Bonus)** | Penyediaan data untuk model AI (format disepakati, label data dummy jelas, kamus data, split train/test aman) | Python, Synthetic Data Generator, Markdown | Raky, Rafi | ✅ Siap | `data/data_dictionary.md`, `data/synthetic/*`, `backend/scripts/generate_synthetic_data.py` |
| **Side Quest (Bonus)** | Model prediksi/forecasting + feature engineering + evaluasi di data test + perbandingan model + integrasi web | Python Time Series + FastAPI + Next.js Chart | Raky | ✅ Siap | `notebooks/data-science/03_sales_forecasting_timeseries.ipynb`, `backend/app/api/v1/forecast.py`, `services/ml/forecasting_service.py`, `frontend/src/components/dashboard/ForecastChart.tsx`, `backend/tests/test_sales_forecast.py` |

---

## 4. Batasan Scope (*Out of Scope*) yang Ditetapkan

Sesuai **Project Plan** dan **Dokumen Use Case UMKM**, fitur berikut **tidak dikerjakan**:
1. Sistem keranjang belanja, checkout, dan pembayaran mandiri (transaksi tetap diarahkan ke Shopee/Tokopedia).
2. Setting/manajemen iklan Meta Ads dan integrasi API otomatis ke Meta Ads maupun Seller Center Shopee/Tokopedia.
3. Aplikasi mobile native khusus (aplikasi dibangun sebagai web responsif berbasis browser).
4. Diagnosis atau saran medis oleh AI (AI hanya memberikan edukasi nutrisi dan informasi produk sesuai *knowledge base*).

---

## 5. Catatan Teknis Hosting di Render (Free Tier)

Karena seluruh aplikasi akan di-hosting menggunakan **Render** (`render.yaml`), perhatikan 4 hal teknis berikut sejak awal implementasi agar terhindar dari kendala saat deploy:

1. **Batas RAM 512 MB pada Render Free Instance:**
   - Render Free Web Service memiliki batas memori **512 MB RAM**. Jangan memuat PyTorch + model transformer berat (`IndoBERT` atau *sentence-transformers* lokal) langsung di dalam memory container FastAPI saat serving di Render Free karena berisiko *Out-Of-Memory (OOM)*.
   - **Solusi:** Tetap lakukan pelatihan dan perbandingan penuh `TF-IDF + Logistic Regression` vs `IndoBERT` di notebook (`notebooks/gen-ai/03_sentiment_tfidf_lr_vs_indobert.ipynb`), lalu saat serving di `backend/` gunakan **embedding via API** (mis. Gemini Embedding API) untuk RAG dan **model ringan (`scikit-learn` / ONNX)** atau **Hugging Face Inference API** untuk inferensi model berat agar pemakaian RAM tetap aman di bawah 512 MB.
2. **Filesystem Ephemeral:**
   - Disk lokal pada instance Render Free bersifat sementara (*reset* setiap restart/redeploy).
   - **Solusi:** Simpan seluruh data transaksional di **PostgreSQL**, dan pastikan indeks vector database dari `data/knowledge_base/` dibangun otomatis saat proses build/startup lewat `backend/scripts/ingest_knowledge_base.py` (atau simpan embedding vektor langsung di PostgreSQL dengan `pgvector`).
3. **Health Check, Port Dinamis, & Cold Start:**
   - Render menyuntikkan variabel lingkungan `$PORT` secara otomatis; pastikan command start FastAPI & Next.js mengikat ke `$PORT`.
   - Daftarkan `GET /api/v1/health` (`backend/app/api/v1/health.py`) sebagai *Health Check Path* di Render.
   - Layanan gratis Render akan *sleep* setelah 15 menit tidak ada trafik dan butuh **~30–50 detik** (*cold start*) saat pertama kali diakses. Sediakan loading state yang jelas di Frontend dan buka link aplikasi 1–2 menit sebelum sesi demo UMKM/Asesor.
4. **Database PostgreSQL:**
   - Dapat menggunakan **Render Managed PostgreSQL** (perhatikan masa aktif *free tier* PostgreSQL di Render adalah **30 hari** — cukup untuk periode capstone hingga demo akhir Desember) atau menghubungkan ke **Neon Free** lewat `DATABASE_URL` jika butuh persistensi lebih panjang tanpa batas 30 hari.

### Tabel Pemetaan File untuk Konfigurasi Render

| Kebutuhan Render | File yang Diatur di Repository | Keterangan Implementasi |
| --- | --- | --- |
| **1. Blueprint & Docker Build** | `render.yaml`, `frontend/Dockerfile`, `frontend/.dockerignore`, `backend/Dockerfile`, `backend/.dockerignore` | Mendefinisikan Web Service `frontend` (Next.js), Web Service `backend` (FastAPI), & PostgreSQL; memastikan file besar/cache tidak ikut di-build. |
| **2. Batas RAM 512 MB (AI/ML Serving)** | `backend/requirements.txt`, `backend/app/services/ai/embedding_service.py`, `backend/app/services/ai/intent_classifier.py`, `backend/app/services/ml/sentiment_service.py` | Pisahkan dependensi berat (`torch`/`transformers` training di `notebooks/` saja); di `backend/` pakai API embedding, `scikit-learn`/ONNX, atau Inference API agar RAM `< 512 MB`. |
| **3. Filesystem Ephemeral & Auto-Ingest Vector DB** | `backend/scripts/ingest_knowledge_base.py`, `backend/app/services/ai/vector_store.py`, `backend/app/main.py` | Bangun indeks RAG dari `data/knowledge_base/*` otomatis saat startup/build (atau simpan ke PostgreSQL `pgvector`) karena disk Render ter-reset tiap redeploy. |
| **4. Health Check, `$PORT`, CORS, & Cold Start UI** | `backend/app/api/v1/health.py`, `backend/app/main.py`, `backend/app/core/config.py`, `frontend/package.json`, `frontend/src/services/api.ts`, `frontend/src/components/feedback/LoadingState.tsx`, `frontend/src/components/feedback/ErrorAlert.tsx` | Endpoint `GET /api/v1/health` untuk Render Health Check; bind `$PORT`; atur `CORS_ORIGINS` URL frontend Render; timeout Axios & loading state ramah untuk cold start ~30–50 detik. |
| **5. Koneksi, Migrasi, & Seeding PostgreSQL** | `backend/.env.example`, `frontend/.env.example`, `.env.example`, `backend/app/core/database.py`, `backend/alembic.ini`, `backend/alembic/env.py`, `backend/scripts/seed_db.py` | Inject `DATABASE_URL` dari Render/Neon lewat env var; jalankan `alembic upgrade head` & `seed_db.py` sebelum server menerima trafik. |


---

## 6. Penjelasan Kegunaan Setiap Folder dan File di Repository

> **Catatan Konvensi:** File `__init__.py` di `backend/` menandai direktori sebagai package Python agar modul dapat diimpor antar folder. File `.gitkeep` berfungsi menjaga direktori yang masih kosong tetap terlacak di Git.

### 6.1 Root Repository

| Folder / File | Kegunaan |
| --- | --- |
| `.env.example` | Template daftar nama environment variable gabungan di tingkat root (tanpa nilai kredensial asli). |
| `.gitignore` | Daftar pola file/folder yang diabaikan Git (`.env`, `node_modules/`, `.next/`, `.venv/`, `data/raw/`, `data/processed/`, serta bobot model AI/ML berukuran besar). |
| `docker-compose.yml` | Konfigurasi orkestrasi lokal untuk menjalankan container `frontend`, `backend`, dan `postgres` bersamaan. |
| `render.yaml` | Blueprint konfigurasi deployment multi-service (Next.js, FastAPI, PostgreSQL) di platform Render. |
| `README.md` | Dokumentasi utama proyek (deskripsi masalah UMKM, cara setup & menjalankan aplikasi, tautan model AI di Google Drive, tabel evaluasi model, & hasil uji *out-of-context*). |

### 6.2 `frontend/` (Next.js App Router + TypeScript + Tailwind CSS)

| Folder / File | Kegunaan |
| --- | --- |
| `frontend/` | Direktori utama seluruh source code aplikasi web sisi client (Next.js). |
| `frontend/.env.example` | Template environment variable khusus frontend (seperti `NEXT_PUBLIC_API_BASE_URL`). |
| `frontend/.dockerignore` | Mengabaikan `node_modules/`, `.next/`, dan `.env` saat membangun Docker image frontend. |
| `frontend/Dockerfile` | Instruksi build container Next.js untuk lingkungan lokal maupun deployment Render. |
| `frontend/package.json` | Daftar dependensi npm/pnpm dan script (`dev`, `build`, `start`, `lint`) proyek Next.js. |
| `frontend/next.config.mjs` | Konfigurasi Next.js (domain gambar, rewrite/env, output build). |
| `frontend/tsconfig.json` | Konfigurasi compiler TypeScript dan path alias (`@/*`). |
| `frontend/tailwind.config.ts` | Konfigurasi tema, warna, font, dan path scanning Tailwind CSS. |
| `frontend/postcss.config.mjs` | Konfigurasi plugin PostCSS untuk memproses Tailwind CSS. |
| `frontend/public/assets/` | Penyimpanan aset statis publik berizin UMKM (logo, foto produk, banner). |
| `frontend/src/app/` | Direktori App Router Next.js yang mendefinisikan halaman dan layout berbasis rute URL. |
| `frontend/src/app/layout.tsx` | Root layout HTML/body, font global, dan wrapper seluruh aplikasi Next.js. |
| `frontend/src/app/globals.css` | Stylesheet global dan directive Tailwind (`@tailwind base/components/utilities`). |
| `frontend/src/app/error.tsx` | Error boundary halaman Next.js untuk menangani kegagalan runtime dengan pesan ramah pengguna. |
| `frontend/src/app/not-found.tsx` | Halaman 404 kustom saat rute URL tidak ditemukan. |
| `frontend/src/app/(customer)/layout.tsx` | Layout khusus halaman publik customer (memuat `Navbar`, `Footer`, dan floating `ChatWidget`). |
| `frontend/src/app/(customer)/page.tsx` | Halaman utama (**Landing Page UMKM**) untuk traffic iklan Meta Ads berisi profil & manfaat utama produk. |
| `frontend/src/app/(customer)/katalog/page.tsx` | **Halaman Katalog Produk** berisi varian produk, harga, filter, dan tombol "Beli" menuju Shopee/Tokopedia. |
| `frontend/src/app/(customer)/edukasi/page.tsx` | **Halaman Edukasi Manfaat Produk** seputar khasiat susu kambing (pernapasan/paru, tulang/sendi, jantung, vitalitas, & hewan peliharaan). |
| `frontend/src/app/(customer)/customer-service/page.tsx` | **Customer Services Page** berisi bantuan pelanggan, FAQ singkat, dan kanal kontak UMKM. |
| `frontend/src/app/(customer)/panduan/page.tsx` | **Halaman Panduan Pengguna** untuk menjelaskan cara memakai website, chatbot, dan dashboard bagi UMKM/pengguna. |
| `frontend/src/app/admin/layout.tsx` | Layout khusus panel admin (memuat `AdminSidebar` dan proteksi sesi admin). |
| `frontend/src/app/admin/login/page.tsx` | Halaman autentikasi/login untuk Pemilik UMKM masuk ke Dashboard Admin. |
| `frontend/src/app/admin/page.tsx` | **Dashboard Admin** utama yang menampilkan statistik interaksi (visitor, chat, klik Beli, CTR) serta empty state bila belum ada data. |
| `frontend/src/app/admin/penjualan/page.tsx` | **Dashboard Hasil Penjualan & Forecasting** berisi fitur upload CSV/Excel, grafik penjualan historis, demografi, dan proyeksi Time Series. |
| `frontend/src/app/admin/sentimen/page.tsx` | **Etalase Sentimen & Priority Alert** menampilkan klasifikasi ulasan pelanggan (positif/netral/negatif + topik manfaat) dan daftar prioritas ulasan negatif. |
| `frontend/src/app/admin/laporan/page.tsx` | Halaman **AI Summarizer Tren Pertanyaan** dan **AI Generator Laporan Performa Mingguan** untuk pemilik UMKM. |
| `frontend/src/components/` | Kumpulan komponen UI reusable yang dikelompokkan berdasarkan domain. |
| `frontend/src/components/layout/Navbar.tsx` | Navigasi atas responsif untuk halaman customer (mobile & desktop). |
| `frontend/src/components/layout/Footer.tsx` | Bagian bawah halaman customer berisi tautan penting dan informasi UMKM. |
| `frontend/src/components/layout/AdminSidebar.tsx` | Menu navigasi samping untuk berpindah antar halaman di Dashboard Admin. |
| `frontend/src/components/catalog/ProductCard.tsx` | Kartu tampilan produk (foto, deskripsi singkat, harga, dan tombol beli). |
| `frontend/src/components/catalog/ProductFilter.tsx` | Komponen pencarian dan penyaringan kategori/manfaat produk di katalog. |
| `frontend/src/components/catalog/MarketplaceBuyButton.tsx` | Tombol "Beli" yang mencatat event klik ke backend sebelum membuka link Shopee/Tokopedia. |
| `frontend/src/components/chatbot/ChatWidget.tsx` | Widget antarmuka chat interaktif AI Chatbot konsultasi produk. |
| `frontend/src/components/chatbot/ChatMessage.tsx` | Komponen gelembung pesan (user & bot) beserta status respons di chat. |
| `frontend/src/components/chatbot/QuickPromptChips.tsx` | Tombol saran pertanyaan cepat (FAQ) untuk memudahkan customer memulai konsultasi. |
| `frontend/src/components/dashboard/StatCard.tsx` | Kartu ringkasan metrik KPI (total visitor, jumlah chat, klik Beli, persentase konversi). |
| `frontend/src/components/dashboard/InteractionChart.tsx` | Grafik visualisasi tren interaksi pengguna harian/mingguan. |
| `frontend/src/components/dashboard/SalesChart.tsx` | Grafik visualisasi performa penjualan, produk terlaris, dan demografi pembeli. |
| `frontend/src/components/dashboard/ForecastChart.tsx` | Grafik perbandingan data penjualan historis dan hasil prediksi Time Series. |
| `frontend/src/components/dashboard/CsvUploader.tsx` | Komponen unggah file CSV/Excel penjualan beserta tampilan error validasi jika file tidak valid. |
| `frontend/src/components/sentiment/TestimonialCard.tsx` | Kartu ulasan pelanggan lengkap dengan badge sentimen dan topik manfaat produk. |
| `frontend/src/components/sentiment/SentimentFilter.tsx` | Filter ulasan berdasarkan label sentimen (positif, netral, negatif) atau topik manfaat. |
| `frontend/src/components/sentiment/PriorityAlertBanner.tsx` | Banner/daftar sorotan otomatis untuk ulasan negatif yang perlu segera ditindaklanjuti pemilik UMKM. |
| `frontend/src/components/feedback/LoadingState.tsx` | Indikator loading (termasuk saat menunggu *cold start* server Render atau respons AI). |
| `frontend/src/components/feedback/EmptyState.tsx` | Tampilan informatif *"Belum ada data"* saat statistik/data di dashboard masih kosong (bukan error). |
| `frontend/src/components/feedback/ErrorAlert.tsx` | Komponen pesan error yang jelas saat input tidak valid atau layanan backend gagal merespons. |
| `frontend/src/components/ui/` | Tempat komponen dasar modern UI (misalnya button, input, dialog dari Shadcn/Radix UI). |
| `frontend/src/services/` | Lapisan client HTTP berbasis Axios untuk memanggil endpoint FastAPI backend. |
| `frontend/src/services/api.ts` | Instance Axios terpusat (`baseURL`, timeout, auth token header, & error interceptor). |
| `frontend/src/services/catalogService.ts` | Fungsi request API katalog produk. |
| `frontend/src/services/trackingService.ts` | Fungsi kirim event interaksi (visitor, chat, klik Beli) dan ambil statistik dashboard admin. |
| `frontend/src/services/chatbotService.ts` | Fungsi kirim pesan konsultasi ke AI Chatbot dan ambil riwayat chat sesi. |
| `frontend/src/services/salesService.ts` | Fungsi upload CSV/Excel penjualan serta ambil data insight & forecasting penjualan. |
| `frontend/src/services/sentimentService.ts` | Fungsi ambil data etalase sentimen, priority alert ulasan negatif, atau uji klasifikasi ulasan baru. |
| `frontend/src/services/reportService.ts` | Fungsi trigger dan ambil ringkasan tren pertanyaan FAQ serta laporan performa mingguan. |
| `frontend/src/types/` | Definisi interface/type TypeScript agar payload frontend sinkron dengan schema Pydantic backend. |
| `frontend/src/types/catalog.ts` | Tipe data produk & respons katalog. |
| `frontend/src/types/tracking.ts` | Tipe data event interaksi & statistik dashboard admin. |
| `frontend/src/types/chat.ts` | Tipe data request/response chat, intent, dan sumber referensi RAG. |
| `frontend/src/types/sales.ts` | Tipe data ringkasan penjualan & prediksi Time Series. |
| `frontend/src/types/sentiment.ts` | Tipe data ulasan, sentimen, topik manfaat, dan priority alert. |
| `frontend/src/types/report.ts` | Tipe data tren FAQ dan laporan performa mingguan. |
| `frontend/src/hooks/` | Tempat custom React hooks (misal `useDebounce`, `useTracking`, `useChatSession`). |
| `frontend/src/lib/utils.ts` | Fungsi utilitas helper frontend (format Rupiah, format tanggal, penggabungan class Tailwind). |

### 6.3 `backend/` (Modular Monolith FastAPI + Pydantic + PostgreSQL)

| Folder / File | Kegunaan |
| --- | --- |
| `backend/` | Direktori utama backend FastAPI modular monolith (Core API, AI Chatbot, & ML Analytics). |
| `backend/.env.example` | Template environment variable backend (`DATABASE_URL`, `LLM_API_KEY`, `JWT_SECRET`, `WHATSAPP_*`, `CORS_ORIGINS`). |
| `backend/.dockerignore` | Mengabaikan `.venv/`, `__pycache__/`, `.env`, dan cache saat build Docker image backend. |
| `backend/Dockerfile` | Instruksi build container Python + FastAPI untuk lokal maupun Render. |
| `backend/requirements.txt` | Daftar library Python yang dibutuhkan untuk menjalankan backend di produksi (dijaga ringan untuk batas RAM Render). |
| `backend/alembic.ini` | File konfigurasi Alembic untuk manajemen migrasi skema tabel PostgreSQL. |
| `backend/alembic/env.py` | Script penghubung Alembic dengan `Base.metadata` SQLAlchemy dan `DATABASE_URL`. |
| `backend/alembic/versions/` | Menyimpan file riwayat versi migrasi database PostgreSQL. |
| `backend/app/main.py` | Entrypoint aplikasi FastAPI: registrasi router `/api/v1`, konfigurasi Swagger/OpenAPI (`/docs`), CORS, & exception handler. |
| `backend/app/core/` | Modul fondasi infrastruktur backend (konfigurasi, koneksi DB, keamanan, error handling). |
| `backend/app/core/config.py` | Pembacaan & validasi environment variable menggunakan Pydantic `BaseSettings`. |
| `backend/app/core/database.py` | Setup SQLAlchemy `engine`, `SessionLocal`, dan koneksi ke PostgreSQL. |
| `backend/app/core/security.py` | Utilitas hashing password admin dan pembuatan/verifikasi token JWT. |
| `backend/app/core/exceptions.py` | Handler terpusat untuk error validasi, timeout LLM, limit kuota AI (429), & error internal tanpa membocorkan stack trace. |
| `backend/app/core/middleware.py` | Middleware aplikasi seperti rate limiting dan pencatatan log request/response. |
| `backend/app/models/` | Definisi tabel PostgreSQL menggunakan SQLAlchemy ORM. |
| `backend/app/models/base.py` | Declarative `Base` dan kolom umum (mis. `id`, `created_at`, `updated_at`) untuk seluruh model tabel. |
| `backend/app/models/admin_user.py` | Tabel akun admin pemilik UMKM untuk akses Dashboard Admin. |
| `backend/app/models/product.py` | Tabel produk susu kambing (nama, varian, harga, khasiat, link Shopee & Tokopedia). |
| `backend/app/models/interaction.py` | Tabel log interaksi customer (`visitor`, `chat`, `click_buy`) untuk statistik dan perhitungan CTR. |
| `backend/app/models/chat_history.py` | Tabel riwayat percakapan & hasil inferensi AI (pertanyaan anonim, intent, jawaban, waktu respons). |
| `backend/app/models/review.py` | Tabel ulasan pelanggan beserta label sentimen, topik manfaat, dan status `is_priority_alert`. |
| `backend/app/models/sales_record.py` | Tabel rekaman data penjualan terproses hasil unggahan CSV/Excel Shopee/Tokopedia. |
| `backend/app/models/weekly_report.py` | Tabel penyimpanan riwayat laporan performa mingguan & ringkasan tren FAQ. |
| `backend/app/schemas/` | Definisi schema **Pydantic** untuk validasi request/response API dan dokumentasi otomatis Swagger/OpenAPI. |
| `backend/app/schemas/common.py` | Schema umum seperti format response error standar, status health check, dan pagination. |
| `backend/app/schemas/auth.py` | Schema request/response login admin dan payload token. |
| `backend/app/schemas/catalog.py` | Schema data produk untuk list, detail, dan filter katalog. |
| `backend/app/schemas/tracking.py` | Schema event pelacakan interaksi dan ringkasan metrik Dashboard Admin. |
| `backend/app/schemas/chat.py` | Schema input/output endpoint `/chat` (pesan, session_id, balasan, intent, & referensi). |
| `backend/app/schemas/intent.py` | Schema endpoint `/predict-intent` (input `text` dan output `intent` + `confidence`). |
| `backend/app/schemas/sales.py` | Schema hasil analisis upload CSV/Excel penjualan (demografi, intensitas, tren). |
| `backend/app/schemas/forecast.py` | Schema hasil prediksi penjualan Time Series beserta metrik evaluasinya. |
| `backend/app/schemas/sentiment.py` | Schema etalase sentimen ulasan dan daftar priority alert ulasan negatif. |
| `backend/app/schemas/report.py` | Schema output AI Summarizer tren pertanyaan dan AI Generator laporan mingguan. |
| `backend/app/schemas/whatsapp.py` | Schema payload verifikasi dan webhook pesan WhatsApp Cloud API. |
| `backend/app/api/deps.py` | Dependency injection FastAPI (`get_db` session PostgreSQL dan `get_current_admin`). |
| `backend/app/api/v1/` | Kumpulan router endpoint REST API versi 1 (`/api/v1/...`). |
| `backend/app/api/v1/router.py` | Penggabung seluruh router fitur ke prefix `/api/v1`. |
| `backend/app/api/v1/health.py` | Endpoint `GET /api/v1/health` untuk pengecekan kesiapan server & database (dipakai Render Health Check). |
| `backend/app/api/v1/auth.py` | Endpoint autentikasi login admin (`/auth/login`). |
| `backend/app/api/v1/catalog.py` | Endpoint CRUD/baca katalog produk (`/catalog`). |
| `backend/app/api/v1/tracking.py` | Endpoint pencatatan interaksi dan pengambilan statistik dashboard (`/tracking`). |
| `backend/app/api/v1/chat.py` | Endpoint konsultasi webchat AI Chatbot (`/chat`). |
| `backend/app/api/v1/intent.py` | Endpoint klasifikasi maksud pertanyaan (`/predict-intent`). |
| `backend/app/api/v1/sales.py` | Endpoint upload CSV/Excel dan pengambilan insight hasil penjualan (`/sales`). |
| `backend/app/api/v1/forecast.py` | Endpoint estimasi tren penjualan Time Series (`/forecast`). |
| `backend/app/api/v1/sentiment.py` | Endpoint etalase sentimen testimoni, klasifikasi ulasan, dan daftar priority alert (`/sentiment`). |
| `backend/app/api/v1/reports.py` | Endpoint ringkasan tren pertanyaan customer & generator laporan mingguan (`/reports`). |
| `backend/app/api/v1/whatsapp.py` | Endpoint webhook verifikasi & penerimaan pesan uji WhatsApp Cloud API (`/whatsapp`). |
| `backend/app/services/core/` | Logika bisnis inti (akses data PostgreSQL) untuk auth, katalog, tracking, dan review. |
| `backend/app/services/core/auth_service.py` | Logika verifikasi kredensial admin dan pembuatan JWT. |
| `backend/app/services/core/catalog_service.py` | Logika query dan filter daftar/detail produk dari database. |
| `backend/app/services/core/tracking_service.py` | Logika penyimpanan event interaksi dan agregasi statistik dashboard (termasuk handle data kosong). |
| `backend/app/services/core/review_service.py` | Logika penyimpanan dan filter ulasan pelanggan beserta status tindak lanjut alert. |
| `backend/app/services/ai/` | Modul layanan Generative AI, RAG, Guardrails, & WhatsApp. |
| `backend/app/services/ai/guardrails.py` | Validasi input prompt (tolak input kosong, terlalu panjang, di luar topik usaha, & larangan diagnosis medis). |
| `backend/app/services/ai/intent_classifier.py` | Loader & inferensi model klasifikasi intent (`>= 4` kelas) untuk mengarahkan alur chatbot. |
| `backend/app/services/ai/embedding_service.py` | Pembangkit vektor embedding teks untuk dokumen knowledge base dan query user. |
| `backend/app/services/ai/vector_store.py` | Pengelola penyimpanan dan pencarian kemiripan vektor (ChromaDB/FAISS/pgvector). |
| `backend/app/services/ai/rag_service.py` | Orkestrator utama RAG: guardrails -> intent -> retrieval knowledge base -> LLM generation. |
| `backend/app/services/ai/llm_client.py` | Klien pemanggil LLM API (Gemini/OpenAI/Groq) beserta timeout, retry, dan error handling kuota. |
| `backend/app/services/ai/summarizer_service.py` | Layanan AI Summarizer untuk merangkum topik pertanyaan yang paling sering muncul dari chat anonim. |
| `backend/app/services/ai/weekly_report_service.py` | Layanan AI Generator laporan performa mingguan dari gabungan data penjualan, interaksi, klik beli, & FAQ. |
| `backend/app/services/ai/whatsapp_service.py` | Pengelola parsing webhook & pengiriman balasan ke nomor uji WhatsApp Cloud API. |
| `backend/app/services/ml/` | Modul layanan Data Science & Machine Learning untuk analitik dashboard. |
| `backend/app/services/ml/sales_validator.py` | Validasi file upload CSV/Excel (cek file kosong, kolom wajib hilang, dan format tanggal salah). |
| `backend/app/services/ml/sales_processor.py` | Pembersihan & agregasi insight penjualan (demografi pembeli, intensitas pembelian, produk terlaris, tren). |
| `backend/app/services/ml/forecasting_service.py` | Pipeline inferensi model Time Series untuk estimasi tren penjualan periode berikutnya. |
| `backend/app/services/ml/sentiment_service.py` | Inferensi klasifikasi sentimen ulasan (`positif`, `netral`, `negatif`) dan ekstraksi topik manfaat produk. |
| `backend/app/services/ml/priority_alert_service.py` | Deteksi otomatis ulasan negatif sebagai daftar prioritas tindak lanjut pemilik UMKM. |
| `backend/app/prompts/` | Kumpulan template prompt terstruktur (*system instruction* & *few-shot*). |
| `backend/app/prompts/consultant_prompt.py` | Prompt utama chatbot konsultasi produk & khasiat dengan gaya bahasa ramah sesuai UMKM. |
| `backend/app/prompts/guardrail_prompt.py` | Template pesan penolakan sopan untuk pertanyaan di luar konteks dan batasan medis. |
| `backend/app/prompts/summarizer_prompt.py` | Prompt untuk merangkum tren topik pertanyaan customer dari percakapan anonim. |
| `backend/app/prompts/weekly_report_prompt.py` | Prompt untuk menyusun narasi laporan performa mingguan bagi pemilik UMKM. |
| `backend/app/models_store/` | Folder penyimpanan lokal file bobot model terlatih (di-ignore Git agar ukuran repo <= 200 MB). |
| `backend/scripts/` | Kumpulan script CLI utilitas backend. |
| `backend/scripts/seed_db.py` | Script pengisian data awal (akun admin & katalog produk awal) ke PostgreSQL. |
| `backend/scripts/ingest_knowledge_base.py` | Script memproses file `data/knowledge_base/` menjadi vector embeddings ke vector store. |
| `backend/scripts/evaluate_out_of_context.py` | Script pengujian otomatis minimal 10 pertanyaan *out-of-context* untuk laporan dokumentasi README. |
| `backend/scripts/generate_synthetic_data.py` | Script pembangkit dataset sintetis (penjualan, insight iklan, ulasan) untuk pengembangan & demo. |
| `backend/tests/` | Suite automated testing menggunakan Pytest. |
| `backend/tests/conftest.py` | Konfigurasi fixture Pytest (test database, FastAPI `TestClient`, mock dependencies). |
| `backend/tests/test_catalog_tracking.py` | Pengujian endpoint katalog produk dan pencatatan interaksi (visitor, chat, klik Beli). |
| `backend/tests/test_chat_guardrails.py` | Pengujian endpoint chat, input kosong, teks sangat panjang, pertanyaan di luar topik, dan batasan medis. |
| `backend/tests/test_intent.py` | Pengujian endpoint `POST /predict-intent` dan validasi output kelas intent. |
| `backend/tests/test_sales_forecast.py` | Pengujian upload CSV valid/rusak (kosong, kolom hilang, tanggal salah) dan endpoint forecasting. |
| `backend/tests/test_sentiment_alert.py` | Pengujian klasifikasi sentimen (positif/netral/negatif) dan kemunculan ulasan negatif di priority alert. |

### 6.4 `contracts/` (Kontrak API Lintas Tim)

| Folder / File | Kegunaan |
| --- | --- |
| `contracts/` | Sumber acuan tunggal struktur request/response API agar Frontend, AI, & DS bisa bekerja paralel. |
| `contracts/openapi.yaml` | Spesifikasi kontrak API formal dalam format OpenAPI/Swagger. |
| `contracts/examples/catalog/product_list_response.json` | Contoh response JSON daftar produk katalog. |
| `contracts/examples/catalog/product_detail_response.json` | Contoh response JSON detail produk tunggal. |
| `contracts/examples/tracking/interaction_event_request.json` | Contoh payload JSON pencatatan event interaksi (`visitor`, `chat`, `click_buy`). |
| `contracts/examples/tracking/interaction_stats_response.json` | Contoh response JSON agregasi metrik Dashboard Admin. |
| `contracts/examples/chatbot/chat_request.json` | Contoh payload JSON pengiriman pesan chat ke AI Chatbot. |
| `contracts/examples/chatbot/chat_response.json` | Contoh response JSON balasan chatbot beserta intent & rekomendasi produk. |
| `contracts/examples/chatbot/predict_intent_request.json` | Contoh payload JSON uji klasifikasi intent (`{"text": "..."}`). |
| `contracts/examples/chatbot/predict_intent_response.json` | Contoh response JSON hasil klasifikasi intent & skor confidence. |
| `contracts/examples/sales/sales_summary_response.json` | Contoh response JSON ringkasan hasil analisis penjualan. |
| `contracts/examples/sales/forecast_response.json` | Contoh response JSON hasil prediksi Time Series penjualan. |
| `contracts/examples/sentiment/sentiment_showcase_response.json` | Contoh response JSON etalase testimoni beserta label sentimen & topik manfaat. |
| `contracts/examples/sentiment/priority_alerts_response.json` | Contoh response JSON daftar ulasan negatif prioritas tindak lanjut. |
| `contracts/examples/reports/faq_trends_response.json` | Contoh response JSON ringkasan tren pertanyaan customer. |
| `contracts/examples/reports/weekly_report_response.json` | Contoh response JSON laporan performa mingguan UMKM. |

### 6.5 `data/` (Dataset & Knowledge Base)

| Folder / File | Kegunaan |
| --- | --- |
| `data/` | Direktori pengelolaan seluruh dataset dan materi pengetahuan produk. |
| `data/data_dictionary.md` | Kamus data: penjelasan setiap kolom, tipe data, sumber/cara pembuatan dataset, dan batasan penggunaannya. |
| `data/raw/` | Penyimpanan lokal data mentah export asli Shopee/Tokopedia/Meta Ads (otomatis di-ignore Git demi kerahasiaan data UMKM). |
| `data/processed/` | Penyimpanan lokal dataset bersih hasil *data wrangling* dan *train-test split* (di-ignore Git). |
| `data/synthetic/sample_sales.csv` | Contoh dataset penjualan sintetis untuk testing upload CSV dan pengembangan dashboard tanpa data sensitif asli. |
| `data/synthetic/sample_ads_insights.csv` | Contoh dataset insight klik/CTR Meta Ads sintetis. |
| `data/synthetic/sample_reviews.csv` | Contoh dataset ulasan pelanggan sintetis untuk pengujian analisis sentimen & priority alert. |
| `data/knowledge_base/products_catalog.json` | Data terstruktur katalog produk, varian, & harga Pusaka Dairy Farm untuk referensi RAG & seeding. |
| `data/knowledge_base/faq_pusaka_dairy.md` | Dokumen daftar pertanyaan yang sering diajukan customer (FAQ) beserta jawaban resmi UMKM. |
| `data/knowledge_base/goat_milk_benefits.md` | Dokumen edukasi khasiat & cara konsumsi susu kambing pasteurisasi beku (sumber konten Halaman Edukasi & RAG). |

### 6.6 `notebooks/` (Eksperimen Data Science & Pelatihan Model AI)

| Folder / File | Kegunaan |
| --- | --- |
| `notebooks/data-science/01_data_gathering_assessing_cleaning.ipynb` | Notebook tahapan lengkap *data wrangling* (Gathering, Assessing, Cleaning) beserta dokumentasi penanganannya. |
| `notebooks/data-science/02_exploratory_data_analysis_sales_ads.ipynb` | Notebook EDA penjualan & insight Meta Ads untuk menjawab pertanyaan bisnis UMKM. |
| `notebooks/data-science/03_sales_forecasting_timeseries.ipynb` | Notebook feature engineering, pembagian kronologis train/test, pelatihan, dan evaluasi model Time Series Forecasting. |
| `notebooks/gen-ai/01_preprocessing_and_class_balance.ipynb` | Notebook preprocessing teks dan pemeriksaan/penanganan *class imbalance* dataset sebelum pelatihan model. |
| `notebooks/gen-ai/02_intent_classification_comparison.ipynb` | Notebook pelatihan, hyperparameter tuning/augmentasi, dan perbandingan `>= 2` model/konfigurasi Intent Classification. |
| `notebooks/gen-ai/03_sentiment_tfidf_lr_vs_indobert.ipynb` | Notebook pelatihan dan perbandingan model klasifikasi sentimen `TF-IDF + Logistic Regression` vs `IndoBERT` dengan metrik `F1-score`. |

### 6.7 `docs/` (Dokumentasi Teknis, Pengujian, & Demo UMKM)

| Folder / File | Kegunaan |
| --- | --- |
| `docs/architecture.md` | Penjelasan arsitektur Modular Monolith, alur data antar komponen, dan skema database. |
| `docs/api-documentation.md` | Panduan penggunaan endpoint API dan cara mencoba Swagger/OpenAPI. |
| `docs/feature-and-techstack-mapping.md` | Dokumen ini: pemetaan fitur Project Plan, checklist Tech Stack/Bonus, PIC, konfigurasi Render, dan fungsi tiap file/folder. |
| `docs/user-guide.md` | Panduan penggunaan aplikasi web, Dashboard Admin, serta cara memperbarui *knowledge base* AI Chatbot bagi pemilik UMKM. |
| `docs/testing-and-evaluation.md` | Dokumentasi skenario dan hasil pengujian fungsional, API, model AI, & end-to-end. |
| `docs/umkm-demo-feedback.md` | Catatan hasil demonstrasi aplikasi ke PIC UMKM beserta ringkasan feedback dan tindak lanjut perbaikan. |
| `docs/mockups/` | Penyimpanan gambar/tautan wireframe atau App Mockup desain UI sebelum tahap coding. |
