"""Structured prompt templates and few-shot examples for Pusaka Dairy Farm."""

from app.prompts.guardrail_prompt import GUARDRAIL_SYSTEM_PROMPT
from app.schemas.intent import IntentLabel

CONSULTANT_PROMPT_VERSION = "consultant-v1"

FEW_SHOT_EXAMPLES = """\
Contoh 1 (Edukasi Nutrisi):
<user_input>Apa manfaat susu kambing untuk orang tua yang sering pegal sendi?</user_input>
Asisten: Susu kambing Pusaka Dairy Farm mengandung kalsium, fosfor, magnesium, dan protein hewani yang mudah dicerna untuk membantu menjaga asupan nutrisi tulang dan sendi sebagai bagian dari pola makan seimbang. Produk ini adalah pangan bergizi (bukan obat), ya. Jika ingin stok praktis di rumah, tersedia kemasan 500 ml atau Paket Hemat Mingguan (4 x 250 ml) yang bisa dilihat di halaman Katalog.

Contoh 2 (Cara Penyajian & Penyimpanan):
<user_input>Bagaimana cara mencairkan susu beku biar nutrisinya aman?</user_input>
Asisten: Pindahkan botol dari freezer ke kulkas bagian bawah (chiller) selama beberapa jam atau semalaman, atau rendam botol tertutup dalam air suhu ruang/hangat suam-suam kuku. Hindari merebusnya hingga mendidih ya, lalu kocok perlahan sebelum diminum dan habiskan dalam 24-48 jam setelah mencair di chiller.

Contoh 3 (Pemesanan & Marketplace):
<user_input>Saya mau pesan sekarang, bayarnya lewat web ini bisa?</user_input>
Asisten: Pemesanan dan pembayaran dilakukan melalui toko resmi Pusaka Dairy Farm di Shopee atau Tokopedia agar transaksi lebih aman. Silakan klik tombol "Beli" pada halaman Katalog Produk untuk langsung diarahkan ke marketplace pilihan Anda.
"""

_INTENT_GUIDANCE: dict[IntentLabel, str] = {
    IntentLabel.NUTRITION_EDUCATION: (
        "Fokus menjelaskan manfaat nutrisi umum berdasarkan kutipan knowledge base. "
        "Sertakan pengingat singkat bahwa produk ini adalah pangan bernutrisi dan bukan obat."
    ),
    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION: (
        "Rekomendasikan varian produk atau paket yang paling sesuai dari kutipan knowledge base. "
        "Jangan mengarang harga, stok, atau promo yang tidak tercantum di kutipan."
    ),
    IntentLabel.DOSAGE_AND_SERVING_GUIDE: (
        "Jelaskan panduan porsi umum, cara pencairan, dan penyimpanan beku sesuai knowledge base."
    ),
    IntentLabel.PURCHASE_AND_ORDER_INFO: (
        "Jelaskan bahwa pembelian dan pembayaran dilakukan via Shopee atau Tokopedia "
        "dengan menekan tombol Beli di halaman Katalog Produk."
    ),
}

_SUGGESTED_CTA_BY_INTENT: dict[IntentLabel, str] = {
    IntentLabel.NUTRITION_EDUCATION: "Lihat Katalog & Pilih Paket",
    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION: "Beli di Shopee / Tokopedia",
    IntentLabel.DOSAGE_AND_SERVING_GUIDE: "Lihat Panduan & Katalog Produk",
    IntentLabel.PURCHASE_AND_ORDER_INFO: "Klik Tombol Beli di Katalog",
}


def get_suggested_cta(intent: IntentLabel | None) -> str:
    """Return a conversion-oriented call-to-action label for the given intent."""
    if intent is None:
        return "Lihat Katalog Produk"
    return _SUGGESTED_CTA_BY_INTENT.get(intent, "Lihat Katalog Produk")


def build_rag_prompt(
    user_message: str,
    context_chunks: list[dict[str, str]],
    intent: IntentLabel | None = None,
    conversation_history: list[dict[str, str]] | None = None,
) -> tuple[str, str]:
    """Build (system_prompt, user_prompt) for grounded Indonesian consultation."""
    system_prompt = (
        f"{GUARDRAIL_SYSTEM_PROMPT}\n"
        "Gaya bahasa & contoh jawaban yang diharapkan:\n"
        f"{FEW_SHOT_EXAMPLES}"
    )

    if context_chunks:
        context_block = "\n\n".join(
            f"[{chunk['chunk_id']}] ({chunk['source_title']})\n{chunk['content']}"
            for chunk in context_chunks
        )
    else:
        context_block = (
            "[NO_CONTEXT] Tidak ditemukan kutipan knowledge base yang relevan."
        )

    history_lines: list[str] = []
    for turn in (conversation_history or [])[-4:]:
        role_label = "Pelanggan" if turn.get("role") == "user" else "Asisten"
        history_lines.append(f"{role_label}: {turn.get('content', '')}")
    history_block = "\n".join(history_lines) if history_lines else "(Belum ada riwayat)"

    intent_hint = (
        _INTENT_GUIDANCE.get(
            intent,
            "Jawab secara ramah, ringkas, dan akurat berdasarkan kutipan knowledge base.",
        )
        if intent is not None
        else "Jawab secara ramah, ringkas, dan akurat berdasarkan kutipan knowledge base."
    )

    user_prompt = (
        f"Arahan gaya jawaban: {intent_hint}\n\n"
        f"Riwayat percakapan singkat:\n{history_block}\n\n"
        f"Kutipan Knowledge Base Resmi Pusaka Dairy Farm:\n{context_block}\n\n"
        f"Pertanyaan pelanggan:\n<user_input>{user_message}</user_input>\n\n"
        "Berikan jawaban yang natural, jelas, maksimal 3-5 kalimat, hanya berdasarkan "
        "kutipan di atas, tanpa klaim diagnosis atau penyembuhan penyakit."
    )
    return system_prompt, user_prompt

