"""Only public website material. No ingestion of private datasets or demo offers."""

from sqlalchemy.exc import SQLAlchemyError
from sqlalchemy.orm import sessionmaker

from app.schemas.catalog import CatalogQuery
from app.schemas.intent import IntentLabel
from app.services.core.catalog_service import list_products


def _doc(key: str, title: str, content: str) -> dict[str, str]:
    return {"chunk_id": key, "source_title": title, "content": content}


def _products(factory: sessionmaker | None) -> list[dict[str, str]]:
    unavailable = _doc(
        "catalog",
        "Katalog produk",
        "Informasi harga dan kemasan belum bisa dimuat. Coba buka katalog lagi nanti.",
    )
    if factory is None:
        return [unavailable]
    try:
        with factory() as db:
            page = list_products(db, CatalogQuery(limit=100))
    except SQLAlchemyError:
        return [unavailable]
    if not page.items:
        return [
            _doc(
                "catalog",
                "Katalog produk",
                "Belum ada produk resmi yang ditampilkan. Contoh kemasan di katalog tidak dijual.",
            )
        ]
    docs = []
    for item in page.items:
        price = (
            f"Rp{item.price_idr:,}".replace(",", ".")
            if item.price_idr
            else "Cek harga di marketplace"
        )
        size = f" ({item.volume_ml} ml)" if item.volume_ml else ""
        note = f" {item.price_note}" if item.price_note else ""
        stores = ", ".join(link.platform.title() for link in item.links)
        action = f"Buka katalog untuk tautan {stores}." if stores else "Belum ada tautan pembelian."
        docs.append(
            _doc(
                f"product-{item.code}",
                f"Katalog produk: {item.name}",
                f"{item.name}{size}. Harga: {price}.{note} {action}",
            )
        )
    return docs


def website_documents(intent: IntentLabel, factory: sessionmaker | None) -> list[dict[str, str]]:
    if intent == IntentLabel.PRODUCT_PACKAGE_RECOMMENDATION:
        return _products(factory)
    if intent == IntentLabel.PURCHASE_AND_ORDER_INFO:
        return [
            _doc(
                "order",
                "Cara beli",
                "Buka katalog, pilih produk, lalu gunakan tombol Shopee atau Tokopedia yang tersedia. "
                "Pembayaran dilakukan di marketplace, bukan di website ini.",
            ),
            _doc(
                "shipping",
                "Pengiriman dan ongkir",
                "Konfirmasi stok, ongkir, dan pengiriman dingin melalui chat penjual di marketplace. "
                "Untuk pesanan yang sudah dibuat, buka rincian pesanan di sana.",
            ),
        ]
    if intent == IntentLabel.DOSAGE_AND_SERVING_GUIDE:
        return [
            _doc(
                "storage",
                "Cara menyimpan susu kambing",
                "Simpan susu beku di freezer. Cairkan di bagian pendingin kulkas, bukan di meja dapur. "
                "Ikuti petunjuk penyajian dan batas konsumsi pada kemasan.",
            ),
            _doc(
                "serving",
                "Takaran dan frekuensi minum susu kambing",
                "Untuk menentukan porsi dan berapa kali minum, ikuti informasi sajian pada label. "
                "Kami belum memiliki panduan takaran khusus untuk tiap produk.",
            ),
        ]
    return [
        _doc(
            "education",
            "Pasteurisasi susu kambing",
            "Pasteurisasi memanaskan susu pada suhu dan waktu tertentu untuk mengurangi mikroba berbahaya. "
            "Pembekuan membantu memperpanjang masa simpan, tetapi tidak menggantikan pasteurisasi.",
        ),
        _doc(
            "nutrition",
            "Kandungan dan manfaat nutrisi susu kambing",
            "Untuk informasi gizi, protein, dan kandungan per sajian, periksa label kemasan. "
            "Kami belum memiliki rincian nilai gizi tiap produk di katalog.",
        ),
    ]
