"""
Run this once to generate placeholder template PNGs and sample product images
for testing. Replace them with your real assets when ready.

Usage:
    python tools/create_test_assets.py
"""
import sys
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import math

ROOT = Path(__file__).parent.parent
TEMPLATES_DIR = ROOT / "assets" / "templates"
PRODUCTS_DIR = ROOT / "assets" / "products"


def _get_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    candidates_bold = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
        "C:/Windows/Fonts/arialbd.ttf",
    ]
    candidates_reg = [
        "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
        "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
        "C:/Windows/Fonts/arial.ttf",
    ]
    for p in (candidates_bold if bold else candidates_reg):
        if Path(p).exists():
            return ImageFont.truetype(p, size)
    return ImageFont.load_default()


# ---------------------------------------------------------------------------
# Template builder
# ---------------------------------------------------------------------------

def make_template(name: str, size: tuple[int, int] = (1080, 1350),
                  header_h: int = 165, footer_h: int = 165,
                  pork_banner: bool = False,
                  special_offers: bool = False) -> None:
    w, h = size
    img = Image.new("RGBA", size, (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)

    GREEN = "#2E7D32"
    YELLOW = "#FDD835"
    WHITE = (255, 255, 255, 255)

    # ---- Header ----
    draw.rectangle([0, 0, w, header_h], fill=GREEN)

    if special_offers:
        # Yellow box logo top-left
        draw.rectangle([20, 10, 160, 155], fill=GREEN, outline=YELLOW, width=3)
        draw.text((30, 25), "KSK", font=_get_font(36, True), fill=WHITE)
        draw.text((30, 65), "FRESH", font=_get_font(30, True), fill=WHITE)
        draw.text((30, 100), "MARKET", font=_get_font(26, True), fill=WHITE)
        # SPECIAL OFFERS banner center
        draw.rectangle([170, 20, w - 20, 140], fill="#8B0000")
        draw.text((190, 35), "★ SPECIAL ★", font=_get_font(48, True), fill=YELLOW)
        draw.text((190, 90), "★ OFFERS ★", font=_get_font(44, True), fill=YELLOW)
    else:
        # Logo box centered
        box_w, box_h = 200, 130
        bx = (w - box_w) // 2
        by = (header_h - box_h) // 2
        draw.rectangle([bx, by, bx + box_w, by + box_h], fill=GREEN, outline=YELLOW, width=3)
        draw.text((bx + 30, by + 10), "KSK", font=_get_font(44, True), fill=WHITE)
        draw.text((bx + 10, by + 55), "FRESH", font=_get_font(36, True), fill=WHITE)
        draw.text((bx + 20, by + 92), "MARKET", font=_get_font(28, True), fill=WHITE)

    if pork_banner:
        # "THIS ITEM CONTAINS PORK" top-left badge
        draw.rectangle([0, 0, 220, 55], fill="white")
        draw.text((10, 8), "THIS ITEM", font=_get_font(18, True), fill="black")
        draw.text((10, 28), "CONTAINS PORK", font=_get_font(16, True), fill="green")

    # ---- Body (white, grid lines for reference) ----
    body_top = header_h
    body_bottom = h - footer_h
    draw.rectangle([0, body_top, w, body_bottom], fill="white")

    # Light grey grid lines (visual reference — not in final poster)
    guide_color = (230, 230, 230, 255)
    for col in range(1, 4):
        x = col * (w // 4)
        draw.line([(x, body_top), (x, body_bottom)], fill=guide_color, width=1)
    for row in range(1, 5):
        y = body_top + row * ((body_bottom - body_top) // 4)
        draw.line([(0, y), (w, y)], fill=guide_color, width=1)

    # ---- Footer ----
    draw.rectangle([0, h - footer_h, w, h], fill=GREEN)
    f_font = _get_font(26, True)
    f_sm = _get_font(20, False)

    # Left block
    draw.text((30, h - footer_h + 20), "KSK Fresh Market", font=f_font, fill=WHITE)
    draw.text((30, h - footer_h + 52), "Wholesale and Retail", font=f_sm, fill=WHITE)
    draw.text((30, h - footer_h + 76), "Kingdom of Bahrain", font=f_sm, fill=WHITE)

    # Centre block (yellow)
    draw.rectangle([(w // 2) - 180, h - footer_h + 12, (w // 2) + 180, h - 12], fill=YELLOW)
    draw.text(((w // 2) - 170, h - footer_h + 18), "Order through WhatsApp", font=_get_font(20, True), fill="black")
    draw.text(((w // 2) - 155, h - footer_h + 44), "+973 3593 5010", font=_get_font(30, True), fill="black")

    # Right block
    draw.text((w - 320, h - footer_h + 20), "Free Delivery", font=f_font, fill=WHITE)
    draw.text((w - 370, h - footer_h + 52), "All over Bahrain", font=f_font, fill=WHITE)
    draw.text((w - 395, h - footer_h + 90), "Orders: 8 AM – 9 PM", font=f_sm, fill=WHITE)

    out = TEMPLATES_DIR / f"{name}.png"
    img.convert("RGB").save(str(out))
    print(f"  [ok] templates/{name}.png")


# ---------------------------------------------------------------------------
# Product image builder
# ---------------------------------------------------------------------------

PRODUCT_SAMPLES = [
    ("chicken_skin",           (255, 220, 190), "Chicken\nSkin"),
    ("fresh_chicken_thighs",   (255, 200, 160), "Chicken\nThighs"),
    ("chicken_gizzards_450g",  (210, 140, 100), "Chicken\nGizzards"),
    ("chicken_feet",           (255, 230, 200), "Chicken\nFeet"),
    ("zeina_frozen_chicken_1kg",(245, 245, 245), "Zeina\nChicken"),
    ("chicken_liver_450g",     (180, 90, 70),   "Chicken\nLiver"),
    ("spam_classic_pork_340g", (210, 130, 60),  "SPAM\nPork"),
    ("maling_lucheon_meat_397g",(200, 110, 80), "MaLing\nMeat"),
    ("argentina_liver_spread", (160, 100, 50),  "Argentina\nSpread"),
    ("pechai",                 (100, 200, 100), "Pechai"),
    ("drumstick_leaves",       (80,  180, 80),  "Drumstick\nLeaves"),
    ("chilli_leaves",          (60,  160, 60),  "Chilli\nLeaves"),
    ("kang_kong",              (70,  190, 90),  "Kang Kong"),
    ("spring_onion",           (130, 210, 130), "Spring\nOnion"),
    ("mint_leaves",            (50,  170, 70),  "Mint\nLeaves"),
    ("pata_feet",              (240, 200, 190), "Pata\nFeet"),
    ("buto_buto_spareribs",    (220, 160, 140), "Spareribs"),
    ("pork_chops",             (230, 180, 160), "Pork\nChops"),
]


def make_product_image(filename: str, bg_rgb: tuple[int, int, int], label: str) -> None:
    """
    400×400 PNG, transparent background, coloured oval in centre, label text.
    This is a placeholder — replace with real product photos.
    """
    size = 400
    img = Image.new("RGBA", (size, size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    # Oval food placeholder
    margin = 30
    r, g, b = bg_rgb
    draw.ellipse([margin, margin, size - margin, size - margin], fill=(r, g, b, 255))

    # Subtle shadow ring
    shadow_col = (max(r - 40, 0), max(g - 40, 0), max(b - 40, 0), 180)
    draw.ellipse([margin + 6, margin + 6, size - margin + 6, size - margin + 6],
                 outline=shadow_col, width=3)

    # Label text centered
    font = _get_font(36, True)
    lines = label.split("\n")
    line_h = 42
    total_h = len(lines) * line_h
    ty = (size - total_h) // 2

    for line in lines:
        bbox = draw.textbbox((0, 0), line, font=font)
        lw = bbox[2] - bbox[0]
        text_color = (20, 20, 20, 255) if max(bg_rgb) > 160 else (255, 255, 255, 255)
        draw.text(((size - lw) // 2, ty), line, font=font, fill=text_color)
        ty += line_h

    out = PRODUCTS_DIR / f"{filename}.png"
    img.save(str(out))
    print(f"  [ok] products/{filename}.png")


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------

def main():
    TEMPLATES_DIR.mkdir(parents=True, exist_ok=True)
    PRODUCTS_DIR.mkdir(parents=True, exist_ok=True)

    print("\n--- Creating template placeholders ---")
    make_template("regular")
    make_template("vegetables")
    make_template("pork", pork_banner=True)
    make_template("special_offers", special_offers=True)

    print("\n--- Creating product image placeholders ---")
    for fname, color, label in PRODUCT_SAMPLES:
        make_product_image(fname, color, label)

    print(f"\nDone. {len(PRODUCT_SAMPLES)} product images + 4 templates created.")
    print("Replace these placeholders with real product photos (400×400 PNG, transparent bg).")
    print("Replace template PNGs with your real KSK templates (1080×1350 PNG).")


if __name__ == "__main__":
    main()
