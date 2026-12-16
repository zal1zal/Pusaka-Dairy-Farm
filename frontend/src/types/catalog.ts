export type MarketplaceLink = {
  id: string;
  platform: "shopee" | "tokopedia";
  destination: "listing" | "storefront";
  url: string;
};

export type ProductImage = { url: string; alt_text: string; position: number };

export type ProductSummary = {
  code: string;
  slug: string;
  name: string;
  category: string;
  volume_ml: number | null;
  price_idr: number | null;
  price_note: string | null;
  cover: ProductImage | null;
  links: MarketplaceLink[];
};

export type ProductDetail = ProductSummary & {
  description: string;
  packaging: string | null;
  storage: string | null;
  highlights: string[];
  target_audience: string[];
  images: ProductImage[];
};

export type ProductPage = {
  items: ProductSummary[];
  next_cursor: string | null;
};
