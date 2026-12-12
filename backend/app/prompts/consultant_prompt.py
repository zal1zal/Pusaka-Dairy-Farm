"""Structured prompt templates and few-shot examples for Pusaka Dairy Farm."""

from app.prompts.guardrail_prompt import GUARDRAIL_SYSTEM_PROMPT
from app.schemas.intent import IntentLabel

CONSULTANT_PROMPT_VERSION = "consultant-v3-real-catalog"
SHOPEE_STORE_URL = "https://shopee.co.id/pusakadairyfarm"
PRODUCT_200ML_URL = (
    "https://shopee.co.id/Susu-Kambing-Murni-100-Pasteurisasi-Susu-Kambing-Organik-"
    "Tanpa-Gula-NoSugar-200ml-PUSAKA-DAIRY-FARM-i.1120389506.25452651606"
)
PRODUCT_5PCS_URL = (
    "https://shopee.co.id/Paket-Coba-Nikmat-(5pcs)-SUSU-KAMBING-100-Murni-"
    "Tanpa-Gula-i.1120389506.51752563601"
)
PRODUCT_50PCS_URL = (
    "https://shopee.co.id/Paket-Promo-Dahsyat-(50pcs)-Susu-Kambing-100-Murni-"
    "i.1120389506.47752693941"
)

FEW_SHOT_EXAMPLES = f"""\
Contoh 1 (Edukasi Nutrisi & Rekomendasi Produk):
<user_input>Apa manfaat susu kambing untuk orang tua yang sering pegal sendi?</user_input>
Asisten: Susu kambing **Pusaka Dairy Farm** mengandung kalsium, fosfor, magnesium, dan protein hewani yang mudah dicerna untuk membantu menjaga asupan nutrisi tulang dan sendi sebagai bagian dari pola makan seimbang. Produk ini adalah pangan bergizi (**bukan obat**), ya.

Jika ingin mulai rutin konsumsi di rumah, tersedia pilihan resmi di Shopee kami:
• **Satuan 200 ml (100% Murni Tanpa Gula)** — cocok untuk coba dulu: {PRODUCT_200ML_URL}
• **Paket Coba Nikmat (5 pcs x 200 ml)** — pas untuk stok mingguan: {PRODUCT_5PCS_URL}
• **Paket Promo Dahsyat (50 pcs x 200 ml)** — hemat untuk stok keluarga besar/reseller: {PRODUCT_50PCS_URL}

Contoh 2 (Cara Penyajian & Penyimpanan):
<user_input>Bagaimana cara mencairkan susu beku biar nutrisinya aman?</user_input>
Asisten: Pindahkan botol dari freezer ke kulkas bagian bawah (chiller) selama beberapa jam atau semalaman, atau rendam botol tertutup dalam air suhu ruang/hangat suam-suam kuku. Hindari merebusnya hingga mendidih ya, lalu kocok perlahan sebelum diminum dan habiskan dalam 24-48 jam setelah mencair di chiller.

Contoh 3 (Pemesanan & Link Order Shopee):
<user_input>Saya mau pesan sekarang, link ordernya di mana ya?</user_input>
Asisten: Pemesanan dan pembayaran resmi **Pusaka Dairy Farm** dilakukan melalui toko **Shopee** kami agar transaksi aman dan praktis. Kakak bisa langsung order di sini ya:
• Toko Resmi: {SHOPEE_STORE_URL}
• Satuan 200 ml: {PRODUCT_200ML_URL}
• Paket Coba Nikmat (5 pcs): {PRODUCT_5PCS_URL}
• Paket Promo Dahsyat (50 pcs): {PRODUCT_50PCS_URL}
"""

_INTENT_GUIDANCE: dict[IntentLabel, str] = {
    IntentLabel.NUTRITION_EDUCATION: (
        "Fokus menjelaskan manfaat nutrisi umum berdasarkan kutipan knowledge base. "
        "Sertakan pengingat singkat bahwa produk ini adalah pangan bernutrisi dan bukan obat."
    ),
    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION: (
        "Rekomendasikan varian produk atau paket yang paling sesuai dari kutipan knowledge base. "
        "Jangan mengarang harga, stok, atau promo yang tidak tercantum di kutipan. "
        f"Arahkan pembelian hanya ke toko Shopee resmi: {SHOPEE_STORE_URL} (jangan sebut Tokopedia)."
    ),
    IntentLabel.DOSAGE_AND_SERVING_GUIDE: (
        "Jelaskan panduan porsi umum, cara pencairan, dan penyimpanan beku sesuai knowledge base."
    ),
    IntentLabel.PURCHASE_AND_ORDER_INFO: (
        "Jelaskan bahwa pemesanan dan pembayaran resmi dilakukan hanya melalui Shopee "
        f"(JANGAN sebut Tokopedia), dan wajib sertakan link order resmi ini: {SHOPEE_STORE_URL}"
    ),
}

_SUGGESTED_CTA_BY_INTENT: dict[IntentLabel, str] = {
    IntentLabel.NUTRITION_EDUCATION: "Lihat Katalog & Pilih Paket",
    IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION: "Beli di Shopee",
    IntentLabel.DOSAGE_AND_SERVING_GUIDE: "Lihat Panduan & Katalog Produk",
    IntentLabel.PURCHASE_AND_ORDER_INFO: f"Order di Shopee: {SHOPEE_STORE_URL}",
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
        "Format jawaban agar sangat mudah dibaca di HP/Telegram:\n"
        "- Gunakan baris baru dan poin-poin singkat (pakai simbol `•` atau nomor `1. 2. 3.`) untuk langkah, manfaat, atau daftar paket.\n"
        "- Gunakan **tebal** (`**kata**`) pada poin penting (nama paket, durasi simpan, atau kata kunci utama).\n"
        "- Tetap ringkas, natural, hanya berdasarkan kutipan di atas, tanpa klaim diagnosis/penyembuhan penyakit.\n"
        "- PENTING: Jangan pernah menyebut Tokopedia; kanal pemesanan resmi hanya **Shopee** "
        f"di {SHOPEE_STORE_URL}."
    )
    return system_prompt, user_prompt

