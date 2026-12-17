import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright-core";

test("Tanya Pusaka answers from the website and handles failure on mobile", async t => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 700 } });
  page.setDefaultTimeout(6000);
  await page.goto("http://localhost:3000");
  const open = page.getByRole("button", { name: "Tanya Pusaka" });
  assert.equal(await open.count(), 1);
  await open.click();
  const dialog = page.getByRole("dialog");
  await dialog.getByText("Cara menyimpan susu").click();
  await dialog.getByText(/freezer/).waitFor();
  const input = dialog.getByRole("textbox");
  await input.fill("Susu kambing bisa menyembuhkan asma?");
  await input.press("Enter");
  await dialog.getByText(/dokter/).waitFor();
  await page.route("**/api/v1/chat", route => route.abort(), { times: 1 });
  await input.fill("halo");
  await input.press("Enter");
  await dialog.getByRole("button", { name: "Coba lagi" }).click();
  await dialog.getByText(/selamat datang/i).waitFor();
  assert.ok(await dialog.evaluate(el => el.scrollWidth <= el.clientWidth && el.offsetHeight <= innerHeight));
  await page.keyboard.press("Escape");
  assert.ok(await open.evaluate(el => document.activeElement === el));
});
