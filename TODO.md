# K. K. Impex – open items

Items waiting for the owner (Mr. Darshan Khandelwal) or for a setup step. Until each one is
confirmed, the website leaves it out instead of guessing.

## Confirm with the owner

- [ ] **Street address and Google Map** – then add them to the Contact page (`tools/pages/contact.html`, under "Location")
      and to the `address` in the schema (`org_schema()` in `tools/build_products.py`).
- [ ] **Business hours** – Contact page and footer contact block (`footer()` in `tools/build_products.py`).
- [ ] **Delivery areas and delivery time** – "Pan-India Supply & Imports" card on the Services page.
- [ ] **Minimum order quantity and payment options** – "Wholesale Supply" card on the Services page.
- [ ] **Samples** – "Catalogue & Product Guidance" card on the Services page.
- [ ] **FAQ additions** once the four points above are confirmed: minimum order, payment options, samples,
      delivery time (`FAQS` in `tools/build_products.py`).
- [ ] **Final "Why choose us" points** – Home page "Why K. K. Impex" section (`tools/pages/index.html`).
- [ ] **Final "Who we supply" list** – Home page "Who we supply" section (`tools/pages/index.html`).

## Setup steps

- [ ] **Google Search Console verification** – easiest: upload Google's HTML verification file to the repo root.
      Or add the `<meta name="google-site-verification" …>` tag in `page()` in `tools/build_products.py`.
- [ ] **Google Business Profile URL** – once the profile exists, add it to `SAME_AS` in `tools/build_products.py`.

After any change: `python tools/build_products.py`, then run the QA scripts (see README).
