"use client";

import Image from "next/image";
import Link from "next/link";
import { useEffect, useState } from "react";
import { getProduct } from "@/services/catalogService";
import type { ProductDetail, ProductSummary } from "@/types/catalog";
import MarketplaceBuyButton from "./MarketplaceBuyButton";

const rupiah = new Intl.NumberFormat("id-ID", {
  style: "currency", currency: "IDR", maximumFractionDigits: 0,
});

function Details({ slug }: { slug: string }) {
  const [detail, setDetail] = useState<ProductDetail>();
  const [failed, setFailed] = useState(false);
  useEffect(() => {
    const controller = new AbortController();
    getProduct(slug, controller.signal).then(setDetail).catch(() => {
      if (!controller.signal.aborted) setFailed(true);
    });
    return () => controller.abort();
  }, [slug]);

  if (failed) return <p role="alert">Detail belum tersedia. Tutup dan coba lagi.</p>;
  if (!detail) return <p role="status">Memuat detail…</p>;
  return (
    <div className="space-y-2 border-t border-teal-900/15 pt-4 text-sm leading-relaxed">
      <p>{detail.description}</p>
      {detail.packaging && <p>Kemasan: {detail.packaging}</p>}
      {detail.storage && <p>Penyimpanan: {detail.storage}</p>}
      {detail.target_audience.length > 0 && <p>Untuk: {detail.target_audience.join(", ")}</p>}
      <ul className="list-disc pl-4">
        {detail.highlights.map((item) => <li key={item}>{item}</li>)}
      </ul>
      <div className="flex flex-wrap gap-2">
        {detail.images.slice(1).map((photo) => (
          <Image key={photo.position} src={photo.url} alt={photo.alt_text}
            width={120} height={120} className="rounded-md object-contain" />
        ))}
      </div>
    </div>
  );
}

export function Price({ product }: { product: ProductSummary }) {
  return <div>
    <p className="font-medium">{product.price_idr === null
      ? "Cek harga di marketplace" : rupiah.format(product.price_idr)}</p>
    {product.price_note && product.price_note !== "Cek harga di marketplace" &&
      <p className="text-sm text-slate-600">{product.price_note}</p>}
  </div>;
}

export default function ProductCard({ product, preview }: { product: ProductSummary; preview: boolean }) {
  const [expanded, setExpanded] = useState(false);
  const href = `/katalog/${preview ? "contoh/" : ""}${product.slug}`;
  return (
    <article className="product space-y-4 wrap-anywhere">
      <Link href={href} className="block" prefetch={false}>
        <div className="product-photo">
          <Image src={product.cover?.url ?? "/assets/brand/logo.png"} alt={product.cover?.alt_text ?? ""}
            width={720} height={540} sizes="(max-width: 767px) 90vw, (max-width: 1023px) 44vw, 30vw" />
        </div>
        <p className="text-sm text-teal-800">
          {preview && "Contoh · "}{product.category}{product.volume_ml !== null && ` · ${product.volume_ml} ml`}
        </p>
        <h2 className="mt-1">{product.name}</h2>
        {preview && <span className="more">Lihat contoh</span>}
      </Link>
      {!preview && <>
      <Price product={product} />
      <div className="flex flex-wrap gap-2">
        {product.links.map((link) => <MarketplaceBuyButton key={link.id} link={link} />)}
      </div>
      <div className="flex flex-wrap items-center gap-x-5">
        <button type="button" aria-expanded={expanded} onClick={() => setExpanded(!expanded)}
          className="min-h-11 cursor-pointer text-sm font-semibold underline underline-offset-4">
          {expanded ? "Tutup detail" : "Detail produk"}
        </button>
        <Link className="more text-sm" href={href} prefetch={false}>Buka halaman</Link>
      </div>
      {expanded && <Details slug={product.slug} />}
      </>}
    </article>
  );
}
