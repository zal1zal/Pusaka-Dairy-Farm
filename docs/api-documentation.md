# Dokumentasi API — Pusaka Dairy Farm (`A26-CS294`)

Spesifikasi OpenAPI lengkap berada di [`contracts/openapi.yaml`](../contracts/openapi.yaml) dan dapat dicoba secara interaktif melalui **Swagger UI** di `/docs` saat server FastAPI berjalan.

---

## 1. Daftar Endpoint AI yang Sudah Aktif

| Method | Endpoint | Deskripsi | Contoh Payload |
| --- | --- | --- | --- |
| `POST` | `/api/v1/intent/predict` | Mengklasifikasikan maksud pertanyaan pelanggan ke 6 kelas intent (`nutrition_education`, `product_package_recommendation`, `dosage_and_serving_guide`, `purchase_and_order_info`, `medical_restricted`, `out_of_context`). | `contracts/examples/chatbot/predict_intent_*.json` |
| `POST` | `/api/v1/chat` | Konsultasi AI Chatbot berbasis RAG (Guardrails 4 lapis -> Intent Classifier -> Vector Retrieval -> Gemini LLM / Fallback -> Post-LLM Scan). | `contracts/examples/chatbot/chat_*.json` |
| `POST` | `/api/v1/sentiment/predict` | Mengklasifikasikan 1 ulasan pelanggan (`positive`/`neutral`/`negative`), mengekstrak `benefit_topics`, serta menandai `is_showcase_candidate` dan `is_priority_alert`. | `contracts/examples/sentiment/predict_request.json` |
| `POST` | `/api/v1/sentiment/batch` | Mengklasifikasikan sekumpulan ulasan pelanggan sekaligus (1–100 item) untuk proses batch admin. | — |
| `GET` | `/api/v1/sentiment/showcase` | Mengambil daftar testimoni positif terkurasi (`confidence >= 0.65`) untuk halaman utama. | `contracts/examples/sentiment/showcase_response.json` |
| `GET` | `/api/v1/sentiment/priority-alerts` | Mengambil daftar ulasan negatif / indikasi kerusakan *cold-chain* & kemasan yang butuh tindak lanjut cepat. | `contracts/examples/sentiment/priority_alerts_response.json` |
| `POST` | `/api/v1/reports/question-trends` | Meringkas distribusi topik & tren pertanyaan pelanggan anonim beserta rekomendasi FAQ/marketing. | `contracts/examples/reports/faq_trends_response.json` |
| `POST` | `/api/v1/reports/weekly-performance` | Menghasilkan laporan performa mingguan berdasarkan KPI terkunci (metrik `null` tetap dilaporkan belum tersedia). | `contracts/examples/reports/weekly_report_response.json` |
| `GET` | `/api/v1/whatsapp/webhook` | Verifikasi webhook WhatsApp Cloud API (`hub.mode`, `hub.verify_token`, `hub.challenge`). | — |
| `POST` | `/api/v1/whatsapp/webhook` | Menerima pesan teks dari nomor uji WhatsApp Cloud API dan meneruskannya ke pipeline RAG. | — |
| `POST` | `/api/v1/telegram/webhook` | Menerima update pesan Telegram Bot (`@BotFather`) dan membalas otomatis melalui pipeline RAG + Gemini. | — |

---

## 2. Format Response & Kode Error Standar

Seluruh endpoint AI menggunakan amplop respons seragam (`ApiResponse[T]` dan `ErrorResponse` dari `backend/app/schemas/common.py`):

- **`200 OK`:** `{ "data": { ... }, "meta": { "request_id": "...", "latency_ms": 120.5, "fallback_used": false, "model_version": "..." } }`
- **`422 Unprocessable Entity`:** Input tidak valid menurut schema Pydantic (`extra="forbid"`, panjang karakter melebihi batas, atau rentang tanggal terbalik).
- **`429 Too Many Requests`:** Kuota/rate limit API LLM terlampaui (`code: "LLM_QUOTA_EXCEEDED"`).
- **`503 Service Unavailable`:** Layanan AI atau file data model sementara tidak tersedia (`code: "LLM_TIMEOUT"` / `"SERVICE_UNAVAILABLE"`).

---

## 3. Cara Menjalankan Swagger UI Secara Lokal

Dari folder `backend/` (dengan `.venv` aktif):

```powershell
$env:PYTHONPATH="."
python -c "import uvicorn; from fastapi import FastAPI; from app.api.v1 import chat, intent, reports, sentiment, telegram, whatsapp; app = FastAPI(title='Pusaka Dairy Farm AI API'); app.include_router(intent.router); app.include_router(chat.router); app.include_router(sentiment.router); app.include_router(reports.router); app.include_router(whatsapp.router); app.include_router(telegram.router); uvicorn.run(app, host='127.0.0.1', port=8000)"
```

Buka browser ke `http://127.0.0.1:8000/docs` untuk mencoba seluruh endpoint secara langsung.

