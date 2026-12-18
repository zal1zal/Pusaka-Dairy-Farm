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
                "Katalog produk Pusaka Dairy Farm",
                "Produk resmi Pusaka Dairy Farm (100% susu kambing murni pasteurisasi organik tanpa gula, beku): "
                "1) Satuan 200 ml untuk coba dulu/konsumsi harian, "
                "2) Paket Coba Nikmat (5 pcs x 200 ml) untuk pemula & stok mingguan, dan "
                "3) Paket Promo Dahsyat (50 pcs x 200 ml) untuk stok bulanan/keluarga besar/reseller. "
                "Cek harga & promo terbaru langsung di toko resmi Shopee Pusaka Dairy Farm.",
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
                "Cara mencairkan & menyimpan susu kambing beku",
                "Simpan susu kambing beku di freezer. Untuk mencairkan, pindahkan dari freezer ke kulkas bawah (chiller) "
                "beberapa jam/semalaman atau rendam botol tertutup di air suhu ruang/hangat suam-suam kuku. "
                "Jangan direbus hingga mendidih; kocok perlahan sebelum diminum dan habiskan dalam 24-48 jam setelah cair di chiller.",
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
            "nutrition",
            "Manfaat dan kandungan nutrisi susu kambing",
            "Manfaat susu kambing pasteurisasi Pusaka Dairy Farm: kaya kalsium, fosfor, magnesium, kalium, zat besi, selenium, zinc, "
            "serta vitamin A, B, dan D untuk mendukung kepadatan tulang & gigi, stamina, dan daya tahan tubuh. "
            "Globula lemak susu kambing lebih kecil dan protein kaseinnya lebih lembut sehingga lebih mudah dicerna & ramah di lambung, "
            "ditambah oligosakarida prebiotik alami dan MCT (rujukan Kemenkes RI, Alodokter, Halodoc). "
            "Produk ini adalah pangan bernutrisi sebagai bagian pola makan seimbang, bukan obat.",
        ),
        _doc(
            "education",
            "Pasteurisasi susu kambing",
            "Pasteurisasi memanaskan susu pada suhu dan waktu tertentu untuk mengurangi mikroba berbahaya. "
            "Pembekuan membantu memperpanjang masa simpan, tetapi tidak menggantikan pasteurisasi.",
        ),
    ]
