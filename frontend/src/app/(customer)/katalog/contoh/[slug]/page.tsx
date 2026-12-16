import { notFound } from "next/navigation";
import { examples } from "@/components/catalog/examples";
import { ExampleView } from "@/components/catalog/ExampleView";

export const metadata = { title: "Contoh kemasan", robots: { index: false } };
export const dynamicParams = false;
export function generateStaticParams() {
  return examples.map(({ slug }) => ({ slug }));
}

export default async function Example({ params }: { params: Promise<{slug: string}> }) {
  const { slug } = await params;
  const product = examples.find(item => item.slug === slug);
  if (!product) notFound();
  return <ExampleView product={product} />;
}
