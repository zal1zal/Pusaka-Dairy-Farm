import { cache } from "react";
import { notFound } from "next/navigation";
import Link from "next/link";
import { ProductView } from "@/components/catalog/ProductView";
import { ApiError } from "@/services/api";
import { getProduct } from "@/services/catalogService";

type Props = { params: Promise<{ slug: string }> };

const productFor = cache(async (slug: string) => {
  if (slug.length > 120 || !/^[a-z0-9]+(-[a-z0-9]+)*$/.test(slug)) notFound();
  try {
    return await getProduct(slug);
  } catch (error) {
    if (!(error instanceof ApiError)) throw error;
    if (error.status === 404) notFound();
    return null;
  }
});

export async function generateMetadata({ params }: Props) {
  const product = await productFor((await params).slug);
  return { title: product?.name ?? "Detail produk", description: product?.description };
}

export default async function Detail({ params }: Props) {
  const product = await productFor((await params).slug);
  if (!product) return <section className="guide">
    <h1>Detail belum bisa dimuat</h1><Link className="pill" href="/katalog">Kembali ke katalog</Link>
  </section>;
  return <ProductView key={product.code} product={product} />;
}
