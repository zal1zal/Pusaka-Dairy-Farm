# Pusaka Dairy Farm · From the farm to the family table

16 December 2026 · Design for review · feat/pusaka-storytelling · base 677600c

## Intent and decisions

A first-time visitor should understand what Pusaka sells, meet the world behind its goat milk and want to follow the next chapter. A returning buyer should reach the catalog in one action. Keep all visitor copy in Indonesian. Apply the experience to the entire customer site on phones and desktops.

The user selected cinematic AI-generated imagery and endorsed the nine-part storytelling direction. The visual details, sample copy, menu grouping and implementation choices below are my proposals.

## Approaches

| Approach | What visitors get | Trade-off |
| --- | --- | --- |
| Selected · DFA-style editorial journey | An immersive opening, stories about people and process, commitments, products and further reading. A grouped menu lets visitors jump ahead. | Requires carefully matched images and crops. Best fit for the requested flow and browsing experience. |
| Cinematic documentary | Full-screen scenes with long, tightly timed transitions | Heavier media and less freedom to skim or buy quickly |
| Product-led storefront | Filters and buying links immediately below the opening | Shorter buying path, little time to discover the farm |

Use [DFA](https://www.dfamilk.com/) as the reference for chapter order, hierarchy, navigation purpose and pacing. Before implementation styling, compare the live desktop and mobile reference visually, including open menus and scrolling. Adapt the cooperative's farmer profiles to farm activities and its brand directory to Pusaka products. Keep Pusaka's mark, original imagery and Indonesian copy. Exclude corporate login, careers, site search and unrelated business divisions. No new commerce system, admin redesign, backend work or deployment.

## Navigation and visual system

Use a sticky masthead with the white logo over the opening image, transitioning to a cream background and teal logo on scroll. Inner pages start solid. Keep the logo linked home and Cara Beli linked to /panduan. On desktop use wide dropdowns with a supporting image, a one-line introduction and grouped links. Only one opens at once. Use these destinations in both layouts.

| Label | Destination |
| --- | --- |
| Tentang Kami | Cerita Pusaka /#tentang, Kehidupan di Peternakan /#kehidupan, Komitmen Kami /#komitmen |
| Dari Peternakan | Perjalanan Susu /#perjalanan, Pemerahan /edukasi#pemerahan, Pasteurisasi dan Pembekuan /edukasi#pasteurisasi |
| Produk | Direct to /katalog |
| Edukasi | Semua Panduan /edukasi, Penyajian /edukasi#penyajian, FAQ /#faq |

Switch to a menu button and accordion drawer before labels wrap. Keep Produk directly accessible in the drawer. Support click, touch, keyboard, Escape with focus return, outside dismissal and closing on navigation. Contain focus and lock background scrolling only for the modal drawer. Offset anchor targets for the header, including when arriving from another page.

Pair a locally served bold editorial serif such as Lora with existing Poppins for body and controls. Use deep teal ink (#073F3B), warm cream (#FAF7EE), white and pale sage. Alternate edge-to-edge photography with generous open spreads. Use high-contrast text scrims, large headlines, short paragraphs and underlined arrow links. Reserve solid buttons for primary actions. Stack spreads in reading order on phones. Avoid repeated grids of boxed content, unnecessary badges and text baked into images.

## Home, in scroll order

1. **Opening** · One stable near-viewport image of goats in tropical morning light. Position the herd on the right and type on the left. On phones use a vertical crop with copy below the focal point. “Susu Kambing dari Pusaka” and a short invitation lead to “Kenali Pusaka” at #tentang, with “Lihat Produk” going directly to /katalog. A visible hint of the next scene encourages scrolling. Move the existing hero's manual story interaction into chapter four.
2. **Cerita Pusaka** · At #tentang, frame the farm's existing purpose of bringing goat milk to Indonesian families beside a close portrait of a goat. “Ikuti perjalanan susu” leads to #perjalanan.
3. **Dari peternakan ke rumah** · At #perjalanan, connect milking, pasteurization and freezing, and serving at home in a horizontal sequence that stacks on mobile. Each step links to its matching education anchor.
4. **Kehidupan di peternakan** · At #kehidupan, a wide photographic feature pairs a scene with a short vignette. Previous and next buttons and a visible count switch between preparing feed, caring for goats and preparing for milking. Announce changes, keep focus stable and never auto-advance.
5. **Komitmen kami** · At #komitmen use an image beside three expandable topics on cleanliness, handling milk and clear product information. Each opens concise guidance from existing content and links to the relevant education or catalog destination. Avoid invented certifications, staff biographies, quotes, health benefits or process guarantees.
6. **Produk kami** · A full-width milk-pouring scene introduces frozen pasteurized goat milk. “Buka Katalog” goes to /katalog. Keep prices and availability in the live catalog. The home page remains usable with the API offline.
7. **Cerita dan edukasi** · Two image-led reading links take visitors directly to processing and serving guidance. Follow with the existing accessible FAQ at #faq.
8. **Sajikan di rumah** · A warm family-table photograph closes the narrative. Offer “Lihat Produk” and “Cara Beli” with the same destinations as the header.
9. **Footer** · Deep teal, white logo, grouped exploration and support links, configured valid social contacts, copyright and a readable disclosure that AI farm scenes and sample packaging are illustrative.

## Beyond the homepage

- /edukasi becomes a photo essay with the three anchored chapters above, current guidance, FAQ and catalog links. /panduan gives the existing three purchasing steps a numbered layout and a clear return to the catalog.
- /katalog uses a compact introduction followed immediately by filters and product results. Preserve category, variant, size, reset, counts, pagination, empty results, retry, loading and API failure behavior. Retain the explicit Contoh disclosure for preview data.
- /katalog/[slug] and /katalog/contoh/[slug] share a gallery and readable product information layout. Preserve existing data, storage guidance, marketplace button semantics, click tracking, missing product and failure states. Samples remain clearly labeled and cannot be purchased. Keep product images tied to their data.
- Keep changes scoped to customer routes and shared customer components. The other agent's uncommitted chatbot mount is absent from this base. Preserve the customer layout integration point and leave space for floating controls. Reconcile the mount once when branches are integrated. Do not edit chatbot internals or claim integrated validation before it is available.

## Delivery constraints and checks

Generate a coherent set of original stills for the scenes above, with consistent Indonesian farm architecture, goats, light and color. Reuse related crops for secondary pages. Inspect for anatomy, artifacts and misleading labels. Record generated assets in docs/site-assets.md. Use responsive local images with reserved dimensions, preload only the initial hero and lazy-load lower scenes. Retain existing illustrations as fallbacks.

Use the existing Next.js App Router, server-rendered content and small interactive components. Keep native scrolling. Use smooth anchor travel, subtle image movement and short opacity and position transitions on entry. No scroll capture, forced snapping or loading sequence. Reduced motion disables parallax, smooth travel and reveals. Core content stays visible if animation initialization fails.

Verify at 360, 768 and 1440 px and on a short phone viewport. Check hero crops, sticky navigation, all menu targets, back navigation, story controls, FAQ deep links, keyboard focus, reduced motion, readable contrast, 44 px touch targets and absence of horizontal overflow. Review the full scroll visually against DFA and check image loading and layout stability in a production build.

Run lint, typecheck, build and browser tests with Node 24. Update the existing mobile hero test to cover the relocated story interaction and stable opening. Retain its navigation, sticky header and FAQ assertions. Exercise catalog and detail paths with live-shaped fixtures, empty and failed responses. Verify marketplace tracking without placing orders. Leave exact spacing, image encoding, component boundaries and transition timings to the builder.
