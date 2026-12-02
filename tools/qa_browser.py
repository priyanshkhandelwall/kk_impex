"""Browser QA (needs: pip install playwright, Google Chrome installed, and a server on :8000).
Run from repo root:  python -m http.server 8000   then   python tools/qa_browser.py"""
import asyncio, glob, os, re
from urllib.parse import unquote
from playwright.async_api import async_playwright
import sys
sys.path.insert(0, "tools")
from config import SITE_URL

BASE = "http://127.0.0.1:8000/"
# expected counts come from the product data
import json
_src = open("js/products.js", encoding="utf-8").read()
DATA = json.loads(_src[_src.index("=", _src.index("window.KK_DATA =")) + 1: _src.rindex("}") + 1])
N = len(DATA["products"])
IN_GROUP = {g["id"]: sum(p["group"] == g["id"] for p in DATA["products"]) for g in DATA["groups"]}
N_ALLEN = sum("allen" in p["name"].lower() for p in DATA["products"])
SHOTS = os.environ.get("QA_SHOTS", os.path.join(os.environ.get("TEMP", "."), "kk-impex-qa"))   # screenshots (not committed)
os.makedirs(SHOTS, exist_ok=True)
PAGES = sorted(f.replace(os.sep, "/") for f in glob.glob("*.html") + glob.glob("products/*.html"))
res = []


def check(name, ok, info=""):
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  – {info}" if info else ""))


# Layout audit run on every page at every width. Reveal animations are switched off first so that
# element boxes are measured where they finally sit. Returns a list of problems (strings).
LAYOUT_JS = r"""(w) => {
  const out = [], R = e => e.getBoundingClientRect(), vis = e => { const r = R(e); return r.width > 0 && r.height > 0 && getComputedStyle(e).visibility !== 'hidden'; };
  const main = document.querySelector('main');
  // every page container is centred: left gap = right gap (wide screens)
  const vw = document.documentElement.clientWidth;
  document.querySelectorAll('.container').forEach(c => {
    if (!vis(c) || c.closest('[inert]')) return;
    const r = R(c), l = r.left, rt = vw - r.right;
    if (Math.abs(l - rt) > 2) out.push(`container not centred (${Math.round(l)} vs ${Math.round(rt)}): ${c.parentElement.className}`);
  });
  // header must not overlap the first heading
  const hb = R(document.querySelector('.site-header')).bottom, h1 = document.querySelector('main h1');
  if (h1 && R(h1).top < hb) out.push('header overlaps h1');
  // line length (paragraphs / list items with 2+ lines): about 75 characters max
  main.querySelectorAll('p, li, dd').forEach(e => {
    if (!vis(e) || e.closest('.marquee, .crumbs')) return;
    const lh = parseFloat(getComputedStyle(e).lineHeight) || 24, lines = Math.round(R(e).height / lh);
    const n = e.textContent.trim().length;
    if (lines >= 2 && n / lines > 80) out.push(`line length ${Math.round(n / lines)} ch: ${e.textContent.trim().slice(0, 40)}`);
  });
  // headings: no single orphaned word on the last line. Product names (cards, product H1) break naturally
  // with text-wrap: balance instead; for those, a "/" must never start or end a line.
  const productPage = location.pathname.includes('/products/');
  main.querySelectorAll('h1, h2, h3').forEach(h => {
    if (!vis(h)) return;
    const words = [], toks = [], walker = document.createTreeWalker(h, NodeFilter.SHOW_TEXT);
    while (walker.nextNode()) { const t = walker.currentNode; const re = /\S+/g; let m;
      while ((m = re.exec(t.data))) { const r = document.createRange(); r.setStart(t, m.index); r.setEnd(t, m.index + m[0].length);
        const rc = r.getClientRects()[0]; if (rc) { words.push(rc.top); toks.push(m[0]); } } }
    const isName = h.closest('.pcard') || (productPage && h.tagName === 'H1');
    if (isName) {
      toks.forEach((t, i) => { if (t === '/' && (Math.abs(words[i] - words[i - 1]) > 3 || Math.abs(words[i] - words[i + 1]) > 3))
        out.push('"/" at a line edge in: ' + h.textContent.trim()); });
      return;
    }
    if (words.length < 3) return;
    const tops = [...new Set(words.map(Math.round))].sort((a, b) => a - b);
    if (tops.length >= 2 && words.filter(t => Math.abs(t - tops[tops.length - 1]) < 3).length === 1) out.push('orphan word in heading: ' + h.textContent.trim().slice(0, 50));
  });
  // tap targets >= 44 px (buttons, chips, nav, footer, breadcrumbs, form controls, icon buttons)
  document.querySelectorAll('.btn, .chip, .qv, .nav a, .site-footer li a, .crumbs a, .logo, .modal-close, .nav-toggle, .drawer-close, .fab, .tap, .tlink, .hero-links a, .pchk span, .field input, .field select, .field textarea, .search input, .faq summary').forEach(e => {
    if (!vis(e) || e.closest('[inert]')) return;
    const r = R(e); if (r.height < 43.5 || r.width < 43.5) out.push(`tap target ${Math.round(r.width)}x${Math.round(r.height)}: ${(e.className || e.tagName) + ' ' + e.textContent.trim().slice(0, 25)}`);
  });
  // equal card heights: whole grid for .grid--eq (2+ columns), .who, .order-grid (2+ columns); per row for .pgrid
  const cols = g => new Set([...g.children].filter(vis).map(c => Math.round(R(c).left))).size;
  document.querySelectorAll('.grid--eq, .who, .order-grid').forEach(g => {
    if (cols(g) < 2) return;
    const hs = [...g.children].filter(vis).map(c => R(c).height);
    if (Math.max(...hs) - Math.min(...hs) > 1.5) out.push(`unequal heights in .${g.className.split(' ').join('.')}: ${hs.map(Math.round)}`);
  });
  document.querySelectorAll('.pgrid').forEach(g => {
    const rows = {}; [...g.children].filter(vis).forEach(c => (rows[Math.round(R(c).top)] ||= []).push(R(c).height));
    Object.values(rows).forEach(hs => { if (Math.max(...hs) - Math.min(...hs) > 1.5) out.push('unequal product card heights in a row'); });
  });
  // CTA bands: buttons the same height; heading at most 2 lines from 1024 px
  document.querySelectorAll('.cta').forEach(c => {
    const hs = [...c.querySelectorAll('.btn-row .btn')].map(b => Math.round(R(b).height));
    if (new Set(hs).size > 1) out.push('CTA buttons differ in height: ' + hs);
    const h2 = c.querySelector('h2'), lines = Math.round(R(h2).height / parseFloat(getComputedStyle(h2).lineHeight));
    if (w >= 1024 && lines > 2) out.push(`CTA heading ${lines} lines: ${h2.textContent}`);
  });
  // stats strip: 4 equal tiles, text centred both ways; 1 row from 768 px, 2x2 below;
  // the grid spans the same content box as the hero (same left and right edges), centred on the page
  const trust = document.querySelectorAll('.trust li');
  if (trust.length) {
    const ul = R(document.querySelector('.trust ul')), hc = document.querySelector('.hero .container'), hr = R(hc), cs = getComputedStyle(hc);
    const hl = hr.left + parseFloat(cs.paddingLeft), hrr = hr.right - parseFloat(cs.paddingRight);
    if (Math.abs(ul.left - hl) > 2 || Math.abs(ul.right - hrr) > 2) out.push(`stats grid edges ${Math.round(ul.left)}-${Math.round(ul.right)} vs hero ${Math.round(hl)}-${Math.round(hrr)}`);
    if (Math.abs(ul.left - (vw - ul.right)) > 2) out.push(`stats grid not centred (${Math.round(ul.left)} vs ${Math.round(vw - ul.right)})`);
    const ws = [...trust].map(li => R(li).width), tops = new Set([...trust].map(li => Math.round(R(li).top)));
    if (Math.max(...ws) - Math.min(...ws) > 1) out.push('stats tiles unequal widths ' + ws.map(Math.round));
    if (tops.size !== (w >= 768 ? 1 : 2)) out.push('stats tiles rows = ' + tops.size);
    trust.forEach(li => {
      const r = R(li), kids = [...li.children].map(R);
      const x0 = Math.min(...kids.map(k => k.left)), x1 = Math.max(...kids.map(k => k.right));
      const y0 = Math.min(...kids.map(k => k.top)), y1 = Math.max(...kids.map(k => k.bottom));
      kids.forEach(k => { if (Math.abs((k.left + k.right) / 2 - (r.left + r.right) / 2) > 2) out.push('stats text not centred horizontally: ' + li.textContent); });
      if (Math.abs((y0 + y1) / 2 - (r.top + r.bottom) / 2) > 2) out.push('stats text not centred vertically: ' + li.textContent);
    });
  }
  // 5 ordering cards: 3 + 2 with the second row centred (desktop), 2 + 2 + 1 centred (tablet), 1 column (phone)
  document.querySelectorAll('.order-grid--5').forEach(g => {
    const rows = {}, gr = R(g); [...g.children].forEach(c => (rows[Math.round(R(c).top)] ||= []).push(R(c)));
    const counts = Object.values(rows).map(r => r.length).join(), want = w >= 1024 ? '3,2' : w >= 600 ? '2,2,1' : '1,1,1,1,1';
    if (counts !== want) out.push(`ordering cards rows ${counts} (want ${want})`);
    const last = Object.values(rows).pop(), l = Math.min(...last.map(r => r.left)) - gr.left, rr = gr.right - Math.max(...last.map(r => r.right));
    if (Math.abs(l - rr) > 2) out.push(`ordering cards last row not centred (${Math.round(l)} vs ${Math.round(rr)})`);
  });
  // who we supply: 4 + 3 with the second row centred (desktop), 2 columns with the last tile centred (below)
  const who = document.querySelector('.who');
  if (who) {
    const items = [...who.children], ur = R(who), rows = {};
    items.forEach(li => (rows[Math.round(R(li).top)] ||= []).push(R(li)));
    const counts = Object.values(rows).map(r => r.length), want = w >= 1024 ? '4,3' : '2,2,2,1';
    if (counts.join() !== want) out.push(`who rows ${counts} (want ${want})`);
    const last = Object.values(rows).pop(), l = Math.min(...last.map(r => r.left)) - ur.left, rr = ur.right - Math.max(...last.map(r => r.right));
    if (Math.abs(l - rr) > 2) out.push(`who last row not centred (${Math.round(l)} vs ${Math.round(rr)})`);
  }
  return out;
}"""
NO_MOTION = "body{animation:none!important}.js .reveal,.js .hero-copy>*{transition:none!important;animation:none!important;opacity:1!important;transform:none!important}"
MAIN_PAGES = ["index.html", "about.html", "services.html", "products.html", "contact.html"]


async def settle(pg):
    """Show everything (no reveal animation), load lazy images, wait for fonts."""
    await pg.add_style_tag(content=NO_MOTION)
    await pg.evaluate("""async () => { document.querySelectorAll('.reveal').forEach(e => e.classList.add('is-in'));
        document.querySelectorAll('img[loading=lazy]').forEach(i => i.loading = 'eager');
        await document.fonts.ready;
        await Promise.all([...document.images].map(i => i.complete ? 0 : new Promise(r => { i.onload = i.onerror = r; }))); }""")


async def serve_local(route):
    rel = unquote(route.request.url[len(SITE_URL):].split("#")[0].split("?")[0]) or "index.html"
    if os.path.isfile(rel):
        await route.fulfill(path=rel)
    else:
        await route.fulfill(status=404, body="not found")


async def visible_cards(pg):
    return await pg.eval_on_selector_all(".pcard", "els => els.filter(e => !e.hidden).length")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")

        # --- 10/11: overflow + console errors + layout audit on every page at every breakpoint
        errors, overflow, layout, broken_img = [], [], [], []
        for w in (360, 390, 768, 1024, 1280, 1440, 1680, 1920, 2560):
            ctx = await b.new_context(viewport={"width": w, "height": 900})
            # 404.html uses absolute live URLs: serve those from the local build instead
            await ctx.route(SITE_URL + "**", serve_local)
            pg = await ctx.new_page()
            cur = {"page": ""}
            pg.on("console", lambda m: errors.append((w, cur["page"], m.text)) if m.type == "error" else None)
            pg.on("pageerror", lambda e: errors.append((w, cur["page"], str(e))))
            pg.on("requestfailed", lambda r: errors.append((w, cur["page"], f"failed {r.url} {r.failure}")) if "127.0.0.1" in r.url and "ABORTED" not in (r.failure or "") else None)
            for f in PAGES:
                cur["page"] = f
                r = await pg.goto(BASE + f, wait_until="load")
                if r.status != 200 and f != "404.html":
                    errors.append((w, f, f"HTTP {r.status}"))
                sw = await pg.evaluate("document.documentElement.scrollWidth")
                if sw > w:
                    overflow.append((w, f, sw))
                await settle(pg)
                layout += [(w, f, x) for x in await pg.evaluate(LAYOUT_JS, w)]
                broken_img += [(w, f, x) for x in await pg.evaluate(
                    "[...document.images].filter(i => !i.naturalWidth).map(i => i.currentSrc || i.src)")]
                if f in MAIN_PAGES and w in (390, 1440) or (f == "index.html" and w in (1920, 2560)):
                    await pg.screenshot(path=os.path.join(SHOTS, f"{f[:-5]}-{w}.png"), full_page=True)
            await ctx.close()
        check("10. No horizontal scroll at 360–2560 px on all pages", not overflow, str(overflow[:5]))
        check("10b. Layout (360–2560 px): containers centred, stats grid aligned with the hero, no header overlap, line length <= ~80 ch, no orphan heading words, tap targets >= 44 px, "
              "equal card heights, CTA buttons equal + heading <= 2 lines, stats strip centred, who-grid 4+3 centred",
              not layout, "\n       ".join(map(str, layout[:25])))
        check("10c. Every image loads (all pages, all widths)", not broken_img, str(broken_img[:5]))
        print(f"     full-page screenshots: {SHOTS}\\<page>-1440.png / -390.png")
        check("11a. No console errors / failed local requests on any page", not errors, str(errors[:5]))

        ctx = await b.new_context(viewport={"width": 1280, "height": 900})
        pg = await ctx.new_page()
        await pg.add_init_script("window.__opened=[]; window.open=function(u){window.__opened.push(u);return null};")

        # --- 6: WhatsApp prefilled message encoding
        await pg.goto(BASE + "products.html")
        href = await pg.get_attribute('.pcard[data-id="soss-hinge"] .btn--wa', "href")
        decoded = unquote(href.split("?text=")[1])
        enq = "Hello K. K. Impex, I'm interested in Soss Hinge.\nSize:\nQuantity:\nCity:\nPlease share price and availability."
        await pg.click('.pcard[data-id="soss-hinge"] .pimg')
        await pg.wait_for_timeout(200)
        modal_txt = unquote((await pg.get_attribute("#qv-wa", "href")).split("?text=")[1])
        await pg.keyboard.press("Escape")
        check("6. Product Enquire message (card + quick view): URL-encoded, Size/Quantity/City lines",
              href.startswith("https://wa.me/919829433384?text=Hello%20K.%20K.%20Impex%2C%20I%27m%20interested")
              and "%0ASize%3A%0AQuantity%3A%0ACity%3A%0A" in href and decoded == enq and modal_txt == enq,
              decoded.replace("\n", " / "))

        # --- 7: catalogue
        r = await pg.request.get(BASE + "assets/KK_Impex_Catalogue.pdf")
        check("7. Catalogue download link returns the PDF", r.status == 200 and r.headers.get("content-type") == "application/pdf",
              f"{r.status} {r.headers.get('content-type')}")

        # --- 8: filters, search, deep links, modal
        n_all = await visible_cards(pg)
        await pg.click('.chip[data-filter="d-nuts-tee-nuts"]')
        n_d = await visible_cards(pg)
        hash_ = await pg.evaluate("location.hash")
        await pg.click('.chip[data-filter="all"]')
        await pg.fill("#product-search", "allen")
        n_s = await visible_cards(pg)
        await pg.fill("#product-search", "zzz")
        empty = await pg.is_visible("#no-results")
        await pg.fill("#product-search", "")
        check("8a. Filter chips + live search", n_all == N and n_d == IN_GROUP["d-nuts-tee-nuts"] and hash_ == "#group=d-nuts-tee-nuts" and n_s == N_ALLEN and empty,
              f"all={n_all} dnuts={n_d} hash={hash_} 'allen'={n_s} empty-state={empty}")
        await pg.goto(BASE + "products.html#group=screws")
        n_screws = await visible_cards(pg)
        pressed = await pg.get_attribute('.chip[data-filter="screws"]', "aria-pressed")
        await pg.goto(BASE + "index.html")
        await pg.click('a.gcard[href="products.html#group=wood-fittings"]')
        await pg.wait_for_load_state("load")
        n_wood = await visible_cards(pg)
        check("8b. Deep links #group=… (direct + from Home card)", n_screws == IN_GROUP["screws"] and pressed == "true" and n_wood == IN_GROUP["wood-fittings"],
              f"screws={n_screws} wood via home={n_wood}")

        await pg.goto(BASE + "products.html")
        await pg.focus('.pcard[data-id="tee-nuts"] .qv')
        await pg.keyboard.press("Enter")
        await pg.wait_for_timeout(200)
        open1 = await pg.evaluate("document.getElementById('qv-modal').classList.contains('is-open')")
        title = await pg.text_content("#qv-title")
        focus_in = await pg.evaluate("document.getElementById('qv-modal').contains(document.activeElement)")
        for _ in range(8):
            await pg.keyboard.press("Tab")
        trapped = await pg.evaluate("document.getElementById('qv-modal').contains(document.activeElement)")
        await pg.keyboard.press("Escape")
        await pg.wait_for_timeout(100)
        closed_esc = not await pg.evaluate("document.getElementById('qv-modal').classList.contains('is-open')")
        returned = await pg.evaluate("document.activeElement.matches('.pcard[data-id=\"tee-nuts\"] .qv')")
        await pg.click('.pcard[data-id="soss-hinge"] .pimg')
        await pg.wait_for_timeout(200)
        wa_m = await pg.get_attribute("#qv-wa", "href")
        await pg.mouse.click(5, 450)
        await pg.wait_for_timeout(100)
        closed_bg = not await pg.evaluate("document.getElementById('qv-modal').classList.contains('is-open')")
        await pg.click('.pcard[data-id="nailer"] .pimg')
        await pg.wait_for_timeout(200)
        await pg.click(".modal-close")
        closed_btn = not await pg.evaluate("document.getElementById('qv-modal').classList.contains('is-open')")
        check("8c. Quick-view modal: opens, focus moves in + trapped, Esc/backdrop/close button, focus returns",
              all([open1, title == "Tee Nuts", focus_in, trapped, closed_esc, returned, closed_bg, closed_btn, "Soss%20Hinge" in wa_m]),
              f"open={open1} title={title} focusIn={focus_in} trapped={trapped} esc={closed_esc} return={returned} backdrop={closed_bg} btn={closed_btn}")

        m = await b.new_context(viewport={"width": 360, "height": 740})
        mp = await m.new_page()
        await mp.goto(BASE + "about.html")
        await mp.click(".nav-toggle")
        await mp.wait_for_timeout(300)
        d_open = await mp.evaluate("document.getElementById('drawer').classList.contains('is-open')")
        exp = await mp.get_attribute(".nav-toggle", "aria-expanded")
        cur_page = await mp.get_attribute('#drawer a[aria-current="page"]', "href")
        await mp.keyboard.press("Escape")
        d_closed = not await mp.evaluate("document.getElementById('drawer').classList.contains('is-open')")
        await mp.click(".nav-toggle")
        await mp.wait_for_timeout(300)
        await mp.click('#drawer a[href="products.html"]')
        await mp.wait_for_load_state("load")
        nav_ok = mp.url.endswith("products.html")
        check("8d. Mobile menu: opens, aria-expanded, active page, Esc closes, links navigate",
              d_open and exp == "true" and cur_page == "about.html" and d_closed and nav_ok)
        await mp.goto(BASE + "index.html")
        await mp.evaluate("window.scrollTo(0,400)")
        await mp.wait_for_timeout(150)
        scrolled = await mp.evaluate("document.querySelector('.site-header').classList.contains('is-scrolled')")
        # Products page: scroll the filter chips under the header – nothing may show through or sit on top of it
        await mp.goto(BASE + "products.html")
        await mp.evaluate("scrollTo(0, document.querySelector('.chips').getBoundingClientRect().top + scrollY - 30)")
        await mp.wait_for_timeout(600)
        cover = await mp.evaluate("""() => { const h = document.querySelector('.site-header'), r = h.getBoundingClientRect();
            const alpha = parseFloat((getComputedStyle(h).backgroundColor.match(/[\\d.]+(?=\\))/) || ['1'])[0]);
            const pts = [0.1, 0.3, 0.5, 0.7, 0.9].map(x => document.elementFromPoint(r.width * x, r.height / 2));
            return { alpha, onTop: pts.every(el => h.contains(el)) }; }""")
        check("8e. Sticky header shrinks on scroll; opaque and on top of the filter chips (no ghost text)",
              scrolled and cover["onTop"] and cover["alpha"] >= 0.95, str(cover))
        await m.close()

        # --- 9: contact form
        # Nothing may leave the browser: the form runs inside a sandboxed iframe with no
        # allow-popups / allow-top-navigation*, so Chrome refuses to hand mailto: (or any external
        # protocol) to the OS mail app. window.open is stubbed by the init script (records wa.me URLs).
        # The attempted mailto: URL is read from the CDP Page.frameRequestedNavigation event.
        async def qa_host(route):
            await route.fulfill(content_type="text/html", body=(
                '<!doctype html><iframe id="qa" src="contact.html" style="width:1200px;height:2400px;border:0" '
                'sandbox="allow-scripts allow-same-origin allow-forms"></iframe>'))
        await pg.route("**/__qa_contact_host.html", qa_host)
        cdp = await ctx.new_cdp_session(pg)
        await cdp.send("Page.enable")
        nav_requests = []
        cdp.on("Page.frameRequestedNavigation", lambda e: nav_requests.append(e["url"]))
        blocked = []
        pg.on("console", lambda m: blocked.append(m.text) if "external protocol blocked by sandbox" in m.text else None)
        await pg.goto(BASE + "__qa_contact_host.html")
        fr = pg.frame_locator("#qa")
        await fr.locator("#enquiry-form").wait_for()
        frame = next(f for f in pg.frames if f.url.endswith("contact.html"))

        # 9d: the live form starts empty (no typed values, no ticked product chips, empty textarea)
        prefilled = await frame.evaluate("""() => [...document.querySelectorAll('#enquiry-form input:not([type=checkbox]), #enquiry-form textarea')]
              .filter(e => e.value !== '').map(e => e.name)
            .concat([...document.querySelectorAll('#enquiry-form input[type=checkbox]')].filter(o => o.checked).map(o => 'checked:' + o.value))""")
        src = await (await pg.request.get(BASE + "contact.html")).text()
        form_src = src[src.index('<form'):src.index('</form>')]
        src_prefill = re.findall(r'<input(?![^>]*type="checkbox")[^>]*\svalue=|<input[^>]*\schecked|<textarea[^>]*>[^<]+</textarea>', form_src)
        n_chips = await frame.evaluate("document.querySelectorAll('#enquiry-form .pchk input[type=checkbox][name=products]').length")
        no_select = await frame.evaluate("!document.querySelector('#enquiry-form select')")
        check("9d. Live contact form has no pre-filled values (DOM on load + HTML source)",
              not prefilled and not src_prefill and "Ravi" not in src, f"dom={prefilled} source={src_prefill}")

        await fr.locator('button[value="whatsapp"]').click()
        errs = await frame.eval_on_selector_all(".err", "els => els.map(e => e.textContent).filter(Boolean)")
        inval = await frame.eval_on_selector_all("[aria-invalid=true]", "els => els.map(e => e.name)")
        opened0 = await frame.evaluate("window.__opened.length")
        await fr.locator("#f-name").fill("Ravi Sharma")
        await fr.locator("#f-company").fill("Sharma Furniture")
        await fr.locator("#f-city").fill("Jodhpur")
        await fr.locator("#f-phone").fill("98765")
        await fr.locator("#f-msg").fill("Need rates.")
        await fr.locator('button[value="whatsapp"]').click()
        phone_err = await fr.locator("#err-phone").text_content()
        await fr.locator("#f-phone").fill("+91 98765 43210")
        # tap the product chips (the label, as a finger would); tap one twice to check that it un-ticks
        for v in ("Soss Hinge", "Zinc Alloy D-Nut", "Nailer", "Nailer"):
            await fr.locator(f'.pchk:has(input[value="{v}"])').click()
        ticked = await frame.evaluate("[...document.querySelectorAll('input[name=products]:checked')].map(i => i.value)")
        check(f"9e. Contact form: {N} tap-to-select product chips (no multi-select); tapping ticks and un-ticks",
              n_chips == N and no_select and ticked == ["Zinc Alloy D-Nut", "Soss Hinge"], f"chips={n_chips} ticked={ticked}")
        await fr.locator("#f-qty").fill("500 pcs")
        await fr.locator('button[value="whatsapp"]').click()
        opened = await frame.evaluate("window.__opened")
        msg = unquote(opened[-1].split("?text=")[1]) if opened else ""
        done = await fr.locator("#form-done").text_content()
        expected = ("Hello K. K. Impex, I would like a quote.\n\nName: Ravi Sharma\nCompany: Sharma Furniture\nCity: Jodhpur\n"
                    "Phone: +91 98765 43210\nProduct(s): Zinc Alloy D-Nut, Soss Hinge\nQuantity: 500 pcs\n\nMessage: Need rates.")
        check("9a. Form validation (required + phone format, inline errors, no send)",
              len(errs) == 3 and set(inval) == {"name", "phone", "message"} and opened0 == 0 and "valid phone" in phone_err, f"{errs}")
        check("9b. Send on WhatsApp builds correct message + confirmation (window.open stubbed, nothing opened)",
              bool(opened) and opened[-1].startswith("https://wa.me/919829433384?text=") and msg == expected and "Thank you" in done)
        print("     WhatsApp message:\n       " + msg.replace("\n", "\n       "))

        await fr.locator('button[value="email"]').click()
        await pg.wait_for_timeout(500)
        mail_url = next((u for u in nav_requests if u.startswith("mailto:")), "")
        subject = unquote(mail_url.split("subject=")[1].split("&")[0]) if mail_url else ""
        mail_body = unquote(mail_url.split("&body=")[1]) if "&body=" in mail_url else ""
        done = await fr.locator("#form-done").text_content()
        still_on_form = frame.url.endswith("contact.html")
        check("9c. Send by Email builds correct mailto: (blocked by sandbox, mail app not opened)",
              mail_url.startswith("mailto:darshan2k123@yahoo.com?subject=")
              and subject == "Quote enquiry from Ravi Sharma – K. K. Impex website"
              and mail_body == expected and "email app" in done and bool(blocked) and still_on_form,
              f"captured={bool(mail_url)} blocked={bool(blocked)} still_on_form={still_on_form}")
        print(f"     mailto (captured, not opened): {mail_url[:110]}…")
        await pg.unroute("**/__qa_contact_host.html")
        await cdp.detach()

        # --- 12: reduced motion
        rm = await b.new_context(reduced_motion="reduce")
        rp = await rm.new_page()
        await rp.goto(BASE + "index.html")
        anim = await rp.evaluate("""() => ['.float','.marquee-track','.fab','.hero-copy > h1'].map(s =>
            getComputedStyle(document.querySelector(s)).animationName + '|' + getComputedStyle(document.querySelector(s), s==='.fab'?'::before':null).animationName)""")
        rev = await rp.evaluate("getComputedStyle(document.querySelector('.gcard')).opacity")
        check("12. prefers-reduced-motion disables animations", all(a == "none|none" for a in anim) and rev == "1", str(anim))
        await rm.close()

        # --- A5: scroll-reveal never leaves content hidden (no scrolling at all)
        rv = await b.new_context(viewport={"width": 1280, "height": 900})
        vp = await rv.new_page()
        reveal_res = {}
        for name in ("index.html", "products.html"):
            await vp.goto(BASE + name, wait_until="load")
            await vp.wait_for_timeout(250)
            early = await vp.evaluate("""() => { const r = [...document.querySelectorAll('.reveal')];
                const inView = r.filter(e => e.getBoundingClientRect().top < innerHeight);
                return { total: r.length, inView: inView.length, inViewShown: inView.filter(e => e.classList.contains('is-in')).length,
                         below: r.length - inView.length, belowShownEarly: r.filter(e => e.getBoundingClientRect().top >= innerHeight && e.classList.contains('is-in')).length }; }""")
            await vp.wait_for_timeout(1450)     # 1.7 s after load: past the 1.5 s fallback, still without scrolling
            not_marked = await vp.evaluate("[...document.querySelectorAll('.reveal')].filter(e => !e.classList.contains('is-in')).length")
            await vp.wait_for_timeout(1600)     # let the fade-in (0.8 s + stagger) finish
            not_opaque = await vp.evaluate("[...document.querySelectorAll('.reveal')].filter(e => parseFloat(getComputedStyle(e).opacity) < 0.99).length")
            await vp.screenshot(path=os.path.join(SHOTS, f"noscroll-{name.replace('.html', '')}.png"), full_page=True)
            reveal_res[name] = dict(early, notShownAt1_7s=not_marked, notOpaqueAt3_3s=not_opaque)
        pr = await rv.new_page()
        await pr.goto(BASE + "index.html", wait_until="load")
        await pr.emulate_media(media="print")
        hidden_print = await pr.evaluate("[...document.querySelectorAll('.reveal')].filter(e => getComputedStyle(e).opacity !== '1').length")
        await rv.close()
        ok_rev = all(r["inViewShown"] == r["inView"] and r["notShownAt1_7s"] == 0 and r["notOpaqueAt3_3s"] == 0
                     for r in reveal_res.values())
        check("A5. Reveal: in-viewport content shown on load, everything shown after 1.5 s without scrolling, and on print",
              ok_rev and hidden_print == 0, f"{reveal_res} print_hidden={hidden_print}")
        print(f"     screenshots: {os.path.join(SHOTS, 'noscroll-index.png')}, {os.path.join(SHOTS, 'noscroll-products.png')}")

        # --- 17: no-JS
        nj = await b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 900})
        np_ = await nj.new_page()
        await np_.goto(BASE + "products.html")
        vis = await np_.eval_on_selector_all(".pcard", "els => els.filter(e => e.getBoundingClientRect().height > 0 && getComputedStyle(e).opacity === '1').length")
        txt = await np_.inner_text("main")
        await np_.goto(BASE + "index.html")
        op = await np_.evaluate("getComputedStyle(document.querySelector('.gcard')).opacity")
        check(f"17. No-JS: all {N} product cards visible and readable", vis == N and "Wooden Dowels" in txt and op == "1", f"visible={vis}")
        await nj.close()
        await b.close()
    print(f"\nSUMMARY: {sum(res)} / {len(res)} passed")


asyncio.run(main())
