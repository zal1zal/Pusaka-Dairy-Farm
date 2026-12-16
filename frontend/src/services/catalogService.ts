import { ApiError, requestJson } from "@/services/api";
import type { ProductDetail, ProductPage, ProductSummary } from "@/types/catalog";

const products = "/api/v1/catalog/products";
const slugPattern = /^[a-z0-9]+(?:-[a-z0-9]+)*$/;

function record(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

const nullableText = (v: unknown) => v === null || typeof v === "string";
const amount = (v: unknown) => v === null || (typeof v === "number" && Number.isSafeInteger(v) && v > 0);
const strings = (v: unknown) => Array.isArray(v) && v.every((x) => typeof x === "string");

function image(v: unknown) {
  return record(v) && typeof v.url === "string" &&
    /^\/assets\/(?:[\w-]+\/)*[\w-]+\.(png|jpe?g|avif|webp)$/.test(v.url) &&
    typeof v.alt_text === "string" && Number.isInteger(v.position);
}

function link(v: unknown) {
  if (!record(v) || typeof v.id !== "string" || typeof v.url !== "string" ||
      (v.destination !== "listing" && v.destination !== "storefront")) return false;
  if (v.platform === "shopee") return /^https:\/\/(?:www\.)?shopee\.co\.id\/[\w./-]+$/.test(v.url);
  if (v.platform === "tokopedia") return /^https:\/\/(?:www\.)?tokopedia\.com\/[\w./-]+$/.test(v.url);
  return false;
}

function summary(v: unknown): v is ProductSummary {
  return record(v) && typeof v.code === "string" && typeof v.name === "string" &&
    typeof v.slug === "string" && slugPattern.test(v.slug) && typeof v.category === "string" &&
    amount(v.volume_ml) && amount(v.price_idr) && nullableText(v.price_note) &&
    (v.cover === null || image(v.cover)) && Array.isArray(v.links) && v.links.every(link);
}

function detail(v: unknown): v is ProductDetail {
  return record(v) && typeof v.description === "string" && nullableText(v.storage) &&
    nullableText(v.packaging) && strings(v.highlights) && strings(v.target_audience) &&
    Array.isArray(v.images) && v.images.every(image) && summary(v);
}

export function listProducts(
  { category, cursor, limit = 20 }: { category?: string; cursor?: string; limit?: number } = {},
  signal?: AbortSignal,
) {
  const params = new URLSearchParams({ limit: String(limit) });
  if (category) params.set("category", category);
  if (cursor) params.set("cursor", cursor);
  return requestJson<ProductPage>(`${products}?${params}`, (body) => {
    const page = record(body) && body.data;
    if (!record(page) || !Array.isArray(page.items) || !page.items.every(summary) ||
        !nullableText(page.next_cursor)) throw new ApiError("invalid");
    return { items: page.items, next_cursor: page.next_cursor };
  }, { signal });
}

export async function getProduct(slug: string, signal?: AbortSignal) {
  if (!slugPattern.test(slug)) throw new ApiError("invalid");
  return requestJson<ProductDetail>(`${products}/${slug}`, (body) => {
    if (!record(body) || !detail(body.data) || body.data.slug !== slug) throw new ApiError("invalid");
    return body.data;
  }, { signal });
}
