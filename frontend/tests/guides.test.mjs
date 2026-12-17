import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
const origin = process.env.TEST_ORIGIN ?? "http://localhost:3000";

for (const [width,height] of [[360,540],[768,1024],[1440,900]]) {
  test("journey deep links and return at " + width, async t => {
    const browser = await chromium.launch({ channel: "chrome" });
    t.after(() => browser.close());
    const page = await browser.newPage({ viewport: { width,height } });
    page.setDefaultTimeout(5000);
    page.setDefaultNavigationTimeout(30000);
    await page.goto(origin + "/#perjalanan");
    for (const id of ["pemerahan","pasteurisasi","penyajian"]) {
      await page.locator('#perjalanan a[href="/edukasi#'+id+'"]').first().click();
      await page.waitForURL("**/edukasi#"+id);
      await page.waitForFunction(async id => {
        const rect = document.getElementById(id)?.getBoundingClientRect();
        await document.fonts.ready;
        for (let frame = 0; frame < 6; frame++) {
          await new Promise(requestAnimationFrame);
          if (!rect || document.getElementById(id)?.getBoundingClientRect().top !== rect.top) return false;
        }
        return rect.top >= document.querySelector("header").getBoundingClientRect().bottom && rect.bottom <= innerHeight;
      }, id);
      assert.ok(await page.locator("#"+id).evaluate(el => el.getBoundingClientRect().top >= document.querySelector("header").getBoundingClientRect().bottom));
      assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
      await page.goBack();
      await page.waitForURL("**/#perjalanan");
      await page.waitForFunction(() => {
        const journey = document.getElementById("perjalanan");
        if (!journey) return false;
        const { top, bottom, left, right } = journey.getBoundingClientRect();
        return top < innerHeight && bottom > 0 && left < innerWidth && right > 0;
      });
    }
  });

  test("purchase guide at " + width, async t => {
    const browser = await chromium.launch({ channel: "chrome" });
    t.after(() => browser.close());
    const page = await browser.newPage({ viewport: { width,height } });
    await page.goto(origin + "/panduan");
    assert.equal(await page.locator("main ol li").count(),3);
    assert.equal(await page.locator('main a[href="/katalog"]').count(),1);
    assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  });
}
