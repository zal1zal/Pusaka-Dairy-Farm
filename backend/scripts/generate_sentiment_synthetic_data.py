"""Generate a reproducible, imbalanced synthetic Indonesian review dataset.

This script creates ``data/synthetic/sample_reviews.csv`` (gitignored) for
training and evaluating the Sentiment Classification & Priority Alert model
until primary Shopee/Tokopedia customer reviews are exported by the UMKM.

Design notes:
- Reflects realistic e-commerce review class imbalance (~62% positive, ~21%
  neutral, ~17% negative) so class imbalance handling can be evaluated honestly.
- Groups every row by ``template_family`` so train/test splits using
  ``StratifiedGroupKFold`` or ``GroupShuffleSplit`` never leak template text.
- Every row is tagged ``source=synthetic_ecommerce_review`` per Asah 2026
  Playbook rules on transparent labeling of synthetic data.
"""

from __future__ import annotations

import csv
from pathlib import Path

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_OUTPUT = REPO_ROOT / "data" / "synthetic" / "sample_reviews.csv"

# (template_family, sentiment, benefit_topic, templates)
_TEMPLATES: list[tuple[str, str, str, list[str]]] = [
    # --- POSITIVE (~62%) ---
    (
        "pos_taste_clean",
        "positive",
        "rasa_tidak_prengus",
        [
            "Susunya enak banget, {adj_taste} dan sama sekali tidak bau prengus. {closing_pos}",
            "Baru pertama coba susu kambing di sini ternyata {adj_taste}, tidak prengus sama sekali. {closing_pos}",
            "Rasa susunya {adj_taste}, anak-anak di rumah juga suka banget minum ini. {closing_pos}",
            "Kualitas susu kambingnya mantap, {adj_taste} dan segar waktu dicairkan. {closing_pos}",
        ],
    ),
    (
        "pos_cold_chain",
        "positive",
        "pengiriman_cold_chain",
        [
            "Pengiriman super cepat, sampai rumah kondisi masih beku sempurna pakai {pack_good}. {closing_pos}",
            "Packing sangat aman dengan {pack_good}, susu tiba masih dingin dan beku. {closing_pos}",
            "Kurir instan cepat banget, botol diterima dalam keadaan beku utuh dan rapi. {closing_pos}",
            "Mantap banget pelayanan penjualnya, {pack_good} bikin susu tetap beku sampai Bandung selatan. {closing_pos}",
        ],
    ),
    (
        "pos_digestion",
        "positive",
        "pencernaan",
        [
            "Alhamdulillah perut terasa lebih nyaman setelah rutin minum pagi hari, tidak bikin enek atau kembung. {closing_pos}",
            "Cocok di lambung saya yang sensitif susu sapi, minum ini jadi lebih ringan di pencernaan. {closing_pos}",
            "Buat saya yang kurang cocok susu sapi, susu kambing pasteurisasi ini aman dan nyaman di perut. {closing_pos}",
            "Rutin konsumsi tiap pagi bikin pencernaan terasa lebih enak dan badan lebih segar. {closing_pos}",
        ],
    ),
    (
        "pos_vitality",
        "positive",
        "vitalitas",
        [
            "Rutin minum sepulang kerja, badan terasa lebih bugar dan tidak gampang capek. {closing_pos}",
            "Cocok banget buat tambahan nutrisi harian keluarga, stamina terasa lebih terjaga. {closing_pos}",
            "Orang tua di rumah suka banget, katanya badan terasa lebih fit setelah rutin minum. {closing_pos}",
            "Nutrisinya terasa banget untuk bantu jaga kebugaran sehari-hari, mantap Pusaka Dairy Farm. {closing_pos}",
        ],
    ),
    (
        "pos_bone_joint",
        "positive",
        "tulang_sendi",
        [
            "Beli buat ibu di rumah sebagai asupan kalsium harian untuk tulang dan sendi, beliau cocok banget. {closing_pos}",
            "Bagus untuk tambahan kalsium harian lansia, rasanya gurih alami tanpa pemanis buatan. {closing_pos}",
            "Sudah langganan paket bulanan buat orang tua supaya asupan nutrisi tulang tercukupi. {closing_pos}",
            "Susu kambing murni yang pas buat mendukung kesehatan tulang keluarga, kualitas terjaga. {closing_pos}",
        ],
    ),
    (
        "pos_pet_care",
        "positive",
        "pet_care",
        [
            "Kucing persia saya lahap banget minum susu kambing murni ini, pencernaannya juga aman. {closing_pos}",
            "Beli buat anak anjing di rumah, suka banget dan bulunya kelihatan makin bagus. {closing_pos}",
            "Susu kambingnya murni tanpa gula tambahan jadi aman untuk anabul, selalu repeat order. {closing_pos}",
            "Anabul di rumah cocok banget, botolnya praktis tinggal dicairkan sesuai takaran. {closing_pos}",
        ],
    ),
    (
        "pos_repeat_value",
        "positive",
        "harga_paket",
        [
            "Sudah order ke-{order_n} kalinya, paket hematnya worth it banget buat stok kulkas seminggu. {closing_pos}",
            "Harga sebanding dengan kualitas susu pasteurisasi murni, admin juga ramah dan responsif. {closing_pos}",
            "Langganan terus di Pusaka Dairy Farm, selalu fresh dan tidak pernah mengecewakan. {closing_pos}",
            "Paket bundlenya hemat, pengiriman tepat waktu, pasti pesan lagi minggu depan. {closing_pos}",
        ],
    ),
    (
        "pos_packaging_clean",
        "positive",
        "kemasan",
        [
            "Botolnya bersih, segel rapat, dan tanggal produksi jelas terbaca. {closing_pos}",
            "Kemasan higienis dan praktis disimpan di freezer, tidak makan tempat. {closing_pos}",
            "Suka banget sama packaging-nya yang rapi dan botolnya kokoh tidak gampang bocor. {closing_pos}",
            "Segel botol aman semua, tidak ada yang tumpah sedikit pun waktu diterima. {closing_pos}",
        ],
    ),
    # --- NEUTRAL (~21%) ---
    (
        "neu_average_taste",
        "neutral",
        "rasa_tidak_prengus",
        [
            "Rasanya standar susu kambing pada umumnya, lumayan oke untuk dicoba pertama kali. {closing_neu}",
            "Rasa gurihnya biasa saja menurut saya, masih ada sedikit aroma khas kambing tapi wajar. {closing_neu}",
            "Produk sesuai deskripsi, rasa cukup oke meskipun tidak terlalu creamy. {closing_neu}",
            "Baru pertama beli, rasanya lumayan dan pengiriman standar sesuai estimasi. {closing_neu}",
        ],
    ),
    (
        "neu_delivery_okay",
        "neutral",
        "pengiriman_cold_chain",
        [
            "Barang sampai sesuai pesanan, bagian pinggir botol agak mencair sedikit tapi masih dingin. {closing_neu}",
            "Pengiriman agak sore tapi untungnya susu masih dingin saat diterima. {closing_neu}",
            "Packing cukup standar, es gel sudah mulai cair separuh tapi produk masih aman diminum. {closing_neu}",
            "Kurir datang agak telat dari perkiraan, untung kondisi susu masih cukup sejuk. {closing_neu}",
        ],
    ),
    (
        "neu_price_portion",
        "neutral",
        "harga_paket",
        [
            "Kualitas oke, hanya ukuran botol terasa agak kecil untuk harga segini. {closing_neu}",
            "Produk bagus dan sesuai foto, semoga ke depan ada pilihan ukuran botol lebih besar. {closing_neu}",
            "Lumayan buat stok harian, meski ongkir instan cukup mahal kalau beli sedikit. {closing_neu}",
            "Secara umum oke dan sesuai deskripsi, belum terasa efek signifikan karena baru minum dua hari. {closing_neu}",
        ],
    ),
    # --- NEGATIVE (~17%) ---
    (
        "neg_cold_chain_spoiled",
        "negative",
        "pengiriman_cold_chain",
        [
            "Kecewa banget, susu sampai sudah cair total dan bau asam seperti basi. {closing_neg}",
            "Pengiriman terlalu lama sehingga es batu habis, pas dicoba rasanya sudah kecut dan tidak layak minum. {closing_neg}",
            "Barang diterima dalam kondisi hangat, susu menggumpal dan berbau tidak sedap. {closing_neg}",
            "Cold chain gagal total, paket datang sudah tidak dingin dan susunya langsung basi. {closing_neg}",
        ],
    ),
    (
        "neg_leak_damaged",
        "negative",
        "kemasan",
        [
            "Botolnya bocor di jalan, isi susu tumpah membasahi seluruh kardus. {closing_neg}",
            "Segel tutup botol tidak rapat, ada dua botol yang rembes dan pecah saat diterima. {closing_neg}",
            "Packing kurang aman, botol penyok dan tutupnya retak sehingga susu meluber. {closing_neg}",
            "Terima paket dalam keadaan basah karena botol bocor, sangat disayangkan. {closing_neg}",
        ],
    ),
    (
        "neg_wrong_or_late",
        "negative",
        "layanan_order",
        [
            "Jumlah botol yang dikirim kurang satu dari pesanan dan admin lambat membalas chat. {closing_neg}",
            "Pesanan diproses sangat lama, sudah bayar pagi baru dikirim besok sorenya. {closing_neg}",
            "Salah kirim varian paket, padahal sudah tulis catatan dengan jelas saat checkout. {closing_neg}",
            "Respon penjual kurang membantu saat saya komplain pesanan tidak sesuai. {closing_neg}",
        ],
    ),
]

_ADJ_TASTE = ["gurih alami", "creamy lembut", "segar banget", "ringan di tenggorokan"]
_PACK_GOOD = ["ice gel tebal", "thermal bag rapi", "styrofoam dingin", "kantong es aman"]
_ORDER_N = ["3", "4", "5", "6"]
_CLOSING_POS = [
    "Recommended banget!",
    "Pasti repeat order lagi.",
    "Terima kasih Pusaka Dairy Farm.",
    "Bintang lima pokoknya.",
]
_CLOSING_NEU = [
    "Cukup oke secara keseluruhan.",
    "Nanti lihat dulu apakah mau beli lagi.",
    "Terima kasih.",
    "Semoga ke depan makin baik.",
]
_CLOSING_NEG = [
    "Tolong segera dicek dan diperbaiki.",
    "Mohon respon admin untuk solusi penggantian.",
    "Sangat mengecewakan untuk pengiriman produk beku.",
    "Kapok kalau pengemasan masih seperti ini.",
]


def generate_sentiment_rows() -> list[dict[str, str]]:
    """Return deterministic synthetic review rows with realistic class imbalance."""
    rows: list[dict[str, str]] = []
    idx = 1

    for family, sentiment, topic, templates in _TEMPLATES:
        for t_idx, template in enumerate(templates):
            # Vary combinations deterministically so each template produces 8-12 variants
            # while keeping positive (~62%), neutral (~21%), negative (~17%) imbalance.
            if sentiment == "positive":
                n_variants = 12
            elif sentiment == "neutral":
                n_variants = 10
            else:
                n_variants = 9

            for v_idx in range(n_variants):
                text = template.format(
                    adj_taste=_ADJ_TASTE[(t_idx + v_idx) % len(_ADJ_TASTE)],
                    pack_good=_PACK_GOOD[(t_idx + v_idx) % len(_PACK_GOOD)],
                    order_n=_ORDER_N[(t_idx + v_idx) % len(_ORDER_N)],
                    closing_pos=_CLOSING_POS[v_idx % len(_CLOSING_POS)],
                    closing_neu=_CLOSING_NEU[v_idx % len(_CLOSING_NEU)],
                    closing_neg=_CLOSING_NEG[v_idx % len(_CLOSING_NEG)],
                )
                # Add subtle realistic e-commerce phrasing prefixes on some rows
                prefixes = [
                    "",
                    "Ulasan jujur: ",
                    "Order dari Shopee: ",
                    "Setelah dicoba di rumah, ",
                    "Min, ",
                ]
                prefix = prefixes[(v_idx + t_idx) % len(prefixes)]
                if prefix:
                    text = f"{prefix}{text[0].lower()}{text[1:]}"

                rows.append(
                    {
                        "review_id": f"syn-rev-{idx:04d}",
                        "review_text": text,
                        "sentiment": sentiment,
                        "benefit_topic": topic,
                        "template_family": f"{family}_{t_idx}",
                        "source": "synthetic_ecommerce_review",
                    }
                )
                idx += 1

    return rows


def main(output_path: Path = DEFAULT_OUTPUT) -> None:
    rows = generate_sentiment_rows()
    output_path.parent.mkdir(parents=True, exist_ok=True)
    fieldnames = [
        "review_id",
        "review_text",
        "sentiment",
        "benefit_topic",
        "template_family",
        "source",
    ]
    with output_path.open("w", newline="", encoding="utf-8") as handle:
        writer = csv.DictWriter(handle, fieldnames=fieldnames)
        writer.writeheader()
        writer.writerows(rows)

    counts: dict[str, int] = {}
    for row in rows:
        counts[row["sentiment"]] = counts.get(row["sentiment"], 0) + 1
    print(f"Generated {len(rows)} synthetic reviews -> {output_path}")
    print(f"Class distribution: {counts}")


if __name__ == "__main__":
    main()

