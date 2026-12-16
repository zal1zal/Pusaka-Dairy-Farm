"use client";

import Image from "next/image";
import Link from "next/link";
import { useState } from "react";
import type { ProductDetail } from "@/types/catalog";
import MarketplaceBuyButton from "./MarketplaceBuyButton";
import { Price } from "./ProductCard";

export function ProductView({ product, preview = false }: { product: ProductDetail; preview?: boolean }) {
  const [selected, setSelected] = useState(0);
  const image = product.images[selected] ?? product.cover;
  return <article className="wrap catalog wrap-anywhere">
    <Link className="more" href="/katalog">Kembali ke katalog</Link>
    {preview && <p className="notice">Contoh kemasan untuk ilustrasi. Produk ini tidak dijual.</p>}
    <div className="product-view">
      <div>
        <div className="product-photo">
          <Image src={image?.url ?? "/assets/brand/logo.png"} alt={image?.alt_text ?? ""}
            width={900} height={675} sizes="(max-width: 740px) 90vw, 45vw" />
        </div>
        {product.images.length > 1 && <div className="flex flex-wrap gap-3">
          {product.images.map((photo, index) => <button key={photo.position} type="button"
            aria-label={`Foto ${index + 1}`} aria-pressed={selected === index} onClick={() => setSelected(index)}>
            <Image src={photo.url} alt="" width={72} height={72} className="size-16 rounded-md object-contain" />
          </button>)}
        </div>}
      </div>
      <div className="product-info space-y-5">
        <p>{product.category}{product.volume_ml && ` · ${product.volume_ml} ml`}</p>
        <h1>{product.name}</h1>
        {!preview && <Price product={product} />}
        <p>{product.description}</p>
        {product.highlights.length > 0 && <ul className="list-disc pl-5">
          {product.highlights.map(text => <li key={text}>{text}</li>)}</ul>}
        {product.packaging && <p><strong>Kemasan: </strong>{product.packaging}</p>}
        {product.storage && <p><strong>Penyimpanan: </strong>{product.storage}</p>}
        {product.target_audience.length > 0 && <p>Untuk: {product.target_audience.join(", ")}</p>}
        {!preview && <div className="flex flex-wrap gap-3">{product.links.map(link =>
          <MarketplaceBuyButton key={link.id} link={link} />)}</div>}
      </div>
    </div>
  </article>;
}
