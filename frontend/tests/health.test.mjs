import assert from "node:assert/strict";
import test from "node:test";
import { chromium } from "playwright-core";

// Use the running development servers. No credentials or DB access in the browser.
const origin = process.env.TEST_ORIGIN ?? "http://localhost:3000";

test("status page distinguishes API errors from database readiness and recovers", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 780 } });
  page.setDefaultTimeout(10000);
  page.setDefaultNavigationTimeout(30000);
  const api = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";
  const health = new URL("/api/v1/health", api).href;
  const ready = `${health}/ready`;
  const show = (text) => page.getByText(text, { exact: true }).waitFor();
  const retry = () => page.getByRole("button", { name: "Periksa lagi" }).click();

  let release;
  const gate = new Promise((resolve) => { release = resolve; });
  await page.route(health, async (route) => {
    await gate;
    await route.continue();
  }, { times: 1 });
  const liveResponse = page.waitForResponse(health);
  const dbResponse = page.waitForResponse(ready);
  await page.goto(origin + "/status");
  await show("Pusaka Dairy Farm");
  await show("Memeriksa…");
  release();
  assert.equal((await liveResponse).status(), 200);
  const db = await (await dbResponse).json();
  await show("Terhubung");
  await show({
    not_configured: "Belum dikonfigurasi",
    unavailable: "Tidak tersedia",
    ready: "Siap",
  }[db.database]);
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));

  await page.route(health, (route) => route.abort("connectionrefused"), { times: 1 });
  await retry();
  await show("Tidak terhubung");
  await page.route(health, (route) => route.fulfill({
    status: 500, json: { detail: "private detail" },
    headers: { "Access-Control-Allow-Origin": origin },
  }), { times: 1 });
  await retry();
  await show("Kesalahan HTTP 500");
  assert.doesNotMatch(await page.locator("body").innerText(), /private detail/);
  await retry();
  await show("Terhubung");
});
