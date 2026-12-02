# K. K. Impex – open items

Items waiting for the owner (Mr. Darshan Khandelwal) or for a setup step. Until each one is
confirmed, the website leaves it out instead of guessing.

## Done (confirmed by the owner, now on the site)

- [x] Business type (wholesaler, distributor & importer – not retail), business hours, delivery area and time,
      minimum order, payment, paid samples, the 6 strong points, the 7 buyer types, top sellers, industrial staples.
      All of these live in `tools/build_products.py` (`HOURS`, `ORDERING`, `STRONG_POINTS`, `BUYERS`, `TOP_SELLERS`, `FAQS`)
      and `js/products.js` (group `note`).
- [x] Location: city only (Jaipur, Rajasthan, India) on the Contact page and in the footer. No street address or map, by choice.

## Confirm with the owner

- [ ] **GST number / GST invoice** – whether to show the GSTIN and mention GST invoices (Contact page, footer, schema `taxID`).
- [ ] **Return / replacement policy** – then add an FAQ entry (`FAQS` in `tools/build_products.py`).
- [ ] **Per-product sizes and finishes** – many products show "Available in multiple sizes – ask for details".
      Add the confirmed sizes to `details` in `js/products.js`.
- [ ] **Better product photos** – 14 products now use the owner's photos (Dec 2026). Still on catalogue images:
      Nailer (new photo was taken inside its box), Tee Nuts, Iron D Nut, JCB / Pan Head Allen Bolt and Dry Wall Screws
      (new photos were less sharp), plus the 8 products with no new photo. Re-shoot on a plain white sheet, in focus,
      then run `python tools/process_photos.py --keep-sharper` (see `photos-new/README.md`).
- [ ] **Real customer reviews** – only after the owner collects genuine reviews (e.g. on Google Business Profile).
      Never invent or paraphrase them.

## Setup steps

- [ ] **Google Business Profile** – create or claim "K. K. Impex", Jaipur; then add its URL to `SAME_AS` in `tools/build_products.py`.
- [ ] **Custom domain** – see "Move to a custom domain later" in `README.md`.
- [ ] **Google Search Console verification** – easiest: upload Google's HTML verification file to the repo root.
      Or add the `<meta name="google-site-verification" …>` tag in `page()` in `tools/build_products.py`. Then submit `sitemap.xml`.

After any change: `python tools/build_products.py`, then run the QA scripts (see README).
