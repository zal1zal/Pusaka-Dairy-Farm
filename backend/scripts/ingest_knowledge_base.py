"""Ingest UMKM knowledge base files into the local vector store index.

Run from the backend directory:
    python scripts/ingest_knowledge_base.py
"""

import json
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))

from app.services.ai.vector_store import VectorStore  # noqa: E402

REPO_ROOT = Path(__file__).resolve().parents[2]
DEFAULT_KB_DIR = REPO_ROOT / "data" / "knowledge_base"


def _slugify(text: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", text.lower()).strip("-")[:48]


def _chunk_markdown(path: Path, prefix: str) -> list[dict[str, str]]:
    text = path.read_text(encoding="utf-8")
    sections = re.split(r"(?m)^##\s+", text)
    chunks: list[dict[str, str]] = []

    for idx, section in enumerate(sections):
        cleaned = section.strip()
        if not cleaned:
            continue
        lines = cleaned.splitlines()
        heading = lines[0].lstrip("#").strip()
        body = "\n".join(lines[1:]).strip() if len(lines) > 1 else cleaned
        if not body:
            continue
        chunks.append(
            {
                "chunk_id": f"{prefix}-{idx:02d}-{_slugify(heading)}",
                "source_title": f"{path.stem} — {heading}",
                "content": f"{heading}\n{body}",
            }
        )
    return chunks


def _chunk_catalog_json(path: Path) -> list[dict[str, str]]:
    payload = json.loads(path.read_text(encoding="utf-8"))
    profile = payload.get("umkm_profile", {})
    marketplaces = profile.get("marketplaces", {})

    chunks: list[dict[str, str]] = []
    if profile:
        chunks.append(
            {
                "chunk_id": "catalog-profile",
                "source_title": "Profil & Marketplace Pusaka Dairy Farm",
                "content": (
                    f"{profile.get('name', 'Pusaka Dairy Farm')} berlokasi di "
                    f"{profile.get('location', 'Bandung')}. Produk utama: "
                    f"{profile.get('product_category', 'Susu Kambing Pasteurisasi Beku')}. "
                    f"Pembelian resmi melalui Shopee ({marketplaces.get('shopee', '-')}) "
                    f"dan Tokopedia ({marketplaces.get('tokopedia', '-')})."
                ),
            }
        )

    for product in payload.get("products", []):
        highlights = "; ".join(product.get("highlights", []))
        audience = "; ".join(product.get("target_audience", []))
        chunks.append(
            {
                "chunk_id": f"catalog-{product.get('id', 'item')}",
                "source_title": f"Katalog Produk — {product.get('name', 'Produk')}",
                "content": (
                    f"Produk: {product.get('name')} (Kategori: {product.get('category')}, "
                    f"Volume: {product.get('volume_ml')} ml). "
                    f"Harga referensi: Rp {product.get('price_idr', 0):,}. "
                    f"Kemasan: {product.get('packaging')}. "
                    f"Cocok untuk: {audience}. "
                    f"Keunggulan: {highlights}. "
                    f"Penyimpanan: {product.get('storage')}"
                ),
            }
        )
    return chunks


def load_knowledge_base_documents(kb_dir: Path | None = None) -> list[dict[str, str]]:
    """Load and chunk all official knowledge base files from data/knowledge_base."""
    target_dir = kb_dir or DEFAULT_KB_DIR
    if not target_dir.exists():
        return []

    documents: list[dict[str, str]] = []
    catalog_path = target_dir / "products_catalog.json"
    if catalog_path.exists():
        documents.extend(_chunk_catalog_json(catalog_path))

    for md_path in sorted(target_dir.glob("*.md")):
        documents.extend(_chunk_markdown(md_path, prefix=md_path.stem))

    return documents


def build_and_save_index(
    kb_dir: Path | None = None,
    index_path: Path | None = None,
) -> VectorStore:
    """Ingest knowledge base documents, build embeddings, and persist index."""
    store = VectorStore(index_path=index_path)
    docs = load_knowledge_base_documents(kb_dir=kb_dir)
    store.add_documents(docs)
    store.save()
    return store


def main() -> int:
    store = build_and_save_index()
    print(f"Indexed {store.count()} knowledge base chunks -> {store.index_path}")
    return 0 if store.count() > 0 else 1


if __name__ == "__main__":
    raise SystemExit(main())

