# K. K. Impex – website

Static website for **K. K. Impex**, Jaipur: wholesaler, distributor and importer of furniture fasteners and fittings since 2008.
Plain HTML, CSS and vanilla JavaScript. No framework, no build step, no paid services. It is hosted free on GitHub Pages.

## Folder structure

```
index.html about.html services.html products.html faq.html contact.html 404.html   ← generated
products/<slug>.html          ← one generated page per product
css/style.css  js/main.js     ← design + behaviour (edit directly)
js/products.js                ← ALL product data (single source of truth)
img/products/*.webp|.jpg      ← product photos (cropped from the catalogue)
img/hero.*  img/og-image.jpg  favicon.*  apple-touch-icon.png
assets/KK_Impex_Catalogue.pdf
fonts/*.woff2                 ← self-hosted Inter + Sora (SIL Open Font License, see fonts/OFL-*.txt)
sitemap.xml robots.txt llms.txt site.webmanifest   ← generated
tools/config.py               ← SITE_URL (the one place for the site address)
tools/build_products.py       ← builds every page + sitemap/robots/llms.txt
tools/pages/*.html            ← body content of the main pages (edit text here)
tools/crop_images.py  tools/make_icons.py          ← one-off image scripts
tools/process_photos.py       ← new HD photos in photos-new/ → img/products/ (see photos-new/README.md)
tools/qa_static.py    tools/qa_browser.py          ← QA checks
```

> **Important:** the root `*.html` files are generated. To change page text, edit `tools/pages/<page>.html`.
> To change the header, footer, meta tags, schema or FAQ, edit `tools/build_products.py`. Then rebuild.

## Preview locally

```bash
python tools/build_products.py      # only needed after edits
python -m http.server 8000
```
Open <http://localhost:8000/>.

## Publish on your personal GitHub Pages

1. On GitHub, create a new **public** repository, e.g. `kk-impex`.
2. Set the address in `tools/config.py`:
   `SITE_URL = "https://<your-username>.github.io/kk-impex/"` (must end with `/`). Then run `python tools/build_products.py`.
3. Push the folder:
   ```bash
   git init
   git add .
   git commit -m "K. K. Impex website"
   git branch -M main
   git remote add origin https://github.com/<your-username>/kk-impex.git
   git push -u origin main
   ```
4. On the repo, go to **Settings › Pages › Build and deployment**, choose **Deploy from a branch**, then pick **main** and **/ (root)**, and click Save.
   After a minute or two the site is live at `https://<your-username>.github.io/kk-impex/`.

All internal links are relative, so the site works under `/kk-impex/` and at a domain root.

## Move to a custom domain later

1. Buy the domain (e.g. `kkimpex.in`).
2. In `tools/config.py` set `SITE_URL = "https://www.kkimpex.in/"` and run `python tools/build_products.py`.
   This rewrites every canonical, og:url, og:image, JSON-LD URL, the sitemap, the robots.txt sitemap line, `llms.txt` and the 404 page links.
3. Create a file named `CNAME` in the repo root containing one line: `www.kkimpex.in`.
4. At your domain registrar's DNS settings, add:
   - `CNAME` record: `www` → `<your-username>.github.io`
   - `A` records for the bare domain (`@`): `185.199.108.153`, `185.199.109.153`, `185.199.110.153`, `185.199.111.153`
5. Commit and push. In **Settings › Pages**, enter the custom domain and tick **Enforce HTTPS** once it is available.
6. In Google Search Console, add the new domain as a property and submit the new sitemap.

## Add or edit a product

1. Open `js/products.js`. Each product is **one line**:
   ```js
   {"id": "soss-hinge", "name": "Soss Hinge", "group": "hinges-catchers-channels", "details": ["Sizes 13x45, 16x60, 19x95, 25x118"], "image": "img/products/soss-hinge", "desc": "A soss hinge is ..."},
   ```
   - `id`: the URL slug and image file name (lowercase letters, numbers and hyphens).
   - `group`: one of the group ids at the top of the file.
   - `details`: verified sizes or finishes only. Use `[]` if unknown, and the site shows "Available in multiple sizes – ask for details".
   - `desc`: a short, factual description (no prices, no claims).
   Keep the file valid JSON: double quotes, and no comma after the last item.
2. Add three image files (see "Replace an image"): `img/products/<id>.webp` and `<id>.jpg` (800×800), plus `<id>-400.webp` (400×400).
3. Run `python tools/build_products.py`. This creates or updates the product page, the Products grid, the Home group counts, the contact-form list, the sitemap and llms.txt.
   To remove a product, delete its line, rebuild, and delete its old `products/<id>.html`.

## Replace an image

**New HD photos (recommended):** put them in `photos-new/` (file names in `photos-new/README.md`; loose names like
`Soss Hinge.jpeg` also match) and run `python tools/process_photos.py`. It trims each photo, centres the product on a
white square with even padding, exports the three files below, writes a before/after contact sheet
(`photos-new/_contact-sheet.jpg`) and rebuilds the site. Use `--dry-run` first to see the matches.

**By hand:**

Each product has three files with the same name: `<id>.webp` and `<id>.jpg` at 800×800, and `<id>-400.webp` at 400×400
(phones load the small one). Use a square photo of the product on a plain white background, with a little space around it.
A quick way to convert a new photo:
```bash
python -c "from PIL import Image; im=Image.open('new.jpg').convert('RGB').resize((800,800)); im.save('img/products/soss-hinge.webp',quality=82); im.save('img/products/soss-hinge.jpg',quality=82); im.resize((400,400)).save('img/products/soss-hinge-400.webp',quality=82)"
```
No rebuild is needed unless the file name changes.

The current photos were cropped from the catalogue PDF by `tools/crop_images.py`: frame removed, background made white,
product centred with even padding, upscaled 4× with Real-ESRGAN (free, local) and exported at 800 px. To re-run it, download
`realesrgan-ncnn-vulkan` from <https://github.com/xinntao/Real-ESRGAN/releases> and run
`python tools/crop_images.py --esrgan path/to/realesrgan-ncnn-vulkan.exe`. Products where the AI upscale changed the look are
listed in `NO_AI` in that script and are exported without it. Icons and the social preview image come from `tools/make_icons.py`.

## QA

```bash
python tools/qa_static.py                       # names, links, SEO table, schema, NAP, confirmed facts
python -m http.server 8000  # in another terminal
pip install playwright && python tools/qa_browser.py   # uses your installed Google Chrome; layout audit at 360–1440 px + screenshots
```

## Items waiting for the owner

See [TODO.md](TODO.md): GST number/invoice, return policy, per-product sizes and finishes, better photos, real reviews,
Google Business Profile, custom domain and Search Console. The published HTML contains no TODO comments.

The owner-confirmed business facts (hours, delivery, minimum order, payment, samples, strong points, buyer types,
top sellers) are defined once at the top of `tools/build_products.py`; change them there and rebuild.

## Off-site SEO checklist (do these yourself)

An honest note first: **nobody can guarantee a #1 ranking.** Rankings depend on competition, your Google Business Profile, reviews,
links from other sites, and time (usually weeks to months). This website gives you a strong technical and content foundation:
fast pages, clean HTML, structured data, a sitemap and AI-crawler access. The steps below do the rest.

- [ ] **Google Search Console**: add the property using the URL-prefix method with your site URL. Verify it with the **HTML file** method: download Google's file, put it in the repo root, and push. Then submit `sitemap.xml`. (If you prefer the meta-tag method, add the tag in `page()` in `tools/build_products.py` and rebuild.)
- [ ] **Bing Webmaster Tools**: sign in, **Import from Google Search Console**, then submit the sitemap. Bing powers ChatGPT search, so this matters for AI visibility.
- [ ] **Google Business Profile** (most important for local and "near me" searches): create or claim "K. K. Impex", Jaipur. Add the website link, phone +91 98294 33384, hours, photos and products. Ask real customers for reviews. Then add the profile URL to `sameAs` in `tools/build_products.py` and rebuild.
- [ ] **IndiaMART and ExportersIndia**: link these profiles to the new website, using exactly the same name (K. K. Impex), phone (+91 98294 33384) and city (Jaipur, Rajasthan).
- [ ] After publishing, test a few URLs in Google's **Rich Results Test** (<https://search.google.com/test/rich-results>): the home page, `faq.html` and one product page.
  Note: Product pages intentionally have no price, offers or reviews, because none are published. The test may say they are not eligible for *product rich results*. That is expected and honest; the structured data is still valid and helps Google and AI assistants understand the products.
- [ ] Optional: a custom domain (see above) builds trust and brand.
