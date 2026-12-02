"""Build the K. K. Impex static site.

Reads js/products.js (product data) and tools/config.py (SITE_URL), then writes:
  index.html about.html services.html products.html faq.html contact.html 404.html
  products/<slug>.html (one per product)
  sitemap.xml robots.txt llms.txt site.webmanifest

Usage (from the repo root):  python tools/build_products.py
Page content lives in tools/pages/*.html; header, footer, meta tags and schema are added here.
"""
import datetime
import html
import json
import os
import re
import sys
from urllib.parse import quote

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, os.path.join(ROOT, "tools"))
from config import SITE_URL  # noqa: E402

assert SITE_URL.endswith("/"), "SITE_URL must end with /"
TODAY = datetime.date.today().isoformat()

# ---------------------------------------------------------------- company facts (owner-confirmed only)
NAME = "K. K. Impex"
PHONE = "+91 98294 33384"
PHONE_SCHEMA = "+91-98294-33384"
TEL = "tel:+919829433384"
EMAIL = "darshan2k123@yahoo.com"
WA = "https://wa.me/919829433384"
CITY = "Jaipur, Rajasthan"
TAGLINE = "Deals in: Furniture Fasteners, Screws, Nails, D Nuts, Soss Hinges"
SUMMARY = ("K. K. Impex is a Jaipur-based wholesaler, distributor and importer of furniture fasteners and fittings, "
           "established in 2008 by Mr. Darshan Khandelwal.")
# Same sentence without the city, for visible page text (the city stays in schema, meta descriptions, llms.txt,
# the Contact address line and the footer contact block).
SUMMARY_PAGE = ("K. K. Impex is a wholesaler, distributor and importer of furniture fasteners and fittings, "
                "established in 2008 by Mr. Darshan Khandelwal.")
HOURS = "Monday – Saturday, 10 AM – 7 PM (IST)"
HOURS_SHORT = "Mon – Sat, 10 AM – 7 PM IST"
# "Ordering & delivery" block (Services + Contact); the FAQ, About facts and llms.txt use the same facts.
ORDERING = [("Delivery", "All over India"), ("Delivery time", "Usually 1–3 days"),
            ("Minimum order", "Minimum order applies – ask on WhatsApp"),
            ("Payment", "Advance, via UPI / bank transfer"), ("Samples", "Paid samples available"),
            ("Business hours", HOURS)]
BUYERS = ["Furniture manufacturers", "Modular kitchen & wardrobe makers", "Carpenters & wood workshops",
          "Sofa & upholstery makers", "Hardware shops & dealers", "Wooden packaging & crate makers", "Builders"]
TOP_SELLERS = ["t-series-16-gauge-brad-nails", "f-nails-brad-nails-18-gauge", "80-series-staple-pins",
               "100-series-u-pins", "iron-d-nut", "zinc-alloy-d-nut", "tee-nuts", "chip-board-screws"]
CATALOGUE = "assets/KK_Impex_Catalogue.pdf"
SAME_AS = ["https://www.indiamart.com/kk-impex-rajasthan/", "https://www.exportersindia.com/k-k-impex/"]


def esc(s):
    return html.escape(s, quote=True)


def wa_link(text):
    return WA + "?text=" + quote(text, safe="")


def enquiry_text(name):
    return (f"Hello K. K. Impex, I'm interested in {name}.\nSize:\nQuantity:\nCity:\n"
            "Please share price and availability.")


WA_LINK = WA   # general buttons (hero, Get Price, floating button, CTA bands): no prefilled text


# ---------------------------------------------------------------- data
def load_data():
    src = open(os.path.join(ROOT, "js", "products.js"), encoding="utf-8").read()
    body = src[src.index("=", src.index("window.KK_DATA =")) + 1: src.rindex("}") + 1]
    data = json.loads(body)
    groups = {g["id"]: g for g in data["groups"]}
    for p in data["products"]:
        assert p["group"] in groups, f"Unknown group {p['group']} for {p['id']}"
        assert re.fullmatch(r"[a-z0-9-]+", p["id"]), f"Bad id {p['id']}"
        for ext in ("webp", "jpg"):
            assert os.path.exists(os.path.join(ROOT, f"{p['image']}.{ext}")), f"Missing image {p['image']}.{ext}"
    ids = [p["id"] for p in data["products"]]
    assert len(ids) == len(set(ids)), "Duplicate product id"
    return data["groups"], groups, data["products"]


GROUP_LIST, GROUPS, PRODUCTS = load_data()
BY_ID = {p["id"]: p for p in PRODUCTS}
COUNT = len(PRODUCTS)
GROUP_COUNT = len(GROUP_LIST)
NUM_WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
GROUPS_WORD = NUM_WORDS[GROUP_COUNT] if GROUP_COUNT < len(NUM_WORDS) else str(GROUP_COUNT)


def and_list(items, sep=", "):
    return items[0] if len(items) == 1 else sep.join(items[:-1]) + (";" if sep == "; " else "") + " and " + items[-1]


# The six strong points (Home "Why K. K. Impex" and About "Why choose us"): (icon, title, text)
STRONG_POINTS = [
    ("boxes", "Ready stock", "Ready stock in our own warehouse, with separate storage sections."),
    ("tag", "Bulk / wholesale prices", "Wholesale prices for bulk orders. Prices are shared on enquiry."),
    ("truck", "Fast delivery", "Delivered all over India, usually in 1–3 days."),
    ("shield", "Quality checked", "Products are checked before supply."),
    ("grid", f"Wide range ({COUNT}+ products)", "Screws, bolts, D nuts, hinges, nails, pins, pneumatic tools and bed fittings."),
    ("calendar", "In business since 2008", "Established in 2008 by Mr. Darshan Khandelwal."),
]


def in_group(gid):
    return [p for p in PRODUCTS if p["group"] == gid]


def alt(p):
    return f"{p['name']} for furniture and woodwork – K. K. Impex, Jaipur"


# ---------------------------------------------------------------- icons (inline SVG, stroke = currentColor)
def svg(paths, vb="0 0 32 32", sw="1.6", fill="none"):
    return (f'<svg viewBox="{vb}" fill="{fill}" stroke="currentColor" stroke-width="{sw}" '
            f'stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">{paths}</svg>')


ICONS = {
    "screw": svg('<path d="M9 5h14l-3 4.5h-8z"/><path d="M13 9.5v14.5l3 4 3-4V9.5"/><path d="M13 13l6 2M13 17l6 2M13 21l6 2"/>'),
    "bolt": svg('<rect x="9.5" y="4" width="13" height="7" rx="1.8"/><path d="M14 7.5l1-1.6h2l1 1.6-1 1.6h-2z"/><path d="M13 11v16.5h6V11"/><path d="M13 15l6 1.5M13 19l6 1.5M13 23l6 1.5"/>'),
    "dnut": svg('<path d="M7 7h18v3.5H7z"/><path d="M10.5 10.5l1.2 16.5h8.6l1.2-16.5"/><path d="M11 14.5h10M11.3 18.5h9.4M11.6 22.5h8.8"/><path d="M14 7V5h4v2"/>'),
    "hinge": svg('<rect x="3.5" y="8" width="10.5" height="16" rx="3.5"/><rect x="18" y="8" width="10.5" height="16" rx="3.5"/><path d="M14 12.5h4M14 16h4M14 19.5h4"/><circle cx="8.7" cy="12" r="1.4"/><circle cx="8.7" cy="20" r="1.4"/><circle cx="23.3" cy="12" r="1.4"/><circle cx="23.3" cy="20" r="1.4"/>'),
    "nail": svg('<path d="M5 24V9h11v15"/><path d="M8 24V12h5v12"/><path d="M21 6h6"/><path d="M24 6v18l0 0"/><path d="M22.8 24l1.2 3.5 1.2-3.5"/>'),
    "dowel": svg('<g transform="rotate(-30 16 16)"><rect x="4" y="12" width="24" height="8" rx="4"/><path d="M10 12v8M14.5 12v8M19 12v8M23.5 12v8"/></g>'),
    "shield": svg('<path d="M16 3.5l10 4v8c0 6.5-4.3 11-10 13-5.7-2-10-6.5-10-13v-8z"/><path d="M11.5 16l3.2 3.2 6-6.4"/>'),
    "warehouse": svg('<path d="M3.5 12L16 5l12.5 7v15h-25z"/><path d="M8.5 27V16h15v11"/><path d="M8.5 20h15M8.5 23.5h15"/>'),
    "globe": svg('<circle cx="16" cy="16" r="12"/><path d="M4 16h24M16 4c3.5 3.3 5 7.3 5 12s-1.5 8.7-5 12c-3.5-3.3-5-7.3-5-12s1.5-8.7 5-12z"/>'),
    "boxes": svg('<path d="M4 12l12-6 12 6-12 6z"/><path d="M4 12v10l12 6 12-6V12"/><path d="M16 18v10"/>'),
    "bag": svg('<path d="M7 10h18l-1.5 17h-15z"/><path d="M12 13V8a4 4 0 018 0v5"/>'),
    "truck": svg('<path d="M3 9h15v13H3z"/><path d="M18 13h5.5l4 4.5V22H18"/><circle cx="8.5" cy="24" r="2.5"/><circle cx="22.5" cy="24" r="2.5"/>'),
    "tag": svg('<path d="M4 6v9.5L17 28.5 28.5 17 15.5 4H6a2 2 0 00-2 2z"/><circle cx="10" cy="10" r="2"/>'),
    "grid": svg('<rect x="5" y="5" width="9" height="9" rx="2"/><rect x="18" y="5" width="9" height="9" rx="2"/><rect x="5" y="18" width="9" height="9" rx="2"/><rect x="18" y="18" width="9" height="9" rx="2"/>'),
    "calendar": svg('<rect x="4.5" y="7" width="23" height="20" rx="3"/><path d="M4.5 13h23M11 4v6M21 4v6"/><path d="M12 20l3 3 5.5-6"/>'),
    "clock": svg('<circle cx="12" cy="12" r="9"/><path d="M12 7v5l3.5 2"/>', vb="0 0 24 24", sw="2"),
    "book": svg('<path d="M5 6.5c4-1.5 8-1.5 11 1 3-2.5 7-2.5 11-1v19c-4-1.5-8-1.5-11 1-3-2.5-7-2.5-11-1z"/><path d="M16 7.5v19"/>'),
    "download": svg('<path d="M12 3v12m0 0l-4.5-4.5M12 15l4.5-4.5"/><path d="M4 17v3h16v-3"/>', vb="0 0 24 24", sw="2"),
    "phone": svg('<path d="M5 4h4l2 5-2.5 1.5a11 11 0 005 5L15 13l5 2v4a2 2 0 01-2 2A16 16 0 013 6a2 2 0 012-2"/>', vb="0 0 24 24", sw="2"),
    "mail": svg('<rect x="3" y="5" width="18" height="14" rx="2"/><path d="M3 7l9 6 9-6"/>', vb="0 0 24 24", sw="2"),
    "pin": svg('<path d="M12 21s-7-6.2-7-11.5A7 7 0 0119 9.5C19 14.8 12 21 12 21z"/><circle cx="12" cy="9.5" r="2.5"/>', vb="0 0 24 24", sw="2"),
    "search": svg('<circle cx="11" cy="11" r="7"/><path d="M20 20l-3.5-3.5"/>', vb="0 0 24 24", sw="2"),
    "eye": svg('<path d="M2 12s3.6-7 10-7 10 7 10 7-3.6 7-10 7S2 12 2 12z"/><circle cx="12" cy="12" r="3"/>', vb="0 0 24 24", sw="2"),
    "wa": ('<svg viewBox="0 0 24 24" fill="currentColor" aria-hidden="true" focusable="false"><path d="M17.47 14.38c-.3-.15-1.76-.87-2.03-.97-.27-.1-.47-.15-.67.15-.2.3-.77.97-.94 1.16-.17.2-.35.22-.64.08-.3-.15-1.26-.46-2.39-1.48-.88-.79-1.48-1.76-1.65-2.06-.17-.3-.02-.46.13-.6.13-.14.3-.35.45-.52.15-.17.2-.3.3-.5.1-.2.05-.37-.03-.52-.07-.15-.67-1.61-.92-2.2-.24-.58-.49-.5-.67-.51h-.57c-.2 0-.52.07-.79.37-.27.3-1.04 1.02-1.04 2.48 0 1.46 1.07 2.88 1.21 3.07.15.2 2.1 3.2 5.08 4.49.71.31 1.26.49 1.7.63.71.23 1.36.2 1.87.12.57-.09 1.76-.72 2-1.41.25-.7.25-1.29.18-1.42-.08-.12-.28-.2-.57-.34M12.05 21.79h-.01a9.87 9.87 0 01-5.03-1.38l-.36-.21-3.74.98 1-3.65-.24-.37a9.86 9.86 0 01-1.51-5.26c0-5.45 4.44-9.88 9.89-9.88 2.64 0 5.12 1.03 6.99 2.9a9.82 9.82 0 012.89 6.99c0 5.45-4.44 9.88-9.88 9.88m8.41-18.3A11.82 11.82 0 0012.05 0C5.5 0 .16 5.34.16 11.89c0 2.1.55 4.14 1.59 5.95L.06 24l6.3-1.65a11.88 11.88 0 005.68 1.45h.01c6.55 0 11.89-5.34 11.89-11.89a11.82 11.82 0 00-3.48-8.41z"/></svg>'),
}

def picture(p, b, size=800, lazy=True, sizes="(max-width: 599px) 50vw, 300px"):
    """Product photo: WebP at 400 and 800 px (browser picks by layout width), JPG fallback."""
    load = 'loading="lazy" decoding="async"' if lazy else 'fetchpriority="high"'
    img = f"{b}{p['image']}"
    return (f'<picture><source type="image/webp" srcset="{img}-400.webp 400w, {img}.webp 800w" sizes="{sizes}">'
            f'<img src="{img}.jpg" width="{size}" height="{size}" alt="{esc(alt(p))}" {load}></picture>')


# ---------------------------------------------------------------- reusable blocks
def name_html(name):
    """Product name for headings: lines break naturally (CSS text-wrap: balance), but a "/" is tied to the
    words on both sides, so it never starts or ends a line ("T Series / 16 Gauge" + "Brad Nails")."""
    return esc(name).replace(" / ", "&nbsp;/&nbsp;")


def product_card(p, b, heading="h3", qv=False):
    g = GROUPS[p["group"]]
    det = ", ".join(p["details"]) if p["details"] else "Available in multiple sizes – ask for details"
    qv_btn = (f'  <button class="qv" type="button" aria-label="Quick view: {esc(p["name"])}">{ICONS["eye"]}</button>\n'
              if qv else "")
    return f'''<article class="pcard" data-id="{p["id"]}" data-name="{esc(p["name"])}" data-group="{p["group"]}">
  <div class="pimg">{picture(p, b)}</div>
{qv_btn}  <div class="pbody">
    <span class="tag-g">{esc(g["name"])}</span>
    <{heading}><a href="{b}products/{p["id"]}.html">{name_html(p["name"])}</a></{heading}>
    <p class="pdet">{esc(det)}</p>
    <div class="pact">
      <a class="btn btn--wa btn--sm" href="{esc(wa_link(enquiry_text(p["name"])))}" target="_blank" rel="noopener" aria-label="Enquire on WhatsApp about {esc(p["name"])}">{ICONS["wa"]}Enquire</a>
      <a class="btn btn--line btn--sm" href="{b}products/{p["id"]}.html" aria-label="{esc(p["name"])} details">Details</a>
    </div>
  </div>
</article>'''


def group_cards(b):
    out = []
    for g in GROUP_LIST:
        n = len(in_group(g["id"]))
        spec = f'\n  <p class="gspec">{esc(g["specs"])}</p>' if g.get("specs") else ""
        note = f'\n  <p class="gnote">{esc(g["note"])}</p>' if g.get("note") else ""
        out.append(f'''<a class="gcard" href="{b}products.html#group={g["id"]}">
  <span class="ico">{ICONS[g["icon"]]}</span>
  <span class="count">{n} item{"s" if n != 1 else ""}</span>
  <h3>{esc(g["name"])}</h3>{spec}
  <p>{esc(g["blurb"])}</p>{note}
  <span class="go">View {esc(g["name"])}</span>
</a>''')
    return "\n".join(out)


def strong_points(light=False):
    cls = "fcard fcard--light" if light else "fcard"
    return "\n".join(f'<article class="{cls}"><span class="ico">{ICONS[i]}</span><h3>{name_html(t)}</h3><p>{esc(x)}</p></article>'
                     for i, t, x in STRONG_POINTS)


def buyers():
    return "\n".join(f"<li>{esc(b)}</li>" for b in BUYERS)


def ordering_block(skip=()):
    items = [(k, v) for k, v in ORDERING if k not in skip]
    rows = "\n".join(f"<div><dt>{esc(k)}</dt><dd>{esc(v)}</dd></div>" for k, v in items)
    five = " order-grid--5" if len(items) == 5 else ""
    return f'<dl class="order-grid{five}">\n{rows}\n</dl>'


def marquee():
    items = "".join(f"<li>{esc(p['name'])}</li>" for p in PRODUCTS)
    return (f'<div class="marquee" aria-label="Product range"><div class="marquee-track">'
            f'<ul>{items}</ul><ul aria-hidden="true">{items}</ul></div></div>')


def chips():
    out = [f'<button class="chip" type="button" data-filter="all" aria-pressed="true">All <small>{COUNT}</small></button>']
    for g in GROUP_LIST:
        out.append(f'<button class="chip" type="button" data-filter="{g["id"]}" aria-pressed="false">'
                   f'{esc(g["name"])} <small>{len(in_group(g["id"]))}</small></button>')
    return "\n".join(out)


def product_options():
    """Contact form: one group of tap-to-select chips (checkboxes) per product group."""
    out = []
    for g in GROUP_LIST:
        boxes = "".join(f'<label class="pchk"><input type="checkbox" name="products" value="{esc(p["name"])}">'
                        f'<span>{esc(p["name"])}</span></label>' for p in in_group(g["id"]))
        out.append(f'<div class="pgroup"><p class="pgroup-h">{esc(g["name"])}</p><div class="pchks">{boxes}</div></div>')
    return "\n".join(out)


def hero_collage(b):
    """Products page hero: four product photos in the Home hero's plate style (desktop only; lazy, so phones skip them)."""
    ids = ["soss-hinge", "zinc-alloy-d-nut", "t-series-16-gauge-brad-nails", "truss-head-screws"]
    tiles = "".join(f'<div class="collage-tile">{picture(BY_ID[i], b, sizes="220px")}</div>'
                    for i in ids)
    return f'<div class="hero-collage plate" aria-hidden="true">{tiles}</div>'


def nav_items(b, active):
    items = [("index", "Home"), ("about", "About Us"), ("services", "Services"),
             ("products", "Products"), ("faq", "FAQ"), ("contact", "Contact")]
    return "".join(f'<li><a href="{b}{k}.html"{" aria-current=\"page\"" if k == active else ""}>{t}</a></li>'
                   for k, t in items)


def header(b, active):
    return f'''<a class="skip" href="#main">Skip to content</a>
<header class="site-header">
  <div class="container hdr-in">
    <a class="logo" href="{b}index.html">K. K. IMPEX</a>
    <nav class="nav" aria-label="Main">
      <ul>{nav_items(b, active)}</ul>
    </nav>
    <a class="btn btn--gold btn--sm hdr-cta btn--magnetic" href="{WA_LINK}" target="_blank" rel="noopener">{ICONS["wa"]}Get Price</a>
    <button class="nav-toggle" type="button" aria-label="Open menu" aria-expanded="false" aria-controls="drawer"><span></span></button>
  </div>
</header>
<div id="drawer" class="drawer" role="dialog" aria-modal="true" aria-label="Site menu" aria-hidden="true" inert>
  <div class="drawer-top">
    <a class="logo" href="{b}index.html">K. K. IMPEX</a>
    <button class="drawer-close" type="button" aria-label="Close menu">&times;</button>
  </div>
  <nav aria-label="Mobile"><ul>{nav_items(b, active)}</ul></nav>
  <div class="btn-row">
    <a class="btn btn--gold" href="{WA_LINK}" target="_blank" rel="noopener">{ICONS["wa"]}Get Price</a>
    <a class="btn btn--ghost" href="{TEL}">{ICONS["phone"]}Call Now</a>
  </div>
</div>'''


def footer(b):
    groups = "".join(f'<li><a href="{b}products.html#group={g["id"]}">{esc(g["name"])}</a></li>' for g in GROUP_LIST)
    return f'''<footer class="site-footer">
  <div class="container">
    <div class="ft-grid">
      <div>
        <a class="logo" href="{b}index.html">K. K. IMPEX</a>
        <p>{esc(TAGLINE)}</p>
        <p>Wholesale supply of furniture fasteners and fittings since 2008.</p>
      </div>
      <div>
        <h2>Quick links</h2>
        <ul>
          <li><a href="{b}index.html">Home</a></li>
          <li><a href="{b}about.html">About Us</a></li>
          <li><a href="{b}services.html">Services</a></li>
          <li><a href="{b}products.html">Products</a></li>
          <li><a href="{b}faq.html">FAQ</a></li>
          <li><a href="{b}contact.html">Contact</a></li>
        </ul>
      </div>
      <div>
        <h2>Product groups</h2>
        <ul>{groups}</ul>
      </div>
      <div>
        <h2>Contact</h2>
        <ul>
          <li><strong>{NAME}</strong></li>
          <li>{CITY}, India</li>
          <li><a href="{TEL}">{PHONE}</a></li>
          <li><a href="{WA_LINK}" target="_blank" rel="noopener">WhatsApp: {PHONE}</a></li>
          <li><a href="mailto:{EMAIL}">{EMAIL}</a></li>
          <li>{esc(HOURS)}</li>
          <li><a href="{b}{CATALOGUE}" download>Download Catalogue (PDF)</a></li>
        </ul>
      </div>
    </div>
    <div class="ft-bottom">
      <span>&copy; <span data-year>{datetime.date.today().year}</span> K. K. Impex. All rights reserved.</span>
      <span>Furniture fasteners &amp; fittings wholesaler, distributor &amp; importer</span>
    </div>
  </div>
</footer>
<a class="fab" href="{WA_LINK}" target="_blank" rel="noopener" aria-label="Chat with K. K. Impex on WhatsApp">{ICONS["wa"]}</a>'''


# ---------------------------------------------------------------- schema
ORG_ID = SITE_URL + "#organization"
OPENING_HOURS = {"@type": "OpeningHoursSpecification",
                 "dayOfWeek": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday"],
                 "opens": "10:00", "closes": "19:00"}


def org_schema():
    return {
        "@type": ["Organization", "WholesaleStore"],
        "@id": ORG_ID,
        "name": NAME,
        "url": SITE_URL,
        "logo": SITE_URL + "favicon.png",
        "image": SITE_URL + "img/og-image.jpg",
        "description": SUMMARY,
        "slogan": TAGLINE,
        "telephone": PHONE_SCHEMA,
        "email": EMAIL,
        "foundingDate": "2008",
        "founder": {"@type": "Person", "name": "Darshan Khandelwal", "jobTitle": "Proprietor"},
        "employee": {"@type": "Person", "name": "Darshan Khandelwal", "jobTitle": "Proprietor"},
        "address": {"@type": "PostalAddress", "addressLocality": "Jaipur", "addressRegion": "Rajasthan", "addressCountry": "IN"},
        "areaServed": {"@type": "Country", "name": "India"},
        "openingHoursSpecification": OPENING_HOURS,
        "paymentAccepted": "UPI, Bank transfer",
        "contactPoint": {"@type": "ContactPoint", "telephone": PHONE_SCHEMA, "email": EMAIL,
                         "contactType": "sales", "areaServed": "IN", "availableLanguage": ["en", "hi"],
                         "hoursAvailable": OPENING_HOURS},
        "sameAs": SAME_AS,
    }


def website_schema():
    return {"@type": "WebSite", "@id": SITE_URL + "#website", "url": SITE_URL, "name": NAME,
            "inLanguage": "en-IN", "publisher": {"@id": ORG_ID}}


def breadcrumb_schema(trail):
    return {"@type": "BreadcrumbList", "itemListElement": [
        {"@type": "ListItem", "position": i + 1, "name": n, "item": u} for i, (n, u) in enumerate(trail)]}


def jsonld(extra):
    graph = [org_schema(), website_schema()] + extra
    return ('<script type="application/ld+json">'
            + json.dumps({"@context": "https://schema.org", "@graph": graph}, ensure_ascii=False, indent=1)
            .replace("</", "<\\/") + "</script>")


def crumbs_html(trail):
    items = []
    for i, (n, u) in enumerate(trail):
        if i == len(trail) - 1:
            items.append(f'<li><span aria-current="page">{esc(n)}</span></li>')
        else:
            items.append(f'<li><a href="{u}">{esc(n)}</a></li>')
    return f'<nav class="crumbs" aria-label="Breadcrumb"><ol>{"".join(items)}</ol></nav>'


# ---------------------------------------------------------------- page shell
CRITICAL = ("body{margin:0;background:#FAF7F2;color:#1A1A1A;font-family:Inter,system-ui,sans-serif}"
            ".site-header{position:fixed;inset:0 0 auto;height:72px;z-index:50}"
            ".hero,.page-hero{background:#14120F;color:#fff}.drawer,.modal{visibility:hidden}")


def page(*, path, title, description, body, active="", b="", canonical=None, og_image=None, og_type="website",
         schema=(), head_extra="", scripts=(), absolute_base=False):
    assert len(title) <= 60, f"title too long ({len(title)}): {title}"
    assert len(description) <= 155, f"description too long ({len(description)}): {description}"
    url = canonical if canonical is not None else SITE_URL + ("" if path == "index.html" else path)
    og_image = og_image or SITE_URL + "img/og-image.jpg"
    a = SITE_URL if absolute_base else b      # 404 page uses absolute URLs (served at any depth)
    tw_card = "summary" if og_type == "product" else "summary_large_image"
    og_dims = '' if og_type == "product" else '\n<meta property="og:image:width" content="1200"><meta property="og:image:height" content="630">'
    # Font preloads use relative paths; the 404 page (absolute URLs) lets its stylesheet load fonts instead.
    font_preload = "" if absolute_base else "".join(
        f'<link rel="preload" href="{a}fonts/{f}-latin.woff2" as="font" type="font/woff2" crossorigin>\n'
        for f in ("sora", "inter"))
    extra_scripts = "".join(f'<script defer src="{a}{s}"></script>' for s in scripts)
    return f'''<!doctype html>
<html lang="en-IN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>{esc(title)}</title>
<meta name="description" content="{esc(description)}">
<link rel="canonical" href="{url}">
<meta name="robots" content="{"noindex" if path == "404.html" else "index, follow, max-image-preview:large"}">
<meta name="theme-color" content="#14120F">
<meta name="author" content="K. K. Impex">
<meta property="og:type" content="{og_type}">
<meta property="og:site_name" content="K. K. Impex">
<meta property="og:locale" content="en_IN">
<meta property="og:title" content="{esc(title)}">
<meta property="og:description" content="{esc(description)}">
<meta property="og:url" content="{url}">
<meta property="og:image" content="{og_image}">{og_dims}
<meta name="twitter:card" content="{tw_card}">
<meta name="twitter:title" content="{esc(title)}">
<meta name="twitter:description" content="{esc(description)}">
<meta name="twitter:image" content="{og_image}">
<link rel="icon" href="{a}favicon.svg" type="image/svg+xml">
<link rel="icon" href="{a}favicon.png" type="image/png" sizes="48x48">
<link rel="apple-touch-icon" href="{a}apple-touch-icon.png">
<link rel="manifest" href="{a}site.webmanifest">
{font_preload}{head_extra}<style>{CRITICAL}</style>
<link rel="stylesheet" href="{a}css/style.css">
<script>document.documentElement.classList.add('js')</script>
{jsonld(list(schema))}
{extra_scripts}<script defer src="{a}js/main.js"></script>
</head>
<body>
{header(a, active)}
<main id="main">
{body}
</main>
{footer(a)}
</body>
</html>
'''


def render_template(name, tokens):
    src = open(os.path.join(ROOT, "tools", "pages", name), encoding="utf-8").read()
    for k, v in tokens.items():
        src = src.replace("{{" + k + "}}", v)
    left = re.findall(r"\{\{[A-Z_]+\}\}", src)
    assert not left, f"Unreplaced tokens in {name}: {left}"
    return src


def write(rel, content):
    if rel.endswith(".html"):
        # Keep ranges like "1–3 days" on one line: a word joiner after the dash (visible page text only, not schema)
        i = content.index("<body>")
        content = content[:i] + re.sub(r"(\d)–(\d)", "\\1–\u2060\\2", content[i:])
    full = os.path.join(ROOT, rel)
    os.makedirs(os.path.dirname(full), exist_ok=True)
    with open(full, "w", encoding="utf-8", newline="\n") as f:
        f.write(content)


# ---------------------------------------------------------------- FAQ (answers use Section 2/3 facts only)
FAQS = [
    ("Where can I buy furniture fasteners wholesale?",
     "K. K. Impex is a wholesaler, distributor and importer of furniture fasteners and fittings, established in 2008. "
     "K. K. Impex supplies screws, Allen bolts, D nuts, tee nuts, soss hinges, catchers, drawer channels, brad nails, staple pins, "
     "wooden dowels, pneumatic nailers and staplers, and hydraulic bed lifts. "
     "Contact K. K. Impex on WhatsApp or call +91 98294 33384."),
    ("Does K. K. Impex supply soss hinges, D nuts and brad nails?",
     "Yes. K. K. Impex supplies Soss Hinges (sizes 13x45, 13x60, 16x60, 16x70, 19x95 and 25x118 mm), Iron D Nuts, Zinc Alloy D-Nuts, "
     "D Nuts Without Collar, Tee Nuts, T Series / 16 Gauge Brad Nails and F Nails / Brad Nails 18 Gauge."),
    ("What sizes of zinc alloy D nuts are available?",
     "Zinc Alloy D-Nuts are available from M4 to M10. Iron D Nuts are available in M6, M8 and M10."),
    ("What products does K. K. Impex sell?",
     f"K. K. Impex lists {COUNT} products in {GROUPS_WORD} groups: "
     + and_list([esc(g["name"]) for g in GROUP_LIST], "; ")
     + ". K. K. Impex also supplies industrial staples – ask on WhatsApp. "
     "The full list is on the Products page and in the catalogue."),
    ("Who does K. K. Impex supply?",
     "Furniture manufacturers, modular kitchen and wardrobe makers, carpenters and wood workshops, sofa and upholstery makers, "
     "hardware shops and dealers, wooden packaging and crate makers, and builders."),
    ("How do I get a quote from K. K. Impex?",
     "Send your product names, sizes, quantities and city on WhatsApp (+91 98294 33384), call +91 98294 33384, "
     "or email darshan2k123@yahoo.com. Prices are shared on enquiry."),
    ("Is there a minimum order?",
     "Yes, a minimum order applies. Ask on WhatsApp for the minimum order on the products you need."),
    ("Does K. K. Impex deliver across India, and how long does delivery take?",
     "Yes. K. K. Impex delivers all over India. Delivery usually takes 1–3 days. Share your city when you enquire."),
    ("What payment methods does K. K. Impex accept?",
     "Payment is in advance, by UPI or bank transfer."),
    ("Can I get samples?",
     "Yes. Paid samples are available. Ask on WhatsApp for the products and sizes you want to try."),
    ("What are the business hours?",
     f"{HOURS}."),
    ("Since when has K. K. Impex been in business?",
     "K. K. Impex was established in 2008 by Mr. Darshan Khandelwal."),
    ("How does K. K. Impex check product quality?",
     "Products are quality checked before supply."),
    ("Does K. K. Impex keep ready stock?",
     "Yes. K. K. Impex keeps ready stock in its own staffed warehouse, with separate storage sections for products. "
     "Ask on WhatsApp to confirm current availability."),
    ("How can I download the K. K. Impex catalogue?",
     "Use any “Download Catalogue” button on this website. The catalogue is a PDF that shows all products with photos."),
    ("What is the difference between F nails (18 gauge) and T series (16 gauge) brad nails?",
     "Both are collated nails for pneumatic nailers. 18 gauge F nails are thinner, leave a smaller hole and reduce splitting, "
     "so they suit mouldings, beading and fine trim. 16 gauge T series nails are thicker and hold more strongly, "
     "so they suit frames, heavier trim and carcass work."),
    ("What is a soss hinge used for?",
     "A soss hinge is a concealed hinge mortised into the edges of a door and its frame. It is hidden when the door is closed, "
     "so it is used for clean-looking cabinets, furniture and hidden doors."),
    ("What sizes of tee nuts and 100 series U pins are available?",
     "Tee Nuts are available from M4 to M10. 100 Series U Pins are available from 25 mm to 50 mm length."),
]


def strip_tags(s):
    return html.unescape(re.sub(r"<[^>]+>", "", s))


# ---------------------------------------------------------------- build
def main():
    pages = []  # (rel path, sitemap priority)
    common = {"WA_LINK": WA_LINK, "TEL": TEL, "EMAIL": EMAIL, "PHONE": PHONE, "CATALOGUE": CATALOGUE,
              "SUMMARY": esc(SUMMARY_PAGE), "TAGLINE": esc(TAGLINE), "COUNT": str(COUNT), "MARQUEE": marquee(),
              "GROUP_COUNT": str(GROUP_COUNT), "GROUPS_WORD": GROUPS_WORD, "GROUPS_WORD_CAP": GROUPS_WORD.capitalize(),
              "ICON_WA": ICONS["wa"], "ICON_PHONE": ICONS["phone"], "ICON_MAIL": ICONS["mail"],
              "ICON_DOWNLOAD": ICONS["download"], "ICON_SEARCH": ICONS["search"], "ICON_PIN": ICONS["pin"],
              "ICON_SHIELD": ICONS["shield"], "ICON_WAREHOUSE": ICONS["warehouse"], "ICON_GLOBE": ICONS["globe"],
              "ICON_BOXES": ICONS["boxes"], "ICON_BAG": ICONS["bag"], "ICON_BOOK": ICONS["book"],
              "ICON_TRUCK": ICONS["truck"], "ICON_CLOCK": ICONS["clock"], "HOURS": esc(HOURS), "HOURS_SHORT": esc(HOURS_SHORT),
              "ORDERING": ordering_block(), "STRONG_POINTS": strong_points(),
              "STRONG_POINTS_LIGHT": strong_points(light=True), "BUYERS": buyers()}

    def crumb(name, rel):
        return [("Home", SITE_URL), (name, SITE_URL + rel)]

    # Home
    t = dict(common, GROUP_CARDS=group_cards(""),
             FEATURED="\n".join(product_card(BY_ID[i], "") for i in TOP_SELLERS))
    write("index.html", page(
        path="index.html", active="index",
        title="Furniture Fasteners Wholesaler in Jaipur | K. K. Impex",
        description="K. K. Impex, Jaipur: wholesaler, distributor and importer of furniture fasteners and fittings "
                    "since 2008. Screws, D nuts, Allen bolts, soss hinges.",
        head_extra='<link rel="preload" as="image" href="img/hero.webp" type="image/webp" fetchpriority="high">\n',
        body=render_template("index.html", t)))
    pages.append(("", "1.0"))

    # About
    write("about.html", page(
        path="about.html", active="about",
        title="About K. K. Impex | Furniture Hardware Supplier, Jaipur",
        description="K. K. Impex was established in 2008 in Jaipur by Mr. Darshan Khandelwal. Wholesaler, "
                    "distributor and importer of furniture fasteners and fittings.",
        schema=[breadcrumb_schema(crumb("About Us", "about.html")),
                {"@type": "AboutPage", "url": SITE_URL + "about.html", "about": {"@id": ORG_ID}}],
        body=render_template("about.html", common)))
    pages.append(("about.html", "0.7"))

    # Services
    write("services.html", page(
        path="services.html", active="services",
        title="Services – Wholesale Furniture Fittings | K. K. Impex",
        description="Wholesale supply of furniture fasteners and fittings from Jaipur: quality-checked ready stock, "
                    "pan-India delivery in 1–3 days, paid samples, guidance.",
        schema=[breadcrumb_schema(crumb("Services", "services.html"))],
        body=render_template("services.html", common)))
    pages.append(("services.html", "0.7"))

    # Products
    t = dict(common, CHIPS=chips(), COLLAGE=hero_collage(""),
             PRODUCT_CARDS="\n".join(product_card(p, "", "h2", qv=True) for p in PRODUCTS))
    item_list = {"@type": "ItemList", "name": "K. K. Impex furniture fasteners and fittings",
                 "numberOfItems": COUNT, "itemListElement": [
                     {"@type": "ListItem", "position": i + 1, "name": p["name"],
                      "url": f"{SITE_URL}products/{p['id']}.html"} for i, p in enumerate(PRODUCTS)]}
    write("products.html", page(
        path="products.html", active="products",
        title="Furniture Fasteners & Fittings – All Products | K. K. Impex",
        description=f"All {COUNT} furniture fasteners and fittings from K. K. Impex, Jaipur: screws, Allen bolts, "
                    "D nuts, tee nuts, soss hinges, channels, brad nails, dowels.",
        schema=[breadcrumb_schema(crumb("Products", "products.html")), item_list],
        scripts=["js/products.js"],
        body=render_template("products.html", t)))
    pages.append(("products.html", "0.9"))

    # FAQ
    faq_html = "\n".join(
        f'<details{" open" if i == 0 else ""}><summary>{q}</summary><div class="ans"><p>{a}</p></div></details>'
        for i, (q, a) in enumerate(FAQS))
    faq_schema = {"@type": "FAQPage", "mainEntity": [
        {"@type": "Question", "name": strip_tags(q),
         "acceptedAnswer": {"@type": "Answer", "text": strip_tags(a)}} for q, a in FAQS]}
    write("faq.html", page(
        path="faq.html", active="faq",
        title="FAQ – Furniture Fasteners Supplier Jaipur | K. K. Impex",
        description="Answers about K. K. Impex, Jaipur: products, sizes, minimum order, payment, samples, "
                    "delivery in 1–3 days, hours and brad nail gauges.",
        schema=[breadcrumb_schema(crumb("FAQ", "faq.html")), faq_schema],
        body=render_template("faq.html", dict(common, FAQ_ITEMS=faq_html))))
    pages.append(("faq.html", "0.8"))

    # Contact
    write("contact.html", page(
        path="contact.html", active="contact",
        title="Contact K. K. Impex, Jaipur | Get a Quote on WhatsApp",
        description="Contact K. K. Impex, Jaipur, Rajasthan for furniture fasteners and fittings. WhatsApp or call "
                    "+91 98294 33384, or email darshan2k123@yahoo.com.",
        schema=[breadcrumb_schema(crumb("Contact", "contact.html")),
                {"@type": "ContactPage", "url": SITE_URL + "contact.html", "about": {"@id": ORG_ID}}],
        # Contact leaves out Payment (kept on Services and in the FAQ)
        body=render_template("contact.html", dict(common, PRODUCT_OPTIONS=product_options(),
                                                  ORDERING=ordering_block(skip=("Payment",))))))
    pages.append(("contact.html", "0.8"))

    # 404 (absolute URLs: GitHub Pages serves it at any path depth)
    write("404.html", page(
        path="404.html", title="Page Not Found | K. K. Impex",
        description="The page you are looking for does not exist. Browse K. K. Impex furniture fasteners and fittings.",
        canonical=SITE_URL + "404.html", absolute_base=True,
        body=render_template("404.html", dict(common, ROOT=SITE_URL))))

    # Product pages
    for p in PRODUCTS:
        build_product(p, common)
        pages.append((f"products/{p['id']}.html", "0.8"))

    # sitemap.xml
    urls = "\n".join(f"  <url><loc>{SITE_URL}{rel}</loc><lastmod>{TODAY}</lastmod><priority>{pr}</priority></url>"
                     for rel, pr in pages)
    write("sitemap.xml", '<?xml version="1.0" encoding="UTF-8"?>\n'
          '<urlset xmlns="http://www.sitemaps.org/schemas/sitemap/0.9">\n' + urls + "\n</urlset>\n")

    # robots.txt
    bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot",
            "Google-Extended", "Googlebot", "Bingbot", "Applebot", "Applebot-Extended"]
    robots = "# K. K. Impex – all crawlers welcome, including AI search crawlers.\n"
    robots += "".join(f"User-agent: {bot}\nAllow: /\n\n" for bot in bots)
    robots += f"User-agent: *\nAllow: /\n\nSitemap: {SITE_URL}sitemap.xml\n"
    write("robots.txt", robots)

    # llms.txt
    lines = [f"# {NAME}", "", f"> {SUMMARY}", "",
             "## Company facts", "",
             f"- Name: {NAME}", "- Proprietor: Mr. Darshan Khandelwal", "- Established: 2008",
             f"- Location: {CITY}, India", f"- Tagline: {TAGLINE}",
             "- Business: Wholesaler, distributor and importer of furniture fasteners and fittings",
             "- Quality: Products are quality checked before supply",
             "- Warehouse: Own staffed warehouse with separate storage sections; ready stock",
             f"- Business hours: {HOURS}"]
    lines += [f"- {k}: {v}" for k, v in ORDERING if k != "Business hours"]
    lines += ["- Prices: Not published; shared on enquiry",
              "- Also supplies: Industrial staples (no product page – ask on WhatsApp)", "",
              "## Why buyers choose K. K. Impex", ""]
    lines += [f"- {t}: {x}" for _, t, x in STRONG_POINTS]
    lines += ["", "## Who K. K. Impex supplies", ""] + [f"- {b}" for b in BUYERS] + ["",
             "## Contact", "",
             f"- Phone: {PHONE}", f"- WhatsApp: {WA}", f"- Email: {EMAIL}",
             f"- Catalogue (PDF): {SITE_URL}{CATALOGUE}", f"- Contact page: {SITE_URL}contact.html", "",
             "## Products", ""]
    for g in GROUP_LIST:
        lines += [f"### {g['name']}", ""]
        for p in in_group(g["id"]):
            det = f" – {', '.join(p['details'])}" if p["details"] else ""
            lines.append(f"- [{p['name']}]({SITE_URL}products/{p['id']}.html){det}")
        lines.append("")
    lines += ["## Pages", "",
              f"- [Home]({SITE_URL})", f"- [About Us]({SITE_URL}about.html)", f"- [Services]({SITE_URL}services.html)",
              f"- [All products]({SITE_URL}products.html)", f"- [FAQ]({SITE_URL}faq.html)",
              f"- [Contact]({SITE_URL}contact.html)", ""]
    write("llms.txt", "\n".join(lines))

    # site.webmanifest (relative paths: works under a sub-path)
    write("site.webmanifest", json.dumps({
        "name": "K. K. Impex – Furniture Fasteners & Fittings", "short_name": "K. K. Impex",
        "start_url": "./", "scope": "./", "display": "standalone",
        "background_color": "#14120F", "theme_color": "#14120F",
        "icons": [{"src": "favicon.svg", "type": "image/svg+xml", "sizes": "any"},
                  {"src": "favicon.png", "type": "image/png", "sizes": "48x48"},
                  {"src": "apple-touch-icon.png", "type": "image/png", "sizes": "180x180"},
                  {"src": "img/icon-512.png", "type": "image/png", "sizes": "512x512"}]}, indent=2) + "\n")

    print(f"Built {len(pages)} indexable pages + 404 for {SITE_URL}")


PRODUCT_TITLES = ("{n} Supplier in Jaipur | K. K. Impex", "{n} Supplier, Jaipur | K. K. Impex",
                  "{n} | K. K. Impex Jaipur", "{n} | K. K. Impex")


def build_product(p, common):
    b = "../"
    g = GROUPS[p["group"]]
    n = p["name"]
    title = next(t.format(n=n) for t in PRODUCT_TITLES if len(t.format(n=n)) <= 60)
    det = "; ".join(p["details"])
    descs = [f"{n} supplier in Jaipur: {det}. K. K. Impex – furniture fasteners wholesaler since 2008. Enquire on WhatsApp.",
             f"{n} supplier in Jaipur. K. K. Impex – wholesaler of furniture fasteners and fittings since 2008. Enquire on WhatsApp.",
             f"{n} supplier in Jaipur. K. K. Impex, furniture fittings wholesaler since 2008. Get a quote."]
    if not det:
        descs = descs[1:]
    description = next(d for d in descs if len(d) <= 155)

    same = [x for x in in_group(p["group"]) if x["id"] != p["id"]]
    others = [x for x in PRODUCTS if x["group"] != p["group"]]
    i = PRODUCTS.index(p)
    others.sort(key=lambda x: (PRODUCTS.index(x) - i) % len(PRODUCTS))
    related = (same + others)[:4]

    url = f"{SITE_URL}products/{p['id']}.html"
    trail = [("Home", SITE_URL), ("Products", SITE_URL + "products.html"),
             (g["name"], f"{SITE_URL}products.html#group={g['id']}"), (n, url)]
    trail_rel = [("Home", b + "index.html"), ("Products", b + "products.html"),
                 (g["name"], f"{b}products.html#group={g['id']}"), (n, "")]
    product_schema = {"@type": "Product", "@id": url + "#product", "name": n, "url": url,
                      "image": f"{SITE_URL}{p['image']}.jpg", "description": p["desc"],
                      "category": f"Furniture fasteners and fittings > {g['name']}"}
    if p["details"]:
        product_schema["additionalProperty"] = [
            {"@type": "PropertyValue", "name": "Available options", "value": d} for d in p["details"]]

    spec_rows = "".join(f"<li>{esc(d)}</li>" for d in p["details"]) or \
        "<li>Available in multiple sizes – ask for details</li>"
    rel_cards = "\n".join(product_card(r, b) for r in related)
    body = f'''<section class="page-hero">
  <div class="container">
    {crumbs_html(trail_rel)}
    <p class="eyebrow">{esc(g["name"])}</p>
    <h1>{name_html(n)}</h1>
    <p class="lead">Wholesale supply of {esc(n)}. {esc(SUMMARY_PAGE)}</p>
  </div>
</section>
<section class="section">
  <div class="container pp">
    <div class="pp-img reveal">{picture(p, b, lazy=False, sizes="(max-width: 899px) 92vw, 560px")}</div>
    <div class="pp-info reveal">
      <p class="lead">{esc(p["desc"])}</p>
      <h2>Specifications</h2>
      <table class="facts">
        <tr><th scope="row">Product</th><td>{esc(n)}</td></tr>
        <tr><th scope="row">Group</th><td><a href="{b}products.html#group={g["id"]}">{esc(g["name"])}</a></td></tr>
        <tr><th scope="row">Sizes / options</th><td><ul class="spec">{spec_rows}</ul></td></tr>
        <tr><th scope="row">Supplied by</th><td>K. K. Impex</td></tr>
        <tr><th scope="row">Price</th><td>On enquiry – share quantity for a quote</td></tr>
      </table>
      <h2>Get a quote for {name_html(n)}</h2>
      <p class="muted">Send the size, quantity and your city. We reply with price and availability.</p>
      <div class="btn-row">
        <a class="btn btn--wa btn--magnetic" href="{esc(wa_link(enquiry_text(n)))}" target="_blank" rel="noopener">{ICONS["wa"]}Enquire on WhatsApp</a>
        <a class="btn btn--line" href="{TEL}">{ICONS["phone"]}Call {PHONE}</a>
        <a class="btn btn--line" href="{b}{CATALOGUE}" download>{ICONS["download"]}Download Catalogue</a>
      </div>
    </div>
  </div>
</section>
<section class="section tint">
  <div class="container">
    <div class="sec-head sec-head--row">
      <div><p class="eyebrow">Related products</p><h2>More from {esc(g["name"])}</h2></div>
      <a class="btn btn--line" href="{b}products.html#group={g["id"]}">View all {esc(g["name"])}</a>
    </div>
    <div class="pgrid" data-stagger>
{rel_cards}
    </div>
  </div>
</section>'''
    write(f"products/{p['id']}.html", page(
        path=f"products/{p['id']}.html", active="products", b=b, title=title, description=description,
        og_image=f"{SITE_URL}{p['image']}.jpg", og_type="product",
        head_extra=f'<link rel="preload" as="image" href="{b}{p["image"]}.webp" type="image/webp" fetchpriority="high">\n',
        schema=[product_schema, breadcrumb_schema(trail)], body=body))


if __name__ == "__main__":
    main()
