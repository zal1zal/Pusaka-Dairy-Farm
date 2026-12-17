import assert from "node:assert/strict";
import test from "node:test";
import { chromium } from "playwright-core";

const origin = process.env.TEST_ORIGIN ?? "http://localhost:3000";

test("an empty catalog offers filterable examples without purchase links; errors never do", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 760 } });
  page.setDefaultTimeout(5000);
  page.setDefaultNavigationTimeout(30000);
  const api = "**/api/v1/catalog/products?*";
  const headers = { "Access-Control-Allow-Origin": origin };
  await page.route(api, route => route.fulfill({ headers, json: { data: { items: [], next_cursor: null } } }));
  await page.goto(origin + "/katalog");
  await page.getByText("Belum ada produk.", { exact: true }).waitFor();
  assert.equal(await page.locator("article").count(), 3);
  await page.getByLabel("Varian").selectOption("Cokelat");
  assert.equal(await page.locator("article h2").innerText(), "Cokelat");
  await page.getByRole("button", { name: "Hapus filter" }).click();
  await page.getByLabel("Kategori").selectOption("Susu kambing");
  await page.getByLabel("Ukuran").selectOption("250");
  assert.equal(await page.locator("article").count(), 1);
  await page.getByRole("link", { name: /Original/ }).click();
  await page.waitForURL("**/katalog/contoh/original");
  await page.getByRole("button", { name: "Foto 2" }).click();
  assert.equal(await page.locator('main a[href^="https:"]').count(), 0);
  await page.route(api, route => route.fulfill({ headers, status: 503 }));
  await page.reload();
  await page.waitForURL("**/katalog");
  await page.getByText("Katalog belum bisa dimuat.").waitFor();
  assert.equal(await page.locator("article").count(), 0);
});

test("catalog shows real API results and resolves listing and store labels", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 760 } });
  page.setDefaultTimeout(10000);
  page.setDefaultNavigationTimeout(30000);
  const url = origin + "/katalog";
  const api = `${process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000"}/api/v1/catalog/products`;
  const first = page.waitForResponse((r) => r.url().split("?")[0] === api);
  await page.goto(url);
  const response = await first;
  assert.equal(response.status(), 200);
  const { items } = (await response.json()).data;
  await page.getByText(items[0]?.name ?? "Belum ada produk.", { exact: true }).first().waitFor();

  const send = (route, data) => route.fulfill({
    json: { data, meta: {} }, headers: { "Access-Control-Allow-Origin": origin },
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
  await page.getByRole("button", { name: "Tutup detail" }).click();
  await page.route(`${api}/demo`, route => route.fulfill({
    status: 503, headers: { "Access-Control-Allow-Origin": origin },
  }));
  await page.getByRole("button", { name: "Detail produk" }).click();
  await page.getByText("Detail belum tersedia. Tutup dan coba lagi.").waitFor();
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
});

const product = {
  code: "DEMO", slug: "demo", category: "s".repeat(80), name: "Produk uji",
  price_idr: null, volume_ml: 200, price_note: null, cover: null,
  links: [
    { platform: "shopee", destination: "listing", id: "5014e120-32b3-4029-85c2-36eef11c75e1", url: "https://shopee.co.id/product/123/456" },
    { platform: "tokopedia", destination: "storefront", id: "ad80fd1f-e412-46d0-8309-faaed2bac070", url: "https://www.tokopedia.com/demo" },
  ],
};

test("retry next page", async t => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage();
  page.setDefaultTimeout(5000);
  page.setDefaultNavigationTimeout(30000);
  let attempts = 0;
  await page.route("**/api/v1/catalog/products?*", route => {
    const cursor = new URL(route.request().url()).searchParams.get("cursor");
    const headers = { "Access-Control-Allow-Origin": origin };
    if (cursor === "two" && ++attempts === 1) return route.fulfill({ headers, status: 503 });
    const data = cursor === "two"
      ? { items: [{ ...product, code: "SECOND", slug: "second", name: "Kedua" }], next_cursor: null }
      : { items: [product], next_cursor: "two" };
    return route.fulfill({ headers, json: { data } });
  });
  await page.goto(origin + "/katalog");
  await page.getByText("Muat lebih banyak").waitFor();
  assert.equal(await page.locator("main .catalog-intro h1").count(),1);
  await page.getByText("Muat lebih banyak").click();
  await page.getByText("Coba lagi").waitFor();
  assert.equal(await page.locator("main article").count(),1);
  await page.getByText("Coba lagi").click();
  await page.locator("main article").nth(1).waitFor();
  assert.equal(await page.locator("main article").count(),2);
  assert.deepEqual(await page.locator("article h2").allTextContents(), [product.name, "Kedua"]);
  assert.equal(attempts, 2);
});

test("missing product offers a way back", async t => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage();
  for (const slug of ["invalid_slug", "pusaka-absent-test-987654"]) {
    await page.goto(origin + "/katalog/" + slug);
    await page.getByText("Produk tidak ditemukan").waitFor();
    assert.equal(await page.locator("main a").getAttribute("href"), "/katalog", slug);
  }
});
