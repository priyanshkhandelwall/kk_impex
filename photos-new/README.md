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
| `hanger-bolts-stud.jpg` | Hanger Bolts / Stud | Bolts & Keys |
| `jcb-pan-head-allen-bolt.jpg` | JCB / Pan Head Allen Bolt | Bolts & Keys |
| `button-head-allen-bolts.jpg` | Button Head Allen Bolts | Bolts & Keys |
| `allen-bolts.jpg` | Allen Bolts | Bolts & Keys |
| `csk-allen-bolts.jpg` | CSK Allen Bolts | Bolts & Keys |
| `allen-key.jpg` | Allen Key | Bolts & Keys |
| `iron-d-nut.jpg` | Iron D Nut | D Nuts & Tee Nuts |
| `zinc-alloy-d-nut.jpg` | Zinc Alloy D-Nut | D Nuts & Tee Nuts |
| `d-nut-without-collar.jpg` | D Nut Without Collar | D Nuts & Tee Nuts |
| `tee-nuts.jpg` | Tee Nuts | D Nuts & Tee Nuts |
| `soss-hinge.jpg` | Soss Hinge | Hinges, Catchers & Channels |
| `roller-catcher.jpg` | Roller Catcher | Hinges, Catchers & Channels |
| `push-open-catcher.jpg` | Push Open Catcher | Hinges, Catchers & Channels |
| `under-mount-channel-quadro-channel.jpg` | Under Mount Channel / Quadro Channel | Hinges, Catchers & Channels |
| `telescopic-channels.jpg` | Telescopic Channels | Hinges, Catchers & Channels |
| `hidden-shelf-support.jpg` | Hidden Shelf Support | Hinges, Catchers & Channels |
| `t-series-16-gauge-brad-nails.jpg` | T Series / 16 Gauge Brad Nails | Nails, Pins & Tools |
| `f-nails-brad-nails-18-gauge.jpg` | F Nails / Brad Nails 18 Gauge | Nails, Pins & Tools |
| `80-series-staple-pins.jpg` | 80 Series Staple Pins | Nails, Pins & Tools |
| `100-series-u-pins.jpg` | 100 Series U Pins | Nails, Pins & Tools |
| `nailer.jpg` | Nailer | Nails, Pins & Tools |
| `screw-driver-bits.jpg` | Screw Driver Bits | Nails, Pins & Tools |
| `wooden-dowels.jpg` | Wooden Dowels | Wood Fittings |
| `industrial-staples.jpg` (optional) | Industrial Staples | No product page yet; image is exported for later use |
