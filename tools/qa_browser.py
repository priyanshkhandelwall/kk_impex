"""Browser QA (needs: pip install playwright, Google Chrome installed, and a server on :8000).
Run from repo root:  python -m http.server 8000   then   python tools/qa_browser.py"""
import asyncio, glob, os, re
from urllib.parse import unquote
from playwright.async_api import async_playwright

BASE = "http://127.0.0.1:8000/"
PAGES = sorted(f.replace(os.sep, "/") for f in glob.glob("*.html") + glob.glob("products/*.html"))
res = []


def check(name, ok, info=""):
    res.append(ok)
    print(("PASS " if ok else "FAIL ") + name + (f"  – {info}" if info else ""))


async def visible_cards(pg):
    return await pg.eval_on_selector_all(".pcard", "els => els.filter(e => !e.hidden).length")


async def main():
    async with async_playwright() as p:
        b = await p.chromium.launch(channel="chrome")

        # --- 10/11: overflow + console errors on every page at every breakpoint
        errors, overflow = [], []
        for w in (360, 768, 1024, 1440):
            ctx = await b.new_context(viewport={"width": w, "height": 900})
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
            await ctx.close()
        check("10. No horizontal scroll at 360/768/1024/1440 on all pages", not overflow, str(overflow[:5]))
        check("11a. No console errors / failed local requests on any page", not errors, str(errors[:5]))

        ctx = await b.new_context(viewport={"width": 1280, "height": 900})
        pg = await ctx.new_page()
        await pg.add_init_script("window.__opened=[]; window.open=function(u){window.__opened.push(u);return null};")

        # --- 6: WhatsApp prefilled message encoding
        await pg.goto(BASE + "products.html")
        href = await pg.get_attribute('.pcard[data-id="soss-hinge"] .btn--wa', "href")
        decoded = unquote(href.split("?text=")[1])
        check("6. WhatsApp enquiry link URL-encoded correctly", href.startswith("https://wa.me/919829433384?text=Hello%20K.%20K.%20Impex%2C%20I%27m%20interested")
              and decoded == "Hello K. K. Impex, I'm interested in Soss Hinge. Please share price and availability.", decoded)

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
        check("8a. Filter chips + live search", n_all == 27 and n_d == 4 and hash_ == "#group=d-nuts-tee-nuts" and n_s == 5 and empty,
              f"all={n_all} dnuts={n_d} hash={hash_} 'allen'={n_s} empty-state={empty}")
        await pg.goto(BASE + "products.html#group=screws")
        n_screws = await visible_cards(pg)
        pressed = await pg.get_attribute('.chip[data-filter="screws"]', "aria-pressed")
        await pg.goto(BASE + "index.html")
        await pg.click('a.gcard[href="products.html#group=wood-fittings"]')
        await pg.wait_for_load_state("load")
        n_wood = await visible_cards(pg)
        check("8b. Deep links #group=… (direct + from Home card)", n_screws == 4 and pressed == "true" and n_wood == 1,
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

        # 9d: the live form starts empty (no value=, no selected options, empty textarea)
        prefilled = await frame.evaluate("""() => [...document.querySelectorAll('#enquiry-form input, #enquiry-form textarea')]
              .filter(e => e.value !== '').map(e => e.name)
            .concat([...document.querySelectorAll('#enquiry-form option')].filter(o => o.selected).map(o => 'option:' + o.value))""")
        src = await (await pg.request.get(BASE + "contact.html")).text()
        form_src = src[src.index('<form'):src.index('</form>')]
        src_prefill = re.findall(r'<input[^>]*\svalue=|<option[^>]*\sselected|<textarea[^>]*>[^<]+</textarea>', form_src)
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
        await fr.locator("#f-products").select_option(["Soss Hinge", "Zinc Alloy D-Nut"])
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

        # --- 17: no-JS
        nj = await b.new_context(java_script_enabled=False, viewport={"width": 1280, "height": 900})
        np_ = await nj.new_page()
        await np_.goto(BASE + "products.html")
        vis = await np_.eval_on_selector_all(".pcard", "els => els.filter(e => e.getBoundingClientRect().height > 0 && getComputedStyle(e).opacity === '1').length")
        txt = await np_.inner_text("main")
        await np_.goto(BASE + "index.html")
        op = await np_.evaluate("getComputedStyle(document.querySelector('.gcard')).opacity")
        check("17. No-JS: all 27 product cards visible and readable", vis == 27 and "Wooden Dowels" in txt and op == "1", f"visible={vis}")
        await nj.close()
        await b.close()
    print(f"\nSUMMARY: {sum(res)} / {len(res)} passed")


asyncio.run(main())
