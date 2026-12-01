"""Crop product photos + hero from KK_Impex_Catalogue.pdf, upscale 4x with Real-ESRGAN, export WebP/JPG.

Usage (from repo root; needs pymupdf, pillow, numpy, opencv-python-headless):
    python tools/crop_images.py --esrgan "C:/path/to/realesrgan-ncnn-vulkan.exe" [--plain slug1,slug2]
--esrgan   Real-ESRGAN ncnn-vulkan binary (free: github.com/xinntao/Real-ESRGAN/releases). Omit to skip upscaling.
--plain    products to export WITHOUT the AI upscale (plain Lanczos), e.g. if ESRGAN altered them.
Outputs img/products/<slug>.webp|.jpg (800x800) + <slug>-400.webp (small screens), img/hero.webp|.jpg (1600 wide).
"""
import argparse, io, os, shutil, subprocess, tempfile
import cv2
import numpy as np
import pymupdf
from PIL import Image

PAGES = {
    2: ["dry-wall-screws", "hanger-bolts-stud", "jcb-pan-head-allen-bolt",
        "hidden-shelf-support", "iron-d-nut", "roller-catcher",
        "soss-hinge", "screw-driver-bits", "tee-nuts"],
    3: ["t-series-16-gauge-brad-nails", "allen-key", "80-series-staple-pins",
        "100-series-u-pins", "button-head-allen-bolts", "allen-bolts",
        "csk-allen-bolts", "chip-board-screws", "f-nails-brad-nails-18-gauge"],
    4: ["screws", "truss-head-screws", "under-mount-channel-quadro-channel",
        "wooden-dowels", "zinc-alloy-d-nut", "push-open-catcher",
        "nailer", "d-nut-without-collar", "telescopic-channels"],
}
# Frame boxes on the 1131x1600 embedded page image: left/top frame line -> right/bottom frame line.
COLS = [(82, 370), (417, 705), (750, 1038)]
ROWS = [(169, 452), (607, 890), (1046, 1328)]
LINE = 3        # thin left/top frame line
R_TL, R_BR = 66, 50   # radii of the rounded top-left / bottom-right frame corners (frame coordinates)
ARC_MARGIN = 6        # also cover the anti-aliased arc line just inside the radius
EDGE = 4              # border band (frame line / photo seam) rebuilt from neighbouring pixels
HERO_BOX = (90, 735, 1090, 1190)   # page 1 group photo, products only
OUT = 800
FLAT = {"screws", "soss-hinge", "hidden-shelf-support"}   # grey/blue gradient backgrounds -> flat-field correction
# Real-ESRGAN altered these (smoothed flutes / invented glossy surfaces) – exported without the AI upscale.
NO_AI = {"80-series-staple-pins", "100-series-u-pins", "wooden-dowels",
         "t-series-16-gauge-brad-nails", "f-nails-brad-nails-18-gauge", "screws"}
PAD = 0.07      # even white padding around the product, fraction of the square side


def page_images(path):
    doc = pymupdf.open(path)
    pages = {}
    for n in (1, 2, 3, 4):
        imgs = doc[n - 1].get_images(full=True)
        assert len(imgs) == 1, f"page {n}: expected one embedded image"
        # Embedded image as stored in the PDF (native resolution, no re-rendering)
        pages[n] = Image.open(io.BytesIO(doc.extract_image(imgs[0][0])["image"])).convert("RGB")
    return pages


def interior(page, i):
    """Photo inside the frame; corners outside the rounded frame and the frame line itself set to white."""
    (x0, x1), (y0, y1) = COLS[i % 3], ROWS[i // 3]
    fw, fh = x1 - x0, y1 - y0
    a = np.asarray(page.crop((x0 + LINE, y0 + LINE, x1 - 1, y1 - 1))).copy()
    h, w = a.shape[:2]
    yy, xx = np.mgrid[0:h, 0:w]
    fx, fy = xx + LINE, yy + LINE          # frame coordinates
    m = ARC_MARGIN
    tl = (fx < R_TL) & (fy < R_TL) & ((fx - R_TL) ** 2 + (fy - R_TL) ** 2 > (R_TL - m) ** 2)
    cx, cy = fw - R_BR, fh - R_BR
    br = (fx > cx) & (fy > cy) & ((fx - cx) ** 2 + (fy - cy) ** 2 > (R_BR - m) ** 2)
    edge = (xx < EDGE) | (yy < EDGE) | (xx >= w - EDGE) | (yy >= h - EDGE)
    # Brown frame/shadow pixels left in the two rounded-corner zones (the bottom-right shadow arc is thick).
    rgb = a.astype(int)
    brown = (rgb[..., 0] - rgb[..., 2] > 30) & (rgb.min(2) < 235)
    # only the arc band itself (not product pixels further inside the corner)
    zones = ((fx < R_TL) & (fy < R_TL) & (np.hypot(fx - R_TL, fy - R_TL) > R_TL - 14)) | \
            ((fx > cx) & (fy > cy) & (np.hypot(fx - cx, fy - cy) > R_BR - 20))
    brown = cv2.dilate((brown & zones).astype(np.uint8), np.ones((5, 5), np.uint8)) > 0
    # Fill the corners and the border seam from the surrounding photo, so no frame/seam lines remain.
    mask = (tl | br | edge | brown).astype(np.uint8) * 255
    return Image.fromarray(cv2.inpaint(a, mask, 5, cv2.INPAINT_TELEA))


def border_level(a):
    b = 8 * (a.shape[0] // 280)
    ring = np.concatenate([a[b:2 * b].reshape(-1, 3), a[-2 * b:-b].reshape(-1, 3),
                           a[:, b:2 * b].reshape(-1, 3), a[:, -2 * b:-b].reshape(-1, 3)])
    return np.percentile(ring, 70, axis=0)


def whiten_background(img, flat=False):
    """Make the background pure white without erasing any part of the product.
    Default: gentle per-channel level lift (photo background level -> 255).
    flat=True (grey/blue gradient backgrounds): flat-field correction – divide by a large-scale estimate of the
    background brightness, so the gradient becomes white while the product keeps its relative shading.
    Finally, background-coloured pixels are feathered to exact white so no box edge shows on the white canvas."""
    a = np.asarray(img).astype(np.float32)
    if flat:
        k = a.shape[1] // 3 | 1
        est = cv2.dilate(a, cv2.getStructuringElement(cv2.MORPH_ELLIPSE, (k, k)))
        est = cv2.GaussianBlur(est, (0, 0), k / 3)
        out = a / np.maximum(est, 1) * 255
        # roll very light, unsaturated greys (left-over soft shadow / gradient) off to white
        lum, sat = out.min(axis=2), out.max(axis=2) - out.min(axis=2)
        t = np.clip((lum - 222) / 14, 0, 1) * (sat < 16)
        out = out * (1 - t[..., None]) + 255 * t[..., None]
    else:
        out = a * (255.0 / border_level(a.astype(np.uint8)))
    out = out.clip(0, 255)
    diff = 255 - out.min(axis=2)
    sat = out.max(axis=2) - out.min(axis=2)
    bg = (diff < 12) & (sat < 12)
    soft = cv2.GaussianBlur(bg.astype(np.float32), (0, 0), 1.5)
    out = out * (1 - soft[..., None]) + 255 * soft[..., None]
    return Image.fromarray(out.astype(np.uint8)), bg


def frame_square(img, bg):
    """Square white canvas with the product centred and even padding."""
    fg = ~bg
    fg = cv2.morphologyEx(fg.astype(np.uint8), cv2.MORPH_OPEN, np.ones((9, 9), np.uint8)) > 0
    # ignore specks: keep only components of a meaningful size
    n, lab, stats, _ = cv2.connectedComponentsWithStats(fg.astype(np.uint8), 8)
    keep = [i for i in range(1, n) if stats[i, cv2.CC_STAT_AREA] >= 0.0015 * fg.size]
    fg = np.isin(lab, keep)
    ys, xs = np.nonzero(fg)
    x0, x1, y0, y1 = xs.min(), xs.max() + 1, ys.min(), ys.max() + 1
    side = int(max(x1 - x0, y1 - y0) / (1 - 2 * PAD))
    canvas = Image.new("RGB", (side, side), (255, 255, 255))
    canvas.paste(img.crop((x0, y0, x1, y1)), ((side - (x1 - x0)) // 2, (side - (y1 - y0)) // 2))
    return canvas


def load(path):
    with Image.open(path) as f:
        return f.convert("RGB")


def esrgan(binary, src_dir, dst_dir):
    model_dir = os.path.join(os.path.dirname(binary), "models")
    subprocess.run([binary, "-i", src_dir, "-o", dst_dir, "-n", "realesrgan-x4plus", "-s", "4",
                    "-m", model_dir, "-f", "png"], check=True, capture_output=True)


def save(img, stem, size, q=82, small=None):
    im = img.resize(size, Image.LANCZOS) if img.size != size else img
    im.save(f"img/{stem}.webp", "WEBP", quality=q, method=6)
    im.save(f"img/{stem}.jpg", "JPEG", quality=q, optimize=True, progressive=True)
    if small:
        img.resize(small, Image.LANCZOS).save(f"img/{stem}-{small[0]}.webp", "WEBP", quality=q, method=6)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--esrgan")
    ap.add_argument("--plain", default="")
    ap.add_argument("--debug-dir")
    ap.add_argument("--ignore-no-ai", action="store_true", help="debug: upscale the NO_AI products too (for comparison)")
    args = ap.parse_args()
    plain = set(filter(None, args.plain.split(","))) | (set() if args.ignore_no_ai else NO_AI)
    pages = page_images("assets/KK_Impex_Catalogue.pdf")

    tmp = tempfile.mkdtemp()
    src, up = os.path.join(tmp, "src"), os.path.join(tmp, "up")
    os.makedirs(src); os.makedirs(up)
    for n, slugs in PAGES.items():
        for i, slug in enumerate(slugs):
            interior(pages[n], i).save(os.path.join(src, f"{slug}.png"))
    pages[1].crop(HERO_BOX).save(os.path.join(src, "hero.png"))
    if args.esrgan:
        esrgan(args.esrgan, src, up)

    for slugs in PAGES.values():
        for slug in slugs:
            base = load(os.path.join(src, f"{slug}.png"))
            use_ai = args.esrgan and slug not in plain
            big = load(os.path.join(up, f"{slug}.png")) if use_ai \
                else base.resize((base.width * 4, base.height * 4), Image.LANCZOS)
            clean, bg = whiten_background(big, slug in FLAT)
            sq = frame_square(clean, bg)
            save(sq, f"products/{slug}", (OUT, OUT), small=(400, 400))
            if args.debug_dir:
                sq.resize((OUT, OUT), Image.LANCZOS).save(os.path.join(args.debug_dir, f"{slug}{'' if use_ai else '-plain'}.png"))
    hero = load(os.path.join(up if args.esrgan else src, "hero.png"))
    save(hero, "hero", (1600, round(1600 * hero.height / hero.width)), q=80)
    shutil.rmtree(tmp, ignore_errors=True)
    # (og-image.jpg and icons are made by tools/make_icons.py)


if __name__ == "__main__":
    main()
