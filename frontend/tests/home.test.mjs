import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright-core";

test("visitors can browse farm stories and reach the catalog on mobile", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 760 } });
  page.setDefaultTimeout(5000);
  await page.goto("http://localhost:3000");
  assert.match(await page.locator("h1").innerText(), /Susu Kambing/);
  await page.getByRole("button", { name: "Cerita berikutnya" }).click();
  assert.match(await page.locator("h1").innerText(), /Peternakan/);
  await page.getByRole("button", { name: "Buka menu" }).click();
  await page.getByRole("navigation").getByText("Produk").click();
  await page.waitForURL("**/katalog");
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.getByRole("button", { name: "Buka menu" }).click();
  await page.getByRole("navigation").getByText("FAQ").click();
  await page.waitForURL("**/#faq");
  const header = await page.getByRole("banner").boundingBox();
  assert.equal(header.y, 0);
  assert.ok(await page.locator("#faq h2").evaluate((el, bottom) =>
    el.getBoundingClientRect().top >= bottom, header.height));
  assert.ok(await page.locator("#faq summary").first().evaluate(el =>
    el.getBoundingClientRect().top >= 0 && el.getBoundingClientRect().bottom <= innerHeight
  ));
});
