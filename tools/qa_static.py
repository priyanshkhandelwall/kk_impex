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
            "100 Series U Pins", "Nailer", "Screw Driver Bits", "Wooden Dowels",
            # added Dec 2026 from the owner's IndiaMART catalogue
            "Confirmat Screw", "Minifix Cam and Screw Set", "Double Open End Spanner", "Full Thread Stud Pin",
            "Furniture Barrel Nut", "Rivet Nut", "JCB Female Nut", "Male Female Jointing Nut", "Three Hole Tee Nut",
            "Iron Cross Hinge", "Toggle Latch", "Hydraulic Bed Lift Mechanism", "1013 Staple Pins", "2308 Staple Pins",
            "Mars T50 Pneumatic Brad Nailer", "N851 Pneumatic Nailer", "Mars F30T Brad Nailer", "Mars F50 Brad Nailer",
            "Meite V1015B V Nailer", "Automatic Sofa Decorative Pin Nailer", "Meite Sofa Deco Nailer with Pad",
            "8016 Pneumatic Stapler", "Meite HM515 Manual Tacker", "Pneumatic Nailer Spare Parts"]
N = len(EXPECTED)
res = []


def check(name, ok, info=""):
    res.append((name, ok))
    print(("PASS " if ok else "FAIL ") + name + (f"  – {info}" if info else ""))


src = open("js/products.js", encoding="utf-8").read()
data = json.loads(src[src.index("=", src.index("window.KK_DATA =")) + 1: src.rindex("}") + 1])
names = [p["name"] for p in data["products"]]
GROUPS_BY_ID = {g["id"]: g["name"] for g in data["groups"]}
check(f"1. {N} products, names match the expected list; plain characters only in names",
      sorted(names) == sorted(EXPECTED) and len(names) == N and all(ord(c) < 128 for n in names for c in n),
      f"{len(names)} products")

htmls = sorted(f.replace(os.sep, "/") for f in glob.glob("*.html") + glob.glob("products/*.html"))
text_files = htmls + glob.glob("js/*.js") + glob.glob("css/*.css") + glob.glob("tools/**/*.py", recursive=True) \
    + glob.glob("tools/pages/*.html") + ["sitemap.xml", "robots.txt", "llms.txt", "site.webmanifest", "favicon.svg"]
text_files = [f for f in text_files if "qa_" not in f]
allt = {f: open(f, encoding="utf-8").read() for f in text_files}


def hits(pat):
    return [f for f, t in allt.items() if re.search(pat, t, re.I)]


check("3. No 'K STAR' anywhere", not hits(r"k\s*-?\s*star"), str(hits(r"k\s*-?\s*star")))
check("4a. No 'Wodden' misspelling", not hits(r"wodden"), str(hits(r"wodden")))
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

# No Jaipur/Rajasthan anywhere in visible page text, except the Contact page location line and the footer
# contact block (all other location mentions live in schema/meta/llms.txt).
FOOTER_LOC = "<li>Jaipur, Rajasthan, India</li>"
CONTACT_LOC = "<dd>Jaipur, Rajasthan, India</dd>"
loc_bad = []
for f in htmls:
    t = allt[f]
    body = t[t.index("<body>"):]
    body = re.sub(r'<script.*?</script>', "", body, flags=re.S)
    body = re.sub(r'\s(alt|aria-label)="[^"]*"', "", body)        # not visible page text
    body = body.replace(FOOTER_LOC, "", 1)
    if f == "contact.html":
        body = body.replace(CONTACT_LOC, "", 1)
    for txt in re.findall(r'>([^<]*(?:Jaipur|Rajasthan)[^<]*)<', body):
        loc_bad.append((f, " ".join(txt.split())[:70]))
check("2a. No 'Jaipur'/'Rajasthan' in visible text except the Contact location line and footer contact block",
      not loc_bad, str(loc_bad[:6]))
kept = {"meta descriptions": sum('Jaipur' in (parsed_desc or "") for parsed_desc in
                                  [re.search(r'<meta name="description" content="([^"]*)"', allt[f]).group(1) for f in htmls]),
        "JSON-LD Jaipur": all('"addressLocality": "Jaipur"' in allt[f] for f in htmls),
        "contact location line": CONTACT_LOC in allt["contact.html"],
        "footer contact block": all("<li>Jaipur, Rajasthan, India</li>" in allt[f] for f in htmls),
        "llms.txt": "Jaipur, Rajasthan" in allt["llms.txt"]}
check("2b. Location kept in meta descriptions, JSON-LD, Contact address, footer contact, llms.txt",
      kept["meta descriptions"] >= 30 and all(v for k, v in kept.items() if k != "meta descriptions"), str(kept))
check("3. About page has no Milestones / Our journey section",
      not re.search(r"Milestones|Our journey|class=\"timeline\"", allt["about.html"]))
summary_n = allt["about.html"].count("K. K. Impex is a wholesaler, distributor and importer of furniture fasteners and fittings")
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
check("A3. Contact page 'What to send us' box", send_items == ["Product name", "Size", "Quantity", "City"],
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

# ---- Owner-confirmed facts (B-checks)
pub = {f: t for f, t in allt.items() if not f.startswith("tools/") or f.startswith("tools/pages/")}
pub.update({f: open(f, encoding="utf-8").read() for f in ("TODO.md", "README.md", "photos-new/README.md")})
check_files = {f: t for f, t in pub.items() if f not in ("TODO.md", "README.md")}
for label, pat in (("retail", r"retail"), ("international suppliers", r"international"),
                   ("interior contractors / designers", r"interior (contractor|designer)s?"), ("contractors", r"contractor"),
                   ("tested in-house", r"in-house"), ("imported products", r"\bimported\b")):
    bad = [f for f, t in check_files.items() if re.search(pat, t, re.I)]
    check(f"B1. No '{label}' in any page, schema, llms.txt, data or template", not bad, str(bad[:6]))


def text_of(h):
    return " ".join(html.unescape(re.sub(r"<[^>]+>", " ", h)).replace("\u2060", "").split())


def section(page, marker):
    t = allt[page]
    i = t.index(marker)
    return t[i:t.index("</section>", i)]


STRONG = ["Ready stock", "Bulk / wholesale prices", "Fast delivery", "Quality checked",
          f"Wide range ({len(names)}+ products)", "In business since 2008"]
for pg, marker in (("index.html", "Why K. K. Impex"),):
    sec = section(pg, marker)
    got = [text_of(h) for h in re.findall(r"<h3>(.*?)</h3>", sec)]
    icons = len(re.findall(r'<span class="ico"><svg', sec))
    check(f"B2. {pg}: the 6 strong points, in order, each with an icon", got == STRONG and icons == 6, str(got))
check("B2b. Home 'Why' subtitle", "<p>Six reasons buyers choose us.</p>" in section("index.html", "Why K. K. Impex"))
BUYERS = ["Furniture manufacturers", "Modular kitchen & wardrobe makers", "Carpenters & wood workshops",
          "Sofa & upholstery makers", "Hardware shops & dealers", "Wooden packaging & crate makers", "Builders"]
who = section("index.html", "Who we supply")
got = [text_of(x) for x in re.findall(r"<li>(.*?)</li>", who)]
check("B3. Home: the 7 buyer types, in order, heading 'Built for furniture and woodworking trades'",
      got == BUYERS and "<h2>Built for furniture and woodworking trades</h2>" in who, str(got))
TOP = ["T Series / 16 Gauge Brad Nails", "F Nails / Brad Nails 18 Gauge", "80 Series Staple Pins", "100 Series U Pins",
       "Iron D Nut", "Zinc Alloy D-Nut", "Tee Nuts", "Chip Board Screws"]
feat = section("index.html", "Featured products")
got = [html.unescape(x) for x in re.findall(r'<article class="pcard"[^>]*data-name="([^"]+)"', feat)]
check("B4. Home: featured products are the 8 top sellers, in order", got == TOP, str(got))
HOURS = "Monday – Saturday, 10 AM – 7 PM (IST)"
ORDER = [("Delivery", "All over India"), ("Delivery time", "Usually 1–3 days"),
         ("Minimum order", "Minimum order applies – ask on WhatsApp"), ("Payment", "Advance, via UPI / bank transfer"),
         ("Samples", "Paid samples available"), ("Business hours", HOURS)]
for pg, want in (("services.html", ORDER), ("contact.html", [r for r in ORDER if r[0] != "Payment"])):
    blk = re.search(r'<dl class="order-grid[^"]*">(.*?)</dl>', allt[pg], re.S)
    rows = [(text_of(a), text_of(b)) for a, b in re.findall(r"<dt>(.*?)</dt><dd>(.*?)</dd>", blk.group(1))] if blk else []
    check(f"B5. {pg}: 'Ordering & delivery' block with {len(want)} facts" + (" (no Payment)" if len(want) == 5 else ""),
          rows == want and "Ordering &amp; delivery" in allt[pg], str(rows))
check("B5b. Payment shown on Services and in the FAQ, not in the About table or on the Contact cards",
      "<dt>Payment</dt>" in allt["services.html"] and "<dt>Payment</dt>" not in allt["contact.html"]
      and ">Payment</th>" not in allt["about.html"] and "UPI or bank transfer" in allt["faq.html"])
contact_main = allt["contact.html"][allt["contact.html"].index("<main"):allt["contact.html"].index("</main>")]
check("B6. Contact: business hours, city line, form note",
      f"Business hours</dt><dd>{HOURS}</dd>" in contact_main and CONTACT_LOC in contact_main
      and "Sending opens WhatsApp or your email app with your message ready." in contact_main)
check("B6b. Footer contact block shows business hours on every page", all(f"<li>{HOURS}</li>" in allt[f] for f in htmls))

# FAQ: required topics, and FAQPage schema identical to the visible text
faq = allt["faq.html"]
vis = [(text_of(q), text_of(a)) for q, a in re.findall(r"<summary>(.*?)</summary><div class=\"ans\"><p>(.*?)</p></div>", faq)]
sch = next(n for b in parsed["faq.html"].ld for n in json.loads(b)["@graph"] if n["@type"] == "FAQPage")
sch_qa = [(" ".join(q["name"].split()), " ".join(q["acceptedAnswer"]["text"].split())) for q in sch["mainEntity"]]
check("B7. FAQPage schema identical to the visible questions and answers", vis == sch_qa and len(vis) >= 15,
      f"{len(vis)} visible / {len(sch_qa)} schema")
faq_txt = " ".join(q + " " + a for q, a in vis).lower()
need = {"minimum order": "minimum order applies", "delivery areas + time": "all over india. delivery usually takes 1–3 days",
        "payment": "upi or bank transfer", "samples": "paid samples", "hours": HOURS.lower()}
check("B8. FAQ answers minimum order, delivery areas/time, payment, samples, business hours",
      all(v in faq_txt for v in need.values()), str([k for k, v in need.items() if v not in faq_txt]))

hero_chip = re.search(r'spec-chip--b"><b>Since 2008</b>([^<]+)</div>', home)
tiles = [(text_of(b), text_of(sp)) for b, sp in re.findall(r"<li><b>(.*?)</b><span>(.*?)</span></li>", section("index.html", 'class="trust"'))]
check("B9. Home hero badge 'Wholesale & import' and the 4 stats tiles",
      hero_chip and html.unescape(hero_chip.group(1)) == "Wholesale & import"
      and tiles == [("Since 2008", "Established"), (f"{len(names)}+ products", "Fasteners & fittings"),
                    ("Wholesale & import", "Distributor & supplier"), ("Across India", "Delivery in 1–3 days")], str(tiles))
nails = re.search(r'href="products\.html#group=nails-pins-tools".*?</a>', home, re.S).group(0)
check("B10. Nails, Pins & Tools card: 'Also industrial staples – ask on WhatsApp'",
      '<p class="gnote">Also industrial staples – ask on WhatsApp</p>' in nails)
cta = section("index.html", "Get a quote</p>")
check("B11. Home CTA: subtext, WhatsApp primary + outline catalogue button, hours line",
      "<p>Send product names, sizes, quantities and your city. We reply with price and availability.</p>" in cta
      and re.search(r'class="btn btn--wa[^"]*"[^>]*>.*?Enquire on WhatsApp</a>\s*<a class="btn btn--ghost"[^>]*download>', cta, re.S)
      and '<p class="cta-note">Mon – Sat, 10 AM – 7 PM IST</p>' in cta)
ab = allt["about.html"]
facts_rows = [text_of(x) for x in re.findall(r'<th scope="row">(.*?)</th>', ab)]
check("B12. About: H1, facts table rows, approach cards",
      "<h1>About K. K. Impex</h1>" in ab
      and facts_rows == ["Proprietor", "Established", "Business type", "Business hours", "Delivery"]
      and all(f"<h3>{h}</h3>" in ab for h in ("Quality checked", "Organised ready stock", "Straight answers")), str(facts_rows))
sv = allt["services.html"]
cards = [text_of(h) for h in re.findall(r"<h3>(.*?)</h3>", section("services.html", "What we do"))]
check("B13. Services: subtitle + the 6 service cards",
      "Six ways K. K. Impex supports furniture manufacturers, workshops and dealers." in sv
      and cards == ["Wholesale Supply", "Quality-Checked Stock", "Warehousing & Ready Stock", "Pan-India Delivery",
                    "Samples on Request", "Catalogue & Product Guidance"], str(cards))
# ---- Polish fixes (P-checks)
check("P1. About: no 'Why choose us' section; 'Our approach' keeps its 3 cards",
      "Why choose us" not in ab and "Six reasons" not in ab
      and len(re.findall(r"<h3>", section("about.html", "Our approach"))) == 3)
WORDS = "zero one two three four five six seven eight nine ten eleven twelve".split()
G_WORD = WORDS[len(data["groups"])].capitalize()
check(f"P2. Home range heading '{G_WORD} product groups' (from the data) under eyebrow 'Our range'",
      f'<p class="eyebrow">Our range</p>\n      <h2>{G_WORD} product groups</h2>' in home)
slash_bad = [f for f in htmls if re.search(r"<(h1|h2|h3)[^>]*>(?:<a [^>]*>)?[^<]* / ", allt[f])]
nb_left = [f for f in htmls + ["tools/build_products.py"] if "title_nb" in allt.get(f, "")]
check("P3. Product names in headings: no forced last-two-words rule; '/' tied to both neighbours (&nbsp;/&nbsp;)",
      not slash_bad and not nb_left and "T Series&nbsp;/&nbsp;16 Gauge Brad Nails" in allt["products/t-series-16-gauge-brad-nails.html"],
      str(slash_bad[:3]))
check("P4. Services 'Quality-Checked Stock' text",
      "<h3>Quality-Checked Stock</h3>\n        <p>Every product is checked before it is packed and supplied.</p>" in sv)
steps = re.search(r'<ol class="steps[^"]*"[^>]*>(.*?)</ol>', sv, re.S)
nums = re.findall(r'<span class="num">(\d+)</span><h3>([^<]+)</h3>', steps.group(1)) if steps else []
check("P5. Services: 'Get a quote in three steps' as 3 numbered step cards",
      nums == [("01", "Choose products"), ("02", "Send your requirement"), ("03", "Receive your quote")], str(nums))
pp_bad = []
for p in data["products"]:
    t = allt[f"products/{p['id']}.html"]
    main_t = t[t.index("<main"):t.index('<section class="section tint">')]     # the page, before the related cards
    if main_t.count('class="tag-g"') or main_t.count(f'<p class="eyebrow">{html.escape(GROUPS_BY_ID[p["group"]])}</p>') != 1:
        pp_bad.append((p["id"], "group tag"))
    if re.search(r'Sizes / options</th><td><ul class="spec"><li>Sizes ', t):
        pp_bad.append((p["id"], "Sizes repeated"))
check("P6. Product pages: group tag shown once; 'Sizes / options' values don't repeat 'Sizes'", not pp_bad, str(pp_bad[:4]))
it_bad = [q for q, a in vis if re.search(r"\b(Contact it|It supplies|It also|it supplies)\b", a)]
check("P7. FAQ answers name K. K. Impex instead of 'it'",
      not it_bad and "Contact K. K. Impex on WhatsApp or call" in faq, str(it_bad))
cf = allt["contact.html"]
form_html = cf[cf.index("<form"):cf.index("</form>")]
check(f"P8. Contact form: grouped checkbox chips ({N}, in {len(data['groups'])} groups), no multi-select or Ctrl hint",
      "<select" not in form_html and "Ctrl" not in form_html
      and form_html.count('<input type="checkbox" name="products"') == len(names) and form_html.count('class="pgroup"') == len(data["groups"]))
pr_hero = allt["products.html"][allt["products.html"].index('<section class="page-hero'):allt["products.html"].index("</section>")]
check("P9. Products hero: photo collage (4 product images) on the right, Home hero plate style",
      'class="hero-collage plate"' in pr_hero and pr_hero.count('class="collage-tile"') == 4)

readme = open("photos-new/README.md", encoding="utf-8").read()
check("B14. photos-new/README.md lists every product file name (+ optional industrial-staples.jpg); process_photos.py exists",
      all(f"`{p['id']}.jpg`" in readme for p in data["products"]) and "`industrial-staples.jpg` (optional)" in readme
      and os.path.exists("tools/process_photos.py"))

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
check(f"6. {N} product images 800x800 WebP (<80 KB) + 400 px WebP + JPG; hero 1600 px wide",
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
check(f"15e. llms.txt links all {N} product pages",
      sum(f"{SITE_URL}products/{p['id']}.html" in allt["llms.txt"] for p in data["products"]) == N)
check("16a. Every JSON-LD block parses", not ld_bad, f"{ld_ok} blocks OK {ld_bad}")
nap_bad = [f for f in htmls if not all(x in allt[f] for x in ("K. K. Impex", "+91 98294 33384", "Jaipur, Rajasthan", "+91-98294-33384"))]
check("16b. NAP on every page (K. K. Impex / +91 98294 33384 / Jaipur, Rajasthan) + schema phone", not nap_bad, str(nap_bad))
pr = allt["products.html"]
check(f"17. No-JS: all {N} product names + cards in products.html source",
      all(n.replace("&", "&amp;") in pr for n in names) and pr.count('class="pcard"') == N)
types = {}
for f, p in parsed.items():
    for b in p.ld:
        for node in json.loads(b)["@graph"]:
            t = node["@type"]
            t = "+".join(t) if isinstance(t, list) else t
            types[t] = types.get(t, 0) + 1
print("\nJSON-LD node types:", types)
print("\nSUMMARY:", sum(ok for _, ok in res), "/", len(res), "passed")
