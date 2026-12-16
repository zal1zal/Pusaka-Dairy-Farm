# Pusaka Storytelling Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Give Indonesian visitors a continuous farm-to-table story and a short path to the existing catalog.

**Architecture:** Scope shared styling and navigation to the customer layout. Server-render the narrative and guides, isolating interactive navigation and story controls in client components. Retain existing API and catalog state.

**Tech Stack:** Node 24, Next.js 16.5.1 App Router, React 19, TypeScript, CSS, local Fontsource, Playwright Core with Chrome.

**Spec:** [Approved design](../specs/2026-12-16-pusaka-storytelling-design.md)

## Global Constraints

- Work only in Pusaka-Dairy-Storytelling on feat/pusaka-storytelling. No backend, admin, chatbot internals or deployment changes.
- Indonesian visitor copy, original illustrative AI stills, existing brand and product data. No fabricated claims.
- Deep teal #073F3B, cream #FAF7EE, white and pale sage. Local Lora Bold and Poppins.
- Native scrolling, 44 px targets, visible focus, no motion dependence, 360, 768 and 1440 px plus a short phone.
- Run commands in frontend using Node 24.13.1 from ~/.nvm. Read installed Next guides for layouts, images and client boundaries before coding. Use npm ci in this worktree only.
- Existing tests expect localhost:3000 and API localhost:8000. Check port ownership first. If occupied by another frontend, parameterize test origins and mock CORS headers with TEST_ORIGIN, defaulting to http://localhost:3000. Use a free local port for this build. Keep real API checks separate from stubbed tests.

## Review Focus

1. Rotating with the drawer open releases background scroll and focus.
2. A direct FAQ visit on a short screen clears the sticky masthead.
3. Reduced motion leaves every chapter readable.
4. Back navigation from an education deep link returns to the journey.
5. A failed second catalog page retains the first page and can retry without duplicates.

---

## File map

Paths below use C = src/app/(customer), F = src/components, P = public/assets/story.
C/layout.tsx and C/farm.css own the customer shell and common styles. F/farm.tsx owns navigation and Arrow. C/page.tsx and new F/FarmStories.tsx own the narrative and its controls. New C/story.css owns chapter layouts and motion. C/edukasi/page.tsx and C/panduan/page.tsx own guides. C/katalog/page.tsx and F/catalog/{ProductCard,ProductView}.tsx own shopping presentation. Browser assertions use tests/home.test.mjs, new tests/guides.test.mjs and tests/catalog.test.mjs. Keep tests/health.test.mjs unchanged except for origin configuration if needed.

## Task 1 · Shared masthead and footer

**Files** C/layout.tsx, C/farm.css, F/farm.tsx, package.json, package-lock.json, tests/home.test.mjs.
**Interfaces** Keep Navigation() and Arrow() JSX exports. Navigation reads usePathname(), renders a banner with a named nav and uses the approved link table. Preserve Hero until task 2.

- [ ] Inspect live DFA at desktop and mobile widths, opening menus and scrolling. Record reference observations in ../docs/site-assets.md alongside the adaptations.
- [ ] Add “drawer rotation and focus” and “desktop menus” tests. At 360×600 open Buka menu and run the following. Then check all approved hrefs and repeat opening and dismissing each desktop group with Escape and outside click.
```js
assert.equal(await page.getByRole("dialog").count(), 1);
await page.setViewportSize({width:1440,height:900});
await page.getByRole("dialog").waitFor({state:"detached"});
assert.notEqual(await page.evaluate(() => getComputedStyle(document.body).overflow), "hidden");
assert.equal(await page.evaluate(() => document.activeElement.closest("header") !== null), true);
```
- [ ] Run node --test --test-name-pattern='drawer rotation|desktop menus' tests/home.test.mjs against npm run dev. Expect missing dialog and dropdowns.
- [ ] Install @fontsource/lora, import latin-700.css in C/layout.tsx and style the scoped shell. Implement native modal drawer, focus restoration on breakpoint changes, accordion groups, single desktop disclosure, solid inner header and scroll state. Keep the skip link, validated contacts, footer disclosure and a clear floating chat area.
- [ ] Repeat targeted tests. Expect both pass. Check keyboard tab order and mobile Produk access.
- [ ] Commit only these files and reference notes with git commit -m "Build responsive Pusaka navigation and footer".

## Task 2 · Story and imagery

**Files** C/page.tsx, C/story.css, F/FarmStories.tsx, F/farm.tsx, P/*.webp, ../docs/site-assets.md, tests/home.test.mjs.
**Interfaces** Replace Hero with a server opening in Home(). FarmStories() returns JSX and owns an index from 0 to 2. Keep Questions() and Arrow().

- [ ] Replace the old hero swap assertions with “story chapters and motion” under reducedMotion reduce at 360×600. Keep the existing sticky header, FAQ clearance, catalog and width checks, opening Edukasi before FAQ. Add a direct /#faq visit and repeat clearance assertions.
```js
assert.equal(await page.locator("h1").innerText(), "Susu Kambing dari Pusaka");
for (const id of ["tentang","perjalanan","kehidupan","komitmen","faq"]) {
  assert.equal(await page.locator("#"+id).evaluate(el => getComputedStyle(el).opacity), "1");
}
await page.getByRole("button",{name:"Cerita berikutnya"}).click();
assert.match(await page.locator("#kehidupan [role=status]").innerText(), /2\s*\/\s*3/);
assert.equal(await page.locator("h1").count(),1);
```
- [ ] Run node --test tests/home.test.mjs. Expect missing new headline and chapter controls.
- [ ] Generate and inspect original morning herd, goat portrait, feed, care, milking, handling, pouring and family table stills. Save optimized local assets and mobile hero crop, document provenance and fallbacks. Check anatomy, crops and absence of invented packaging.
- [ ] Implement chapters 1–8 in approved order with chapter 9 supplied by task 1. Use responsive images, reserve dimensions, prioritize only the active hero crop. Use native details for commitments and CSS progressive scroll effects with fully visible defaults. Keep FAQ and home independent of API availability.
- [ ] Run node --test tests/home.test.mjs. Expect pass. Check both story directions, no automatic rotation, disclosure links, image failure readability and motion disabled.
- [ ] Commit task paths with git commit -m "Tell the Pusaka farm story in eight homepage chapters".

## Task 3 · Reading and buying guides

**Files** C/edukasi/page.tsx, C/panduan/page.tsx, C/farm.css, tests/guides.test.mjs.
**Interfaces** Education() provides #pemerahan, #pasteurisasi and #penyajian. Guide() retains the three ordered purchase steps. Both consume task 1 shell and task 2 imagery.

- [ ] Add “journey deep links and return” from /#perjalanan using the existing Chrome harness. For each of the three IDs run the following, waiting for scrolling to settle. Visit /panduan and check the purchase assertions separately.
```js
await page.locator('#perjalanan a[href="/edukasi#'+id+'"]').first().click();
await page.waitForURL("**/edukasi#"+id);
assert.ok(await page.locator("#"+id).evaluate(el => el.getBoundingClientRect().top >= document.querySelector("header").getBoundingClientRect().bottom));
await page.goBack();
await page.waitForURL("**/#perjalanan");
```
```js
assert.equal(await page.locator("main ol li").count(),3);
assert.equal(await page.locator('main a[href="/katalog"]').count(),1);
```
- [ ] Run node --test tests/guides.test.mjs. Expect missing education anchors.
- [ ] Build the photo essay and numbered guide, preserving the guidance, FAQ and catalog links. Apply shared scroll margins to headings.
- [ ] Repeat the guide test. Expect pass at 360 and 1440 px.
- [ ] Commit task paths with git commit -m "Connect education and buying guides to the farm journey".

## Task 4 · Catalog continuity and final verification

**Files** C/katalog/page.tsx, C/farm.css, F/catalog/ProductCard.tsx, F/catalog/ProductView.tsx, tests/catalog.test.mjs.
**Interfaces** Retain ProductView({product, preview}) and existing ProductCard props, listProducts, ExampleView and MarketplaceBuyButton contracts. The base renders direct external links without a frontend tracking handler. Verify original destinations and any existing tracking integration at merge time. Do not introduce analytics.

- [ ] Add “retry next page” with the existing product fixture, cursor two, then 503, then a distinct second code and null cursor. Assert the new compact catalog header and retained results.
```js
assert.equal(await page.locator("main .catalog-intro h1").count(),1);
await page.getByText("Muat lebih banyak").click();
await page.getByText("Coba lagi").waitFor();
assert.equal(await page.locator("main article").count(),1);
await page.getByText("Coba lagi").click();
await page.locator("main article").nth(1).waitFor();
assert.equal(await page.locator("main article").count(),2);
```
- [ ] Run node --test --test-name-pattern='retry next page' tests/catalog.test.mjs. Expect missing catalog intro.
- [ ] Implement compact .catalog-intro, responsive filters, result cards, detail gallery and readable status styling. Preserve preview guards, counts, retry, marketplace labels and storage information. Check missing slug and failed detail states.
- [ ] Run node --test tests/catalog.test.mjs with API available. Expect all cases pass, including preview restrictions, filter reset and both external link destinations. Avoid real purchases.
- [ ] Stop only this worktree's dev process. Run npm run lint && npm run typecheck && npm run build. Start npm run start on the selected port and run npm test. Record any unavailable service separately from fixture results.
- [ ] Compare production screenshots and full scroll to DFA at all specified widths. Check focus, contrast, tap sizes, horizontal overflow, loading stability, anchors, mobile cropping and reduced motion. Verify git diff --check and review changes against 677600c for scope.
- [ ] Commit task paths with git commit -m "Align catalog and product details with the customer site". Confirm clean branch and record deferred chatbot integration.

