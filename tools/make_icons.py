"""One-off: favicon.svg/.png, apple-touch-icon.png, img/icon-512.png and img/og-image.jpg (run from repo root).
Text-only mark ("KK" in gold on dark) – no graphic logo."""
from PIL import Image, ImageDraw, ImageFilter, ImageFont

INK, GOLD, GOLD_L = (20, 18, 15), (176, 138, 78), (216, 182, 122)
BOLD = "C:/Windows/Fonts/arialbd.ttf"
REG = "C:/Windows/Fonts/arial.ttf"

SVG = ('<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 64 64">'
       '<rect width="64" height="64" rx="14" fill="#14120F"/>'
       '<text x="32" y="43" text-anchor="middle" font-family="Arial, Helvetica, sans-serif" font-weight="700" '
       'font-size="30" letter-spacing="-1" fill="#D8B67A">KK</text></svg>\n')


def icon(size, radius=0.22):
    s = 4  # supersample
    W = size * s
    im = Image.new("RGBA", (W, W), (0, 0, 0, 0))
    d = ImageDraw.Draw(im)
    d.rounded_rectangle((0, 0, W - 1, W - 1), radius=int(W * radius), fill=INK)
    font = ImageFont.truetype(BOLD, int(W * 0.47))
    d.text((W / 2, W / 2 + W * 0.02), "KK", font=font, fill=GOLD_L, anchor="mm")
    return im.resize((size, size), Image.LANCZOS)


open("favicon.svg", "w", encoding="utf-8").write(SVG)
icon(48).save("favicon.png")
icon(180, radius=0).convert("RGB").save("apple-touch-icon.png")   # iOS rounds the corners itself
icon(512).save("img/icon-512.png")

# Open Graph image 1200x630: wordmark + product photo, no graphic logo
og = Image.new("RGB", (1200, 630), INK)
d = ImageDraw.Draw(og)
for x in range(0, 1200, 60):
    d.line((x, 0, x, 630), fill=(34, 30, 24))
for y in range(0, 630, 60):
    d.line((0, y, 1200, y), fill=(34, 30, 24))
glow = Image.new("L", (1200, 630), 0)
ImageDraw.Draw(glow).ellipse((380, 120, 1300, 760), fill=110)
glow = glow.filter(ImageFilter.GaussianBlur(120))
og = Image.composite(Image.new("RGB", og.size, GOLD), og, glow)
d = ImageDraw.Draw(og)
d.text((64, 70), "K. K. IMPEX", font=ImageFont.truetype(BOLD, 92), fill=(255, 255, 255))
d.rectangle((66, 185, 186, 189), fill=GOLD)
d.text((64, 212), "Furniture fasteners & fittings wholesaler", font=ImageFont.truetype(REG, 30), fill=GOLD_L)
d.text((64, 252), "Jaipur, Rajasthan · Since 2008", font=ImageFont.truetype(REG, 30), fill=(217, 209, 196))
d.text((64, 560), "+91 98294 33384", font=ImageFont.truetype(BOLD, 24), fill=(255, 255, 255))
hero = Image.open("img/hero.jpg").convert("RGB")
w = 600
hero = hero.resize((w, int(w * hero.height / hero.width)), Image.LANCZOS)
plate = Image.new("RGB", (hero.width + 20, hero.height + 20), (255, 255, 255))
plate.paste(hero, (10, 10))
mask = Image.new("L", plate.size, 0)
ImageDraw.Draw(mask).rounded_rectangle((0, 0, plate.width - 1, plate.height - 1), radius=22, fill=255)
og.paste(plate, (1200 - plate.width - 50, 630 - plate.height - 32), mask)
og.save("img/og-image.jpg", "JPEG", quality=84, optimize=True)
