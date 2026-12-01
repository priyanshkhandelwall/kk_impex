"""Static QA checks for the built site (run from repo root): python tools/qa_static.py"""
import glob, html, json, os, re, sys
from html.parser import HTMLParser
from urllib.parse import unquote, urlparse
sys.path.insert(0, "tools")
from config import SITE_URL

EXPECTED = ["Dry Wall Screws", "Chip Board Screws", "Truss Head Screws", "Screws", "Hanger Bolts / Stud",
            "JCB / Pan Head Allen Bolt", "Button Head Allen Bolts", "Allen Bolts", "CSK Allen Bolts", "Allen Key",
            "Iron D Nut", "Zinc Alloy D-Nut", "D Nut Without Collar", "Tee Nuts", "Soss Hinge", "Roller Catcher",
            "Push Open Catcher", "Under Mount Channel / Quadro Channel", "Telescopic Channels", "Hidden Shelf Support",
            "T Series / 16 Gauge Brad Nails", "F Nails / Brad Nails 18 Gauge", "80 Series Staple Pins",
            "100 Series U Pins", "Nailer", "Screw Driver Bits", "Wooden Dowels"]
res = []


def check(name, ok, info=""):
    res.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  – {info}" if info else ""))


src = open("js/products.js", encoding="utf-8").read()
data = json.loads(src[src.index("=", src.index("window.KK_DATA =")) + 1: src.rindex("}") + 1])
names = [p["name"] for p in data["products"]]
check("1. 27 products, names match Section 3", sorted(names) == sorted(EXPECTED) and len(names) == 27,
      f"{len(names)} products")

htmls = sorted(f.replace(os.sep, "/") for f in glob.glob("*.html") + glob.glob("products/*.html"))
text_files = htmls + glob.glob("js/*.js") + glob.glob("css/*.css") + glob.glob("tools/**/*.py", recursive=True) \
    + glob.glob("tools/pages/*.html") + ["sitemap.xml", "robots.txt", "llms.txt", "site.webmanifest", "favicon.svg"]
text_files = [f for f in text_files if "qa_" not in f]
allt = {f: open(f, encoding="utf-8").read() for f in text_files}


def hits(pat):
    return [f for f, t in allt.items() if re.search(pat, t, re.I)]


check("3. No 'K STAR' anywhere", not hits(r"k\s*-?\s*star"), str(hits(r"k\s*-?\s*star")))
check("4a. No 'Rivet Nuts' / 'Wodden'", not hits(r"rivet|wodden"), str(hits(r"rivet|wodden")))
bad = r"₹|\brs\.?\s*\d|testimonial|aggregateRating|\"review\"|\"offers\"|\"price\"|\"brand\"|fonts\.googleapis|fonts\.gstatic|happy customers|\d+\+ (clients|customers|years)"
check("4b. No prices / testimonials / ratings / brand / Google Fonts / '+ customers' numbers", not hits(bad), str(hits(bad)))


class P(HTMLParser):
    def __init__(s):
        super().__init__()
        s.links, s.h1, s.meta, s.title, s._t, s.canon, s.ld, s._ld = [], 0, {}, "", False, None, [], False

    def handle_starttag(s, tag, a):
        a = dict(a)
        for k in ("href", "src", "action"):
            if a.get(k):
                s.links.append(a[k])
        if a.get("srcset"):   # "url 400w, url 800w" -> each url
            s.links += [c.strip().split()[0] for c in a["srcset"].split(",") if c.strip()]
        if tag == "h1":
            s.h1 += 1
        if tag == "title":
            s._t = True
        if tag == "meta":
            s.meta[a.get("name") or a.get("property")] = a.get("content")
        if tag == "link" and a.get("rel") == "canonical":
            s.canon = a["href"]
        if tag == "script" and a.get("type") == "application/ld+json":
            s._ld = True
            s.ld.append("")

    def handle_endtag(s, tag):
        if tag == "title":
            s._t = False
        if tag == "script":
            s._ld = False

    def handle_data(s, d):
        if s._t:
            s.title += d
        if s._ld:
            s.ld[-1] += d


parsed = {}
for f in htmls:
    p = P()
    p.feed(allt[f])
    parsed[f] = p

wa, tel, mail, broken, ld_ok, ld_bad = set(), set(), set(), [], 0, []
for f, p in parsed.items():
    base = os.path.dirname(f)
    for l in p.links:
        if l.startswith("https://wa.me"):
            wa.add(l.split("?")[0])
        elif l.startswith("tel:"):
            tel.add(l)
        elif l.startswith("mailto:"):
            mail.add(l.split("?")[0])
        elif l.startswith(SITE_URL):
            path = l[len(SITE_URL):].split("#")[0] or "index.html"
            if not os.path.exists(path):
                broken.append((f, l))
        elif l.startswith(("http", "data:", "#")):
            continue
        else:
            path = unquote(urlparse(l).path)
            if path and not os.path.exists(os.path.normpath(os.path.join(base, path))):
                broken.append((f, l))
    for block in p.ld:
        try:
            json.loads(block)
            ld_ok += 1
        except Exception as e:
            ld_bad.append((f, str(e)))
check("5a. All wa.me links use 919829433384", wa == {"https://wa.me/919829433384"}, str(wa))
check("5b. All tel: links use +919829433384", tel == {"tel:+919829433384"}, str(tel))
check("5c. Email is darshan2k123@yahoo.com", mail == {"mailto:darshan2k123@yahoo.com"}, str(mail))

# Prefilled WhatsApp text only on product "Enquire" buttons; every general button uses the plain link.
prefilled = {}
for f in htmls:
    for href in re.findall(r'href="(https://wa\.me/[^"]*)"', allt[f]):
        if "?" in href:
            prefilled.setdefault(f, []).append(unquote(href.split("?text=", 1)[1]))
ENQ_HEAD, ENQ_TAIL = "Hello K. K. Impex, I'm interested in ", ".\nSize:\nQuantity:\nCity:\nPlease share price and availability."
names_set = set(names)
bad_prefill = [(f, t) for f, ts in prefilled.items() for t in ts
               if not (t.startswith(ENQ_HEAD) and t.endswith(ENQ_TAIL) and t[len(ENQ_HEAD):-len(ENQ_TAIL)] in names_set)]
general_bad = []
for f in htmls:
    t = allt[f]
    for pat in (r'<a class="btn btn--gold btn--sm hdr-cta[^>]*href="([^"]+)"', r'<a class="fab" href="([^"]+)"',
                r'<a class="btn btn--wa btn--magnetic" href="([^"]+)"[^>]*>.{0,1200}?Get Wholesale Price on WhatsApp',
                r'<a class="tap tap--wa" href="([^"]+)"'):
        for href in re.findall(pat, t, re.S):
            if href != "https://wa.me/919829433384":
                general_bad.append((f, href))
    # header, drawer, footer, floating button and CTA bands: any wa.me link outside product cards / product enquiry
    shell = re.sub(r'<article class="pcard".*?</article>', "", t, flags=re.S)
    shell = re.sub(r'<a [^>]*href="https://wa\.me/[^"]*\?text=[^"]*"[^>]*>(?:(?!</a>).)*?Enquire(?: on WhatsApp)?</a>', "", shell, flags=re.S)
    general_bad += [(f, h) for h in re.findall(r'href="(https://wa\.me/[^"]*\?[^"]*)"', shell)]
check("5d. General WhatsApp buttons open wa.me/919829433384 with no text; prefilled text only on product Enquire buttons",
      not bad_prefill and not general_bad,
      f"{sum(map(len, prefilled.values()))} product-enquiry links OK; issues: {bad_prefill[:3] + general_bad[:3]}")

# Branding: text-only logo, no icon, no sub-line
logo_bad = hits(r'logo-mark|Jaipur · Since 2008|Jaipur &middot; Since 2008')
fav = allt["favicon.svg"]
check("1b. Text-only logo (no hexagon icon, no 'JAIPUR · SINCE 2008' line); favicon is 'KK' text",
      not logo_bad and ">KK</text>" in fav and "<path" not in fav and "<circle" not in fav, str(logo_bad))

# No Jaipur/Rajasthan anywhere in visible page text, except: the FAQ question about buying in Jaipur,
# the Contact page address line and the footer contact block (all other location mentions live in schema/meta/llms.txt).
FOOTER_LOC = "<li>Jaipur, Rajasthan, India</li>"
CONTACT_LOC = "<p>Jaipur, Rajasthan, India</p>"
FAQ_Q = "<summary>Where can I buy furniture fasteners wholesale in Jaipur?</summary>"
loc_bad = []
for f in htmls:
    t = allt[f]
    body = t[t.index("<body>"):]
    body = re.sub(r'<script.*?</script>', "", body, flags=re.S)
    body = re.sub(r'\s(alt|aria-label)="[^"]*"', "", body)        # not visible page text
    body = body.replace(FOOTER_LOC, "", 1)
    if f == "contact.html":
        body = body.replace(CONTACT_LOC, "", 1)
    if f == "faq.html":
        body = body.replace(FAQ_Q, "", 1)
    for txt in re.findall(r'>([^<]*(?:Jaipur|Rajasthan)[^<]*)<', body):
        loc_bad.append((f, " ".join(txt.split())[:70]))
check("2a. No 'Jaipur'/'Rajasthan' in visible text except FAQ question, Contact address line, footer contact block",
      not loc_bad and FAQ_Q in allt["faq.html"], str(loc_bad[:6]))
kept = {"meta descriptions": sum('Jaipur' in (parsed_desc or "") for parsed_desc in
                                  [re.search(r'<meta name="description" content="([^"]*)"', allt[f]).group(1) for f in htmls]),
        "JSON-LD Jaipur": all('"addressLocality": "Jaipur"' in allt[f] for f in htmls),
        "contact address line": "<p>Jaipur, Rajasthan, India</p>" in allt["contact.html"],
        "footer contact block": all("<li>Jaipur, Rajasthan, India</li>" in allt[f] for f in htmls),
        "llms.txt": "Jaipur, Rajasthan" in allt["llms.txt"]}
check("2b. Location kept in meta descriptions, JSON-LD, Contact address, footer contact, llms.txt",
      kept["meta descriptions"] >= 30 and all(v for k, v in kept.items() if k != "meta descriptions"), str(kept))
check("3. About page has no Milestones / Our journey section",
      not re.search(r"Milestones|Our journey|class=\"timeline\"", allt["about.html"]))
summary_n = allt["about.html"].count("K. K. Impex is a wholesaler and distributor of furniture fasteners and fittings")
check("3b. About page: the summary sentence appears exactly once", summary_n == 1, f"{summary_n} times")

# Audit items: no TODO comments in published HTML; CTA labels; enquiry guidance box; group spec lines
todo_files = [f for f in htmls if "TODO" in allt[f]]
check("A1. No TODO comments in published HTML; owner items listed in TODO.md",
      not todo_files and os.path.exists("TODO.md"), str(todo_files[:5]))
home = allt["index.html"]
hero = home[home.index('<section class="hero">'):home.index('</section>')]
hero_btns = re.findall(r'<a class="btn[^"]*"[^>]*>(?:<svg.*?</svg>)?([^<]+)</a>', hero, re.S)
cta_ok = (hero_btns == ["Get Wholesale Price on WhatsApp", f"Browse {len(names)} Products"]
          and 'class="hero-links"' in hero and "Download Catalogue (PDF)" in hero
          and all(">Get Price</a>" in allt[f] and "Get Quote" not in allt[f] for f in htmls))
check("A2. Hero: 1 primary + 1 secondary button, catalogue as text link; header says 'Get Price'", cta_ok, str(hero_btns))
send = re.search(r'<div class="sendbox">.*?</div>', allt["contact.html"], re.S)
send_items = re.findall(r"<li>([^<]+)</li>", send.group(0)) if send else []
check("A3. Contact page 'What to send us' box", send_items == ["Product name", "Size", "Quantity", "City", "Wholesale or retail"],
      str(send_items))
spec_bad = []
for g in data["groups"]:
    details = " ".join(d for p in data["products"] if p["group"] == g["id"] for d in p["details"]).lower()
    shown = re.search(rf'href="products\.html#group={g["id"]}".*?</a>', home, re.S).group(0)
    line = re.search(r'<p class="gspec">([^<]*)</p>', shown)
    if not g.get("specs"):
        if line or details.strip():
            spec_bad.append((g["id"], "missing line" if details.strip() else "line without known specs"))
        continue
    if not line or html.unescape(line.group(1)) != g["specs"]:
        spec_bad.append((g["id"], "not rendered"))
    # every size/number/finish word on the card line must come from that group's product details
    for tok in re.findall(r"[a-z]*\d[\w]*|thread|zinc|black|antique|sizes", g["specs"].lower()):
        if tok not in details:
            spec_bad.append((g["id"], tok))
check("A4. Group cards show a spec line built only from known product details (none for groups without specs)",
      not spec_bad, str(spec_bad))

# Product images: 800x800 WebP + JPG fallback + 400 px WebP, sharp-sized, under ~80 KB
from PIL import Image
img_bad = []
for p in data["products"]:
    for suffix, size in ((".webp", 800), (".jpg", 800), ("-400.webp", 400)):
        fpath = p["image"] + suffix
        if not os.path.exists(fpath):
            img_bad.append((fpath, "missing")); continue
        with Image.open(fpath) as im:
            if im.size != (size, size):
                img_bad.append((fpath, im.size))
    if os.path.getsize(p["image"] + ".webp") > 80 * 1024:
        img_bad.append((p["image"] + ".webp", os.path.getsize(p["image"] + ".webp") // 1024))
with Image.open("img/hero.webp") as im:
    hero_w = im.size[0]
check("6. 27 product images 800x800 WebP (<80 KB) + 400 px WebP + JPG; hero 1600 px wide",
      not img_bad and hero_w == 1600, str(img_bad[:5]))

check("7. Catalogue PDF present", os.path.exists("assets/KK_Impex_Catalogue.pdf"),
      f"{os.path.getsize('assets/KK_Impex_Catalogue.pdf') // 1024} KB")
check("11b. All internal links/assets resolve", not broken, str(broken[:10]))
check("14. sitemap/robots/404/favicons/manifest/og/llms exist", all(os.path.exists(x) for x in
      ["sitemap.xml", "robots.txt", "404.html", "favicon.svg", "favicon.png", "apple-touch-icon.png",
       "site.webmanifest", "img/og-image.jpg", "llms.txt"]))

print("\nSEO table (T = title length, D = description length)")
print(f"{'page':46} {'T':>3} {'D':>4} {'H1':>2} canon OG  title")
titles, descs, seo_ok = [], [], True
for f, p in parsed.items():
    t, d = p.title, p.meta.get("description", "")
    og = all(p.meta.get(k) for k in ("og:title", "og:description", "og:url", "og:image", "twitter:card"))
    c = bool(p.canon and p.canon.startswith(SITE_URL))
    ok = len(t) <= 60 and 0 < len(d) <= 155 and p.h1 == 1 and c and og
    seo_ok &= ok
    titles.append(t)
    descs.append(d)
    print(f"{f:46} {len(t):>3} {len(d):>4} {p.h1:>2} {'ok' if c else 'NO':>5} {'ok' if og else 'NO'}  {t}{'' if ok else '  <-- FAIL'}")
check("15a. Every page: title<=60, desc<=155, one H1, canonical, OG/Twitter", seo_ok, f"{len(parsed)} pages")
check("15b. Titles and descriptions unique", len(set(titles)) == len(titles) and len(set(descs)) == len(descs))
sm = open("sitemap.xml").read()
locs = re.findall(r"<loc>(.*?)</loc>", sm)
expected_locs = {SITE_URL + ("" if f == "index.html" else f) for f in htmls if f != "404.html"}
check("15c. Sitemap lists every indexable page with lastmod", set(locs) == expected_locs and sm.count("<lastmod>") == len(locs),
      f"{len(locs)} URLs")
rb = open("robots.txt").read()
bots = ["GPTBot", "OAI-SearchBot", "ChatGPT-User", "ClaudeBot", "Claude-SearchBot", "PerplexityBot",
        "Google-Extended", "Bingbot", "Applebot-Extended"]
check("15d. robots.txt allows AI crawlers + sitemap line",
      all(f"User-agent: {b}\nAllow: /" in rb for b in bots) and f"Sitemap: {SITE_URL}sitemap.xml" in rb)
check("15e. llms.txt links all 27 product pages",
      sum(f"{SITE_URL}products/{p['id']}.html" in allt["llms.txt"] for p in data["products"]) == 27)
check("16a. Every JSON-LD block parses", not ld_bad, f"{ld_ok} blocks OK {ld_bad}")
nap_bad = [f for f in htmls if not all(x in allt[f] for x in ("K. K. Impex", "+91 98294 33384", "Jaipur, Rajasthan", "+91-98294-33384"))]
check("16b. NAP on every page (K. K. Impex / +91 98294 33384 / Jaipur, Rajasthan) + schema phone", not nap_bad, str(nap_bad))
pr = allt["products.html"]
check("17. No-JS: all 27 product names + cards in products.html source",
      all(n.replace("&", "&amp;") in pr for n in names) and pr.count('class="pcard"') == 27)
types = {}
for f, p in parsed.items():
    for b in p.ld:
        for node in json.loads(b)["@graph"]:
            t = node["@type"]
            t = "+".join(t) if isinstance(t, list) else t
            types[t] = types.get(t, 0) + 1
print("\nJSON-LD node types:", types)
print("\nSUMMARY:", sum(ok for _, ok in res), "/", len(res), "passed")
