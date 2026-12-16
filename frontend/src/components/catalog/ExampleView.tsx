"use client";

import { useEffect, useState } from "react";
import { useRouter } from "next/navigation";
import { listProducts } from "@/services/catalogService";
import type { ProductDetail } from "@/types/catalog";
import { ProductView } from "./ProductView";

export function ExampleView({ product }: { product: ProductDetail }) {
  const router = useRouter();
  const [available, setAvailable] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    const { signal } = controller;
    listProducts({ limit: 1 }, signal).then(page => {
      if (signal.aborted) return;
      if (page.items.length || page.next_cursor) router.replace("/katalog");
      else setAvailable(true);
    }).catch(() => {
      if (!signal.aborted) router.replace("/katalog");
    });
    return () => controller.abort();
  }, [router]);

  return available ? <ProductView product={product} preview /> :
    <p className="guide" role="status">Memeriksa katalog…</p>;
}
