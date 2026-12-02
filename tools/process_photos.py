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


def clean(img):
    """Auto-trim and whiten the background; returns the product on a white square canvas."""
    # Work at a sensible size: big phone photos are reduced so the long side is at most 2400 px.
    if max(img.size) > 2400:
        img.thumbnail((2400, 2400), Image.LANCZOS)
    a = np.asarray(img).astype(np.float32)
    h, w = a.shape[:2]
    b = max(4, min(h, w) // 50)
    ring = np.concatenate([a[:b].reshape(-1, 3), a[-b:].reshape(-1, 3), a[:, :b].reshape(-1, 3), a[:, -b:].reshape(-1, 3)])
    bg = np.median(ring, axis=0)
    if bg.min() > 150:
        # Light backdrop: lift it to pure white (per channel), keeping the product's own shading.
        a = np.clip(a * (255.0 / np.maximum(bg, 1)), 0, 255)
        diff = 255 - a.min(axis=2)
    else:
        # Dark or coloured backdrop: separate the product by its distance from the backdrop colour.
        diff = np.abs(a - bg).max(axis=2)
    fg = (diff > 22).astype(np.uint8)
    k = max(3, min(h, w) // 200) | 1
    fg = cv2.morphologyEx(fg, cv2.MORPH_OPEN, np.ones((k, k), np.uint8))
    fg = cv2.morphologyEx(fg, cv2.MORPH_CLOSE, np.ones((k * 3, k * 3), np.uint8))
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg, 8)
    keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 0.002 * fg.size]
    if not keep:
        raise ValueError("no product found (is the background plain?)")
    mask = np.isin(lab, keep)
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
    args = ap.parse_args()
    names = load_products()
    files = sorted(f for f in os.listdir(args.src) if os.path.splitext(f)[1].lower() in EXTS and not f.startswith("_"))
    if not files:
        print(f"No photos in {args.src}. See photos-new/README.md for the file names.")
        return
    jobs, unmatched, seen = [], [], {}
    for f in files:
        slug = match(os.path.splitext(f)[0], names)
        if not slug:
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
            after = export(clean(src), slug, args.out)
        except ValueError as e:
            print(f"FAIL  {f}: {e}")
            continue
        rows.append((f"{names[slug]}  ({f})", src, before, after))
    sheet = os.path.join(args.src, "_contact-sheet.jpg")
    contact_sheet(rows, sheet)
    print(f"\n{len(rows)} photo(s) exported to {args.out}\nContact sheet: {sheet}")
    if not args.no_build:
        subprocess.run([sys.executable, os.path.join(ROOT, "tools", "build_products.py")], check=True, cwd=ROOT)


if __name__ == "__main__":
    main()
