"use client";

import { useEffect, useState } from "react";
import ProductCard from "@/components/catalog/ProductCard";
import { listProducts } from "@/services/catalogService";
import type { ProductPage } from "@/types/catalog";

export default function Catalog() {
  const [page, setPage] = useState<ProductPage>();
  const [request, setRequest] = useState<{ cursor?: string }>({});
  const [loading, setLoading] = useState(true);
  const [failed, setFailed] = useState(false);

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

  return (
    <section className="wrap catalog">
      <h1>Katalog produk</h1>
      <div className="grid items-start gap-5 md:grid-cols-2 lg:grid-cols-3">
        {page?.items.map((item) => <ProductCard key={item.code} product={item} />)}
      </div>
      <div aria-live="polite" className="mt-6">
        {loading ? <p>Memuat produk…</p> : failed ? (
          <p role="alert">Katalog belum bisa dimuat.</p>
        ) : page?.items.length === 0 && (
          <section className="rounded-2xl border border-teal-900/15 bg-white p-7">
            <p className="text-lg font-semibold">Belum ada produk.</p>
            <p className="mt-2 text-slate-600">Silakan kembali lagi nanti untuk melihat pilihan susu kambing kami.</p>
          </section>
        )}
      </div>
      {!loading && (failed || page?.next_cursor) && (
        <button onClick={() => load(page?.next_cursor ?? undefined)}
          className="mt-4 min-h-11 cursor-pointer rounded-lg bg-teal-900 px-5 text-white hover:bg-teal-800">
          {failed ? "Coba lagi" : "Muat lebih banyak"}
        </button>
      )}
    </section>
  );
}
