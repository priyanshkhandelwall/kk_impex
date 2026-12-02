"""Turn new product photos in photos-new/ into site images, then rebuild the site.

Usage (from the repo root; needs pillow, numpy, opencv-python-headless):
    python tools/process_photos.py              # process every photo in photos-new/
    python tools/process_photos.py --dry-run    # only show which file matches which product
    python tools/process_photos.py --no-build   # skip the site rebuild
For each photo: auto-trim, centre the product on a clean white square with even padding, export
img/products/<slug>.webp|.jpg (800 px) + <slug>-400.webp (400 px), and add it to a before/after contact sheet
(photos-new/_contact-sheet.jpg). File names may be loose ("Soss Hinge.jpeg", "soss_hinge (1).png"): they are
matched to the product slug or name. See photos-new/README.md for the exact names.
"""
import argparse, difflib, json, os, re, subprocess, sys
import cv2
import numpy as np
from PIL import Image, ImageDraw, ImageFont, ImageOps

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, "photos-new")
OUT_DIR = os.path.join(ROOT, "img", "products")
EXTS = {".jpg", ".jpeg", ".png", ".webp", ".tif", ".tiff", ".bmp", ".heic"}
EXTRA = {"industrial-staples": "Industrial Staples"}   # optional photos with no product page yet
PAD = 0.07      # even white padding around the product, fraction of the square side (same as crop_images.py)
OUT, SMALL, Q = 800, 400, 82


def load_products():
    src = open(os.path.join(ROOT, "js", "products.js"), encoding="utf-8").read()
    data = json.loads(src[src.index("=", src.index("window.KK_DATA =")) + 1: src.rindex("}") + 1])
    names = {p["id"]: p["name"] for p in data["products"]}
    names.update(EXTRA)
    return names


def norm(s):
    s = re.sub(r"\((\d+)\)|\bcopy\b|\bfinal\b|\bhd\b|\bnew\b|\bimg\b", " ", s.lower())
    return re.sub(r"[^a-z0-9]+", "-", s).strip("-")


def match(stem, names):
    """Slug for a loosely named file, or None."""
    key = norm(stem)
    keys = {slug: slug for slug in names}
    keys.update({norm(n): slug for slug, n in names.items()})
    if key in keys:
        return keys[key]
    key2 = re.sub(r"-\d+$", "", key)            # "soss-hinge-2"
    if key2 in keys:
        return keys[key2]
    close = difflib.get_close_matches(key, list(keys), n=1, cutoff=0.82)
    return keys[close[0]] if close else None


def load(path):
    im = ImageOps.exif_transpose(Image.open(path))
    if im.mode in ("RGBA", "LA", "P"):
        im = im.convert("RGBA")
        bg = Image.new("RGBA", im.size, (255, 255, 255, 255))
        im = Image.alpha_composite(bg, im)
    return im.convert("RGB")


def background(a):
    """Smooth model of an uneven light backdrop (gradient, vignetting): a 2nd-order polynomial surface per
    channel, fitted to backdrop pixels only and refined a few times. Returns an array shaped like `a`."""
    h, w = a.shape[:2]
    s = 256 / max(h, w)
    sm = cv2.resize(a, (max(8, int(w * s)), max(8, int(h * s))), interpolation=cv2.INTER_AREA)
    sh, sw = sm.shape[:2]
    yy, xx = np.mgrid[0:sh, 0:sw]
    X = np.stack([np.ones_like(xx), xx, yy, xx * xx, xx * yy, yy * yy], -1).reshape(-1, 6).astype(np.float64) / [1, sw, sh, sw * sw, sw * sh, sh * sh]
    px = sm.reshape(-1, 3).astype(np.float64)
    lum, sat = px.min(1), px.max(1) - px.min(1)
    b = max(2, min(sh, sw) // 12)
    ring = np.zeros((sh, sw), bool)
    ring[:b], ring[-b:], ring[:, :b], ring[:, -b:] = True, True, True, True
    ring = ring.reshape(-1)
    # start from the bright, grey part of the border, then refit on every pixel close to the surface
    sel = ring & (lum >= np.percentile(lum[ring], 40)) & (sat < 40)
    for _ in range(4):
        coef, *_ = np.linalg.lstsq(X[sel], px[sel], rcond=None)
        fit = X @ coef
        sel = (np.abs(px - fit).max(1) < 18) & (sat < 40)
        if sel.sum() < 50:
            break
    fit = fit.reshape(sh, sw, 3).astype(np.float32)
    return cv2.resize(fit, (w, h), interpolation=cv2.INTER_CUBIC)


def clean(img):
    """Auto-trim and whiten the background; returns the product on a white square canvas."""
    # Work at a sensible size: big phone photos are reduced so the long side is at most 2400 px.
    if max(img.size) > 2400:
        img.thumbnail((2400, 2400), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    h, w = a.shape[:2]
    # Busy backdrop (cardboard box, desk, shop floor): background removal would wash the photo out, so keep the
    # photo as it is, centred on the white square. "Busy" = most of the photo's border is not light and neutral.
    b = max(4, min(h, w) // 25)
    ring = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    light = (ring.min(axis=1) > 150) & (ring.max(axis=1) - ring.min(axis=1) < 40)
    if light.mean() < 0.4:
        side = int(max(h, w) * 1.04)
        canvas = Image.new("RGB", (side, side), (255, 255, 255))
        canvas.paste(img, ((side - w) // 2, (side - h) // 2))
        return canvas
    # Divide out the uneven backdrop, so the backdrop becomes white and the product keeps its shading.
    a = np.clip(a / np.maximum(background(a), 1) * 255, 0, 255)
    diff = 255 - a.min(axis=2)
    sat = a.max(axis=2) - a.min(axis=2)
    fg = (diff > 38) | (sat > 40)
    # Smooth, light, colourless areas are backdrop too: paper/table edges and soft cast shadows.
    # (Products have texture or edges; smooth areas inside a product come back with the hole fill below.)
    gray = cv2.cvtColor(a.astype(np.uint8), cv2.COLOR_RGB2GRAY).astype(np.float32)
    r = max(5, min(h, w) // 120) | 1
    mean = cv2.blur(gray, (r, r))
    std = np.sqrt(np.maximum(cv2.blur(gray * gray, (r, r)) - mean * mean, 0))
    fg &= ~((std < 7) & (gray > 110) & (sat < 30))
    fg = fg.astype(np.uint8)
    k = max(3, min(h, w) // 200) | 1
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((k * 3, k * 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, 8)
    keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 0.002 * fg.size]
    if not keep:
        raise ValueError("no product found (is the background plain?)")
    # Keep the main product and any pieces of similar size (multi-piece shots); drop small leftovers
    # of paper edges and shadows: small AND (touching the photo edge, tiny, or a thin strip).
    big = max(stats[i, cv2.CC_STAT_AREA] for i in keep)

    def leftover(i):
        x, y, cw, ch, area = stats[i]
        edge = x == 0 or y == 0 or x + cw >= w or y + ch >= h
        thin = min(cw, ch) < 0.03 * min(h, w) or area < 0.25 * cw * ch
        return area < 0.25 * big and (edge or thin or area < 0.04 * big)
    keep = [i for i in keep if not leftover(i)]
    mask = np.isin(lab, keep).astype(np.uint8)
    # fill holes (bright chrome highlights inside the product)
    holes = mask.copy()
    ff = np.zeros((h + 2, w + 2), np.uint8)
    cv2.floodFill(holes, ff, (0, 0), 1)
    mask = (mask | (1 - holes)).astype(bool)
    ys, xs = np.nonzero(mask)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    # Everything outside the (slightly grown) product mask becomes white, with a soft edge.
    grown = cv2.dilate(mask.astype(np.uint8), np.ones((k * 2 + 1, k * 2 + 1), np.uint8)).astype(np.float32)
    soft = cv2.GaussianBlur(grown, (0, 0), k / 2 + 0.5)[..., None]
    a = a * soft + 255 * (1 - soft)
    crop = Image.fromarray(a.astype(np.uint8)).crop((x0, y0, x1, y1))
    side = int(max(x1 - x0, y1 - y0) / (1 - 2 * PAD))
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(crop, ((side - (x1 - x0)) // 2, (side - (y1 - y0)) // 2))
    return canvas


def export(sq, slug, out_dir):
    big = sq.resize((OUT, OUT), Image.LANCZOS)
    big.save(os.path.join(out_dir, f"{slug}.webp"), "WEBP", quality=Q, method=6)
    big.save(os.path.join(out_dir, f"{slug}.jpg"), "JPEG", quality=Q, optimize=True, progressive=True)
    sq.resize((SMALL, SMALL), Image.LANCZOS).save(os.path.join(out_dir, f"{slug}-{SMALL}.webp"), "WEBP", quality=Q, method=6)
    return big


def sharpness(img):
    """Sharpness of the product area of an 800 px image, largely independent of what is in the photo:
    energy of fine detail (sigma ~1 px) relative to medium detail (sigma 1-3 px), x100. A blurry or upscaled
    photo has little fine detail compared with its medium detail; a sharp one has plenty."""
    a = np.asarray(img.convert("RGB").resize((OUT, OUT), Image.LANCZOS))
    gray = cv2.cvtColor(a, cv2.COLOR_RGB2GRAY).astype(np.float64)
    fg = cv2.dilate((a.min(axis=2) < 235).astype(np.uint8), np.ones((15, 15), np.uint8)) > 0
    if fg.sum() < 1000:
        fg = np.ones_like(fg)
    b1, b3 = cv2.GaussianBlur(gray, (0, 0), 1.0), cv2.GaussianBlur(gray, (0, 0), 3.0)
    fine, mid = (gray - b1)[fg], (b1 - b3)[fg]
    return float(100 * (fine ** 2).mean() / max((mid ** 2).mean(), 1e-6))


def thumb(img, size=240):
    t = img.copy()
    t.thumbnail((size, size), Image.LANCZOS)
    c = Image.new("RGB", (size, size), (238, 234, 226))
    c.paste(t, ((size - t.width) // 2, (size - t.height) // 2))
    return c


def contact_sheet(rows, path):
    """rows: (label, input, current site photo or None, new photo). Columns: input | before | after."""
    size, pad, head = 240, 16, 28
    W = pad + 3 * (size + pad)
    H = pad + 30 + len(rows) * (size + head + pad)
    sheet = Image.new("RGB", (W, H), (255, 255, 255))
    d = ImageDraw.Draw(sheet)
    try:
        font = ImageFont.truetype("arial.ttf", 15)
    except OSError:
        font = ImageFont.load_default()
    for i, t in enumerate(("Input photo", "Before (current site)", "After (new)")):
        d.text((pad + i * (size + pad), pad), t, fill=(20, 18, 15), font=font)
    y = pad + 30
    for label, src, before, after in rows:
        d.text((pad, y), label, fill=(122, 90, 40), font=font)
        for i, im in enumerate((src, before, after)):
            x = pad + i * (size + pad)
            if im is None:
                d.rectangle((x, y + head, x + size, y + head + size), outline=(200, 200, 200))
                d.text((x + 70, y + head + size // 2), "(none)", fill=(150, 150, 150), font=font)
            else:
                sheet.paste(thumb(im, size), (x, y + head))
        y += size + head + pad
    sheet.save(path, "JPEG", quality=85)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--src", default=SRC)
    ap.add_argument("--out", default=OUT_DIR, help="output folder (default img/products)")
    ap.add_argument("--dry-run", action="store_true")
    ap.add_argument("--no-build", action="store_true")
    ap.add_argument("--strip-prefix", default="", help='remove this prefix from file names before matching, e.g. "kk-"')
    ap.add_argument("--skip", default="", help="comma-separated slugs to leave out, e.g. industrial-staples")
    ap.add_argument("--keep-sharper", action="store_true",
                    help="replace a product photo only if the new one is sharper than the current one")
    args = ap.parse_args()
    names = load_products()
    skip = set(filter(None, args.skip.split(",")))
    files = sorted(f for f in os.listdir(args.src) if os.path.splitext(f)[1].lower() in EXTS and not f.startswith("_"))
    if not files:
        print(f"No photos in {args.src}. See photos-new/README.md for the file names.")
        return
    jobs, unmatched, seen = [], [], {}
    for f in files:
        stem = os.path.splitext(f)[0]
        if args.strip_prefix and stem.lower().startswith(args.strip_prefix.lower()):
            stem = stem[len(args.strip_prefix):]
        slug = match(stem, names)
        if slug in skip:
            print(f"SKIP  {f}: {slug} (--skip)")
        elif not slug:
            unmatched.append(f)
        elif slug in seen:
            print(f"SKIP  {f}: {slug} already taken by {seen[slug]}")
        else:
            seen[slug] = f
            jobs.append((f, slug))
    for f, slug in jobs:
        print(f"{'MATCH' if args.dry_run else 'DO   '} {f:40} -> {slug}")
    for f in unmatched:
        print(f"??    {f:40} -> no product matches; rename it to one of the names in photos-new/README.md")
    if args.dry_run or not jobs:
        return

    os.makedirs(args.out, exist_ok=True)
    rows = []
    for f, slug in jobs:
        src = load(os.path.join(args.src, f))
        old = os.path.join(OUT_DIR, f"{slug}.jpg")
        before = load(old) if os.path.exists(old) else None
        try:
            sq = clean(src)
        except ValueError as e:
            print(f"FAIL  {f}: {e}")
            continue
        new = sq.resize((OUT, OUT), Image.LANCZOS)
        verdict = ""
        if args.keep_sharper and before is not None:
            s_new, s_old = sharpness(new), sharpness(before)
            keep_new = s_new > s_old
            verdict = f"  –  sharpness new {s_new:.0f} vs current {s_old:.0f}: KEEP {'NEW' if keep_new else 'CURRENT'}"
            print(f"{slug:40} new {s_new:8.0f}  current {s_old:8.0f}  -> {'new' if keep_new else 'current'}")
            if not keep_new:
                rows.append((f"{names[slug]}{verdict}", src, before, new))
                continue
        export(sq, slug, args.out)
        rows.append((f"{names[slug]}{verdict}", src, before, new))
    sheet = os.path.join(args.src, "_contact-sheet.jpg")
    contact_sheet(rows, sheet)
    print(f"\n{len(rows)} photo(s) processed into {args.out}\nContact sheet: {sheet}")
    if not args.no_build:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_products.py")], check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
