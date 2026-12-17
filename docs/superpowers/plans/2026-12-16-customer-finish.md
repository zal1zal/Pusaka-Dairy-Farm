# Customer website implementation plan

**Goal:** Complete the Indonesian customer journey through marketplace referral.
**Architecture:** Next.js App Router with typed FastAPI reads. Keep examples local and only show them after a successful empty response. Use existing Poppins and teal design.
**Spec:** DATABASE_ARCHITECTURE.md §3.1 and docs/site-assets.md.

## Review focus
Empty vs unavailable data, cursor boundaries, invalid slugs, example purchase prevention, missing contact settings.

### Catalog 3.3–3.4
- [ ] Add mobile browser coverage in frontend/tests/catalog.test.mjs for narrowing examples and opening detail; verify failure.
- [ ] Update katalog/page.tsx, ProductCard.tsx and katalog/[slug]/page.tsx. Keep pagination and quick view, add category and size filters, separate example URLs and interactive gallery.
- [ ] Verify live and example paths, including unavailable states.
### Content 3.5–3.9
- [ ] Update edukasi, panduan, footer, and metadata; retain noindex for unapproved content.
- [ ] Check responsive layout, keyboard access, image sizes and links.
### Delivery 3.10
- [ ] Run npm test, lint, build, review, commit, push and open PR to main.
