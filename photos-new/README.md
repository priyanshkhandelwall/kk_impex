# New product photos

Drop new HD product photos in this folder, then run (from the repo root):

```bash
python tools/process_photos.py --dry-run   # check which file matches which product
python tools/process_photos.py             # process, export to img/products/, rebuild the site
```

Useful options: `--strip-prefix kk-` (files named `kk-<name>.jpeg`), `--skip nailer,industrial-staples`
(leave some out), `--keep-sharper` (replace a photo only if the new one is sharper than the current one;
the scores are printed and shown on the contact sheet).

For each photo the script trims the edges, puts the product on a clean white square with even padding,
exports `img/products/<name>.webp` and `.jpg` (800 px) plus `<name>-400.webp` (400 px), writes a before/after
contact sheet to `photos-new/_contact-sheet.jpg`, and rebuilds the site. Check the contact sheet, then commit.

**Photo tips:** one product per photo, on a plain light background (white or light grey), in good even light,
filling most of the frame. Any common format works (`.jpg`, `.jpeg`, `.png`, `.webp`).

**File names:** use the exact names below. Loose names also work: `Soss Hinge.jpeg`, `soss_hinge.png` or
`Soss Hinge (1).jpg` all match `soss-hinge`. Files the script cannot match are listed, not processed.
Raw photos in this folder are not committed to git (see `.gitignore` here); only the exported images are.

| File name | Product | Group |
|---|---|---|
| `dry-wall-screws.jpg` | Dry Wall Screws | Screws |
| `chip-board-screws.jpg` | Chip Board Screws | Screws |
| `truss-head-screws.jpg` | Truss Head Screws | Screws |
| `screws.jpg` | Screws | Screws |
| `confirmat-screw.jpg` | Confirmat Screw | Screws |
| `minifix-cam-screw-set.jpg` | Minifix Cam and Screw Set | Screws |
| `hanger-bolts-stud.jpg` | Hanger Bolts / Stud | Bolts & Keys |
| `jcb-pan-head-allen-bolt.jpg` | JCB / Pan Head Allen Bolt | Bolts & Keys |
| `button-head-allen-bolts.jpg` | Button Head Allen Bolts | Bolts & Keys |
| `allen-bolts.jpg` | Allen Bolts | Bolts & Keys |
| `csk-allen-bolts.jpg` | CSK Allen Bolts | Bolts & Keys |
| `allen-key.jpg` | Allen Key | Bolts & Keys |
| `double-open-end-spanner.jpg` | Double Open End Spanner | Bolts & Keys |
| `full-thread-stud-pin.jpg` | Full Thread Stud Pin | Bolts & Keys |
| `iron-d-nut.jpg` | Iron D Nut | D Nuts & Tee Nuts |
| `zinc-alloy-d-nut.jpg` | Zinc Alloy D-Nut | D Nuts & Tee Nuts |
| `d-nut-without-collar.jpg` | D Nut Without Collar | D Nuts & Tee Nuts |
| `tee-nuts.jpg` | Tee Nuts | D Nuts & Tee Nuts |
| `furniture-barrel-nut.jpg` | Furniture Barrel Nut | D Nuts & Tee Nuts |
| `rivet-nut.jpg` | Rivet Nut | D Nuts & Tee Nuts |
| `jcb-female-nut.jpg` | JCB Female Nut | D Nuts & Tee Nuts |
| `male-female-jointing-nut.jpg` | Male Female Jointing Nut | D Nuts & Tee Nuts |
| `three-hole-tee-nut.jpg` | Three Hole Tee Nut | D Nuts & Tee Nuts |
| `soss-hinge.jpg` | Soss Hinge | Hinges, Catchers & Channels |
| `roller-catcher.jpg` | Roller Catcher | Hinges, Catchers & Channels |
| `push-open-catcher.jpg` | Push Open Catcher | Hinges, Catchers & Channels |
| `under-mount-channel-quadro-channel.jpg` | Under Mount Channel / Quadro Channel | Hinges, Catchers & Channels |
| `telescopic-channels.jpg` | Telescopic Channels | Hinges, Catchers & Channels |
| `hidden-shelf-support.jpg` | Hidden Shelf Support | Hinges, Catchers & Channels |
| `iron-cross-hinge.jpg` | Iron Cross Hinge | Hinges, Catchers & Channels |
| `toggle-latch.jpg` | Toggle Latch | Hinges, Catchers & Channels |
| `t-series-16-gauge-brad-nails.jpg` | T Series / 16 Gauge Brad Nails | Nails, Pins & Tools |
| `f-nails-brad-nails-18-gauge.jpg` | F Nails / Brad Nails 18 Gauge | Nails, Pins & Tools |
| `80-series-staple-pins.jpg` | 80 Series Staple Pins | Nails, Pins & Tools |
| `100-series-u-pins.jpg` | 100 Series U Pins | Nails, Pins & Tools |
| `screw-driver-bits.jpg` | Screw Driver Bits | Nails, Pins & Tools |
| `1013-staple-pins.jpg` | 1013 Staple Pins | Nails, Pins & Tools |
| `2308-staple-pins.jpg` | 2308 Staple Pins | Nails, Pins & Tools |
| `wooden-dowels.jpg` | Wooden Dowels | Wood Fittings |
| `nailer.jpg` | Nailer | Pneumatic Tools & Spares |
| `mars-t50-brad-nailer.jpg` | Mars T50 Pneumatic Brad Nailer | Pneumatic Tools & Spares |
| `n851-pneumatic-nailer.jpg` | N851 Pneumatic Nailer | Pneumatic Tools & Spares |
| `mars-f30t-brad-nailer.jpg` | Mars F30T Brad Nailer | Pneumatic Tools & Spares |
| `mars-f50-brad-nailer.jpg` | Mars F50 Brad Nailer | Pneumatic Tools & Spares |
| `meite-v1015b-v-nailer.jpg` | Meite V1015B V Nailer | Pneumatic Tools & Spares |
| `automatic-sofa-pin-nailer.jpg` | Automatic Sofa Decorative Pin Nailer | Pneumatic Tools & Spares |
| `meite-sofa-deco-nailer.jpg` | Meite Sofa Deco Nailer with Pad | Pneumatic Tools & Spares |
| `8016-pneumatic-stapler.jpg` | 8016 Pneumatic Stapler | Pneumatic Tools & Spares |
| `meite-hm515-manual-tacker.jpg` | Meite HM515 Manual Tacker | Pneumatic Tools & Spares |
| `pneumatic-nailer-spare-parts.jpg` | Pneumatic Nailer Spare Parts | Pneumatic Tools & Spares |
| `hydraulic-bed-lift.jpg` | Hydraulic Bed Lift Mechanism | Bed Fittings |
| `industrial-staples.jpg` (optional) | Industrial Staples | No product page yet; image is exported for later use |
