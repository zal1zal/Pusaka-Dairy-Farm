import type { MarketplaceLink } from "@/types/catalog";

export default function MarketplaceBuyButton({ link }: { link: MarketplaceLink }) {
  const platform = link.platform === "shopee" ? "Shopee" : "Tokopedia";
  const listing = link.destination === "listing";
  return (
    <a href={link.url} target="_blank" rel="noopener noreferrer"
      className={`inline-flex min-h-11 items-center justify-center gap-2 rounded-lg border border-teal-900 px-4 py-2 text-sm font-semibold ${
        listing ? "bg-teal-900 text-white hover:bg-teal-800" : "text-teal-900 hover:bg-teal-50"
      }`}>
      {listing ? "Beli di" : "Kunjungi toko di"} {platform}
      <span aria-hidden="true">↗</span>
    </a>
  );
}
