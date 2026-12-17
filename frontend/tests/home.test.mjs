import test from "node:test";
import assert from "node:assert/strict";
import { chromium } from "playwright-core";
const origin = process.env.TEST_ORIGIN ?? "http://localhost:3000";

test("story chapters and motion", async (t) => {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: { width: 360, height: 600 }, reducedMotion: "reduce" });
  page.setDefaultTimeout(5000);
  page.setDefaultNavigationTimeout(30000);
  await page.goto(origin);
  assert.equal(await page.locator("h1").innerText(), "Susu Kambing dari Pusaka");
  for (const selector of [".story .morning img", ".story .spread:not(#faq) > div", ".story li"]) {
    const targets = page.locator(selector);
    assert.ok(await targets.count());
    assert.ok(await targets.evaluateAll(nodes => nodes.every(el => {
      const style = getComputedStyle(el);
      return style.animationName === "none" && style.opacity === "1" && style.transform === "none";
    })));
  }
  for (const id of ["tentang","perjalanan","kehidupan","komitmen","faq"]) {
    assert.equal(await page.locator("#"+id).evaluate(el => getComputedStyle(el).opacity), "1");
  }
  await page.getByRole("button",{name:"Cerita berikutnya"}).click();
  assert.match(await page.locator("#kehidupan [role=status]").innerText(), /2\s*\/\s*3/);
  assert.equal(await page.locator("h1").count(),1);
  await page.getByRole("button",{name:"Cerita sebelumnya"}).click();
  assert.match(await page.locator("#kehidupan [role=status]").innerText(), /1\s*\/\s*3/);
  for (const topic of await page.locator("#komitmen details").all()) {
    await topic.locator("summary").click();
    assert.ok(await topic.locator("a").isVisible());
  }
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.getByRole("button", { name: "Buka menu" }).click();
  await page.getByRole("navigation").getByText("Produk").click();
  await page.waitForURL("**/katalog");
  assert.ok(await page.evaluate(() => document.documentElement.scrollWidth <= innerWidth));
  await page.getByRole("button", { name: "Buka menu" }).click();
  await page.getByRole("button", {name:"Edukasi"}).click();
  await page.getByRole("navigation").getByText("FAQ").click();
  await page.waitForURL("**/#faq");
  await checkFAQ(page);
  await page.goto("about:blank");
  await page.goto(origin + "/#faq");
  await checkFAQ(page);
});

async function checkFAQ(page) {
  const header = await page.getByRole("banner").boundingBox();
  assert.equal(header.y, 0);
  assert.ok(await page.locator("#faq h2").evaluate((el, bottom) =>
    el.getBoundingClientRect().top >= bottom, header.height));
  assert.ok(await page.locator("#faq summary").first().evaluate(el =>
    el.getBoundingClientRect().top >= 0 && el.getBoundingClientRect().bottom <= innerHeight
  ));
}

const groups = {
  "Tentang Kami": ["/#tentang", "/#kehidupan", "/#komitmen"],
  "Dari Peternakan": ["/#perjalanan", "/edukasi#pemerahan", "/edukasi#pasteurisasi"],
  Edukasi: ["/edukasi", "/edukasi#penyajian", "/#faq"],
};

async function openHome(t, width, height) {
  const browser = await chromium.launch({ channel: "chrome" });
  t.after(() => browser.close());
  const page = await browser.newPage({ viewport: {width, height} });
  await page.goto(origin);
  page.setDefaultTimeout(3500);
  page.setDefaultNavigationTimeout(30000);
  return page;
}

test("drawer rotation and focus", async t => {
  const page = await openHome(t, 360, 600);
  await page.getByRole("button", {name:"Buka menu"}).click();
  assert.equal(await page.getByRole("dialog").count(), 1);
  assert.equal(await page.getByRole("dialog").getByText("Produk").getAttribute("href"), "/katalog");
  await page.setViewportSize({width:1440,height:900});
  await page.getByRole("dialog").waitFor({state:"detached"});
  assert.notEqual(await page.evaluate(() => getComputedStyle(document.body).overflow), "hidden");
  assert.equal(await page.evaluate(() => document.activeElement.closest("header") !== null), true);
});

test("desktop menus", async t => {
  const page = await openHome(t, 1440, 900);
  const header = page.getByRole("banner");
  for (const [name, hrefs] of Object.entries(groups)) {
    const button = header.getByRole("button", {name});
    await button.click();
    for (const href of ["/", "/panduan", "/katalog", ...hrefs])
      await header.locator('a[href="' + href + '"]').waitFor();
    await page.keyboard.press("Tab");
    assert.equal(await page.evaluate(() => document.activeElement.getAttribute("href")), hrefs[0]);
    await page.keyboard.press("Escape");
    assert.equal(await button.evaluate(el => el === document.activeElement), true);
    await button.click();
    await page.mouse.click(10, 750);
    assert.equal(await button.getAttribute("aria-expanded"), "false");
  }
});

test("hover menus dismiss on Escape outside the navigation and on pointer exit", async t => {
  const page = await openHome(t, 1440, 900);
  const logo = page.getByRole("banner").getByRole("link", {name:"Pusaka Farm"});
  const trigger = page.getByRole("button", {name:"Tentang Kami"});
  const link = page.getByRole("navigation").getByText("Cerita Pusaka");
  await logo.focus();
  await trigger.hover();
  await link.waitFor();
  await page.keyboard.press("Escape");
  await link.waitFor({state:"hidden"});
  assert.ok(await logo.evaluate(el => document.activeElement === el));

  await page.mouse.move(10, 750);
  await trigger.hover();
  await link.hover();
  await page.mouse.move(10, 750);
  await link.waitFor({state:"hidden"});

  await trigger.focus();
  await page.keyboard.press("Enter");
  await page.keyboard.press("Tab");
  await link.hover();
  await page.mouse.move(10, 750);
  assert.ok(await link.evaluate(el => document.activeElement === el));
});
