"use client";

import { useEffect, useState } from "react";
import ProductCard from "@/components/catalog/ProductCard";
import { examples } from "@/components/catalog/examples";
import { listProducts } from "@/services/catalogService";
import type { ProductPage } from "@/types/catalog";

export default function Catalog() {
  const [page, setPage] = useState<ProductPage>();
  const [request, setRequest] = useState<{ cursor?: string }>({});
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);
  const [category, setCategory] = useState("");
  const [variant, setVariant] = useState("");
  const [size, setSize] = useState("");

  useEffect(() => {
    const controller = new AbortController();
    listProducts(request, controller.signal).then((next) => {
      if (controller.signal.aborted) return;
      setPage((prior) => ({
        ...next,
        items: request.cursor && prior ? [...prior.items, ...next.items] : next.items,
      }));
    }).catch(() => {
      if (!controller.signal.aborted) setFailed(true);
    }).finally(() => {
      if (!controller.signal.aborted) setLoading(false);
    });
    return () => controller.abort();
  }, [request]);

  function load(cursor?: string) {
    setFailed(false);
    setLoading(true);
    setRequest({ cursor });
  }

  const preview = page?.items.length === 0 && !page.next_cursor && !failed;
  const items = preview ? examples : page?.items ?? [];
  const categories = [...new Set(items.map(item => item.category))];
  const variants = [...new Set(items.map(item => item.name))];
  const sizes = [...new Set(items.flatMap(item => item.volume_ml ? [item.volume_ml] : []))].sort((a,b) => a-b);
  const visible = items.filter(item => (!category || item.category === category) &&
    (!variant || item.name === variant) &&
    (!size || String(item.volume_ml) === size));

  return (
    <section className="wrap catalog">
      <div className="catalog-intro">
        <h1>Katalog produk</h1>
        <p>Pilih varian dan ukuran susu kambing untuk keluarga Anda.</p>
      </div>
      {preview && <div className="notice"><strong>Belum ada produk.</strong>{" "}
        Berikut contoh kemasan untuk ilustrasi. Produk contoh tidak dijual.</div>}
      {!!items.length && <div className="filters">
        <label>Kategori<select value={category} onChange={e => setCategory(e.target.value)}>
          <option value="">Semua kategori</option>
          {categories.map(value => <option key={value}>{value}</option>)}
        </select></label>
        <label>Varian<select value={variant} onChange={e => setVariant(e.target.value)}>
          <option value="">Semua varian</option>
          {variants.map(value => <option key={value}>{value}</option>)}
        </select></label>
        <label>Ukuran<select value={size} onChange={e => setSize(e.target.value)}>
          <option value="">Semua ukuran</option>
          {sizes.map(value => <option key={value} value={value}>{value} ml</option>)}
        </select></label>
        {(category || variant || size) && <button onClick={() => {setCategory(""); setVariant(""); setSize("");}}>Hapus filter</button>}
        <span role="status">{visible.length} {preview ? "contoh" : "produk"}{page?.next_cursor && " dari halaman yang dimuat"}</span>
      </div>}
      <div className="grid items-start gap-x-7 gap-y-12 md:grid-cols-2 lg:grid-cols-3">
        {visible.map(item => <ProductCard key={item.code} product={item} preview={preview} />)}
      </div>
      <div aria-live="polite" className="mt-6">
        {loading ? <p>Memuat produk…</p> : failed ? (
          <p role="alert">Katalog belum bisa dimuat.</p>
        ) : !visible.length && <p>Belum ada yang cocok. Coba ukuran atau kategori lain.</p>}
      </div>
      {!loading && (failed || page?.next_cursor) && (
        <button onClick={() => load(page?.next_cursor ?? undefined)}
          className="pill mt-4">
          {failed ? "Coba lagi" : "Muat lebih banyak"}
        </button>
      )}
    </section>
  );
}
