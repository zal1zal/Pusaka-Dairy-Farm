import assert from "node:assert/strict";
import test from "node:test";
import { chromium } from "playwright-core";

test("catalog shows real API results and resolves listing and store labels", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 760 } });
  page.setDefaultTimeout(10000);
  const url = "http://localhost:3000/katalog";
  const api = `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/catalog/products`;
  const first = page.waitForResponse((r) => r.url().split("?")[0] === api);
  await page.goto(url);
  const response = await first;
  assert.equal(response.status(), 200);
  const { items } = (await response.json()).data;
  await page.getByText(items[0]?.name ?? "Belum ada produk.", { exact: true }).first().waitFor();

  const product = {
    code: "DEMO", slug: "demo", category: "susu", name: "Produk uji",
    price_idr: null, volume_ml: 200, price_note: null, cover: null,
    links: [
      { platform: "shopee", destination: "listing", id: "5014e120-32b3-4029-85c2-36eef11c75e1", url: "https://shopee.co.id/product/123/456" },
      { platform: "tokopedia", destination: "storefront", id: "ad80fd1f-e412-46d0-8309-faaed2bac070", url: "https://www.tokopedia.com/demo" },
    ],
  };
  const send = (route, data) => route.fulfill({
    json: { data, meta: {} }, headers: { "Access-Control-Allow-Origin": "http://localhost:3000" },
  });
  await page.route(`${api}*`, (route) => send(route, { items: [product], next_cursor: null }));
  await page.route(`${api}/demo`, (route) => send(route, {
    ...product, description: "Simpan beku", packaging: null, storage: null,
    highlights: [], target_audience: [], images: [],
  }));
  await page.reload();
  await page.getByText("Cek harga di marketplace").waitFor();
  for (const [i, name] of ["Beli di Shopee", "Kunjungi toko di Tokopedia"].entries()) {
    const link = page.getByRole("link", { name });
    assert.equal(await link.getAttribute("href"), product.links[i].url);
  }
  await page.getByRole("button", { name: "Detail produk" }).click();
  await page.getByText("Simpan beku").waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
});
