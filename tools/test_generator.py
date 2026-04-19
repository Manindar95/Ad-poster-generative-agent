"""
Standalone test for the poster generator — no Discord needed.

Usage:
    python tools/test_generator.py

Runs two tests:
  1. Regular template — 5 products
  2. Pork template — 9 products (to verify multi-column layout)

Generated posters are saved to output/ and opened automatically.
"""
import sys
from pathlib import Path

# Allow imports from project root
sys.path.insert(0, str(Path(__file__).parent.parent))

from bot.command_parser import ProductEntry
from generator.poster_generator import generate_poster


def run_test(label: str, template_type: str, entries: list[ProductEntry]) -> None:
    print(f"\n[TEST] {label}")
    print(f"  Template : {template_type}")
    print(f"  Products : {len(entries)}")

    paths = generate_poster(template_type, entries)

    for p in paths:
        print(f"  Output   : {p}")

    # Try to open with default image viewer
    try:
        import subprocess, platform
        for p in paths:
            if platform.system() == "Windows":
                subprocess.Popen(["start", "", str(p)], shell=True)
            elif platform.system() == "Darwin":
                subprocess.Popen(["open", str(p)])
            else:
                subprocess.Popen(["xdg-open", str(p)])
    except Exception:
        pass


if __name__ == "__main__":
    # ------------------------------------------------------------------ #
    # Test 1 — Regular template, 5 products, mix of before/no-before      #
    # ------------------------------------------------------------------ #
    regular_5 = [
        ProductEntry("chicken_skin",          "Chicken Skin",          "",  "chicken_skin.png",          "0.700",  "0.600",  "KG",   "regular"),
        ProductEntry("fresh_chicken_thighs",  "Fresh Chicken Thighs",  "",  "fresh_chicken_thighs.png",  "1.000",  "1.795",  "KG",   "regular"),
        ProductEntry("chicken_gizzards_450g", "Chicken Gizzards 450G", "",  "chicken_gizzards_450g.png", "0.700",  "0.595",  "pack", "regular"),
        ProductEntry("chicken_feet",          "Chicken Feet\npaa ng manok", "", "chicken_feet.png",      "1.450",  "1.300",  "KG",   "regular"),
        ProductEntry("zeina_frozen_chicken_1kg", "Zeina Frozen Chicken 1KG", "", "zeina_frozen_chicken_1kg.png", None, "1.195", "pack", "regular"),
    ]
    run_test("Regular — 5 products", "regular", regular_5)

    # ------------------------------------------------------------------ #
    # Test 2 — Pork template, 9 products (fills 4-col × 3-row grid)       #
    # ------------------------------------------------------------------ #
    pork_9 = [
        ProductEntry("pata_feet",        "PATA - Feet",        "ขาหมู",            "pata_feet.png",        "1.595", "1.495", "KG", "pork"),
        ProductEntry("buto_buto_spareribs", "Buto Buto - Spareribs", "ซี่โครงหมู", "buto_buto_spareribs.png", "2.800", "2.695", "KG", "pork"),
        ProductEntry("tiyan_belly_ukraine", "Tiyan - Belly Ukraine", "หมูสามชั้น",  "pata_feet.png",        "2.800", "2.450", "KG", "pork"),
        ProductEntry("pork_chops",       "Pork Chops",         "หมูสามชั้นก้อน",   "pork_chops.png",       "3.950", "3.650", "KG", "pork"),
        ProductEntry("pata_feet",        "PATA - Feet B",      "ขาหมู",            "pata_feet.png",        None,    "1.495", "KG", "pork"),
        ProductEntry("buto_buto_spareribs", "Spareribs B",     "ซี่โครงหมู",       "buto_buto_spareribs.png", "2.800", "2.595", "KG", "pork"),
        ProductEntry("pork_chops",       "Pork Chops B",       "หมูสามชั้นก้อน",   "pork_chops.png",       "3.950", "3.200", "KG", "pork"),
        ProductEntry("pata_feet",        "Feet Hock",          "ขาหมูตีนเป็ด",     "pata_feet.png",        "2.995", "2.900", "KG", "pork"),
        ProductEntry("buto_buto_spareribs", "Ribs Louis",      "ซี่โครงหมูหลุยส์", "buto_buto_spareribs.png", "3.100", "2.895", "KG", "pork"),
    ]
    run_test("Pork — 9 products (4-col grid)", "pork", pork_9)

    # ------------------------------------------------------------------ #
    # Test 3 — Regular, 10 products → auto-paginates (9 + 1)              #
    # ------------------------------------------------------------------ #
    regular_10 = regular_5 + [
        ProductEntry("spam_classic_pork_340g",  "SPAM Classic Pork 340g",  "", "spam_classic_pork_340g.png",  "2.800", "2.650", "Tin", "regular"),
        ProductEntry("maling_lucheon_meat_397g","MaLing Lucheon Meat 397g","", "maling_lucheon_meat_397g.png","1.795", "1.495", "Tin", "regular"),
        ProductEntry("argentina_liver_spread",  "Argentina Liver Spread",  "", "argentina_liver_spread.png",  "0.795", "0.495", "Tin", "regular"),
        ProductEntry("chicken_liver_450g",      "Chicken Liver 450g",      "", "chicken_liver_450g.png",      None,    "0.375", "One pack", "regular"),
        ProductEntry("chicken_feet",            "Chicken Feet 2",          "", "chicken_feet.png",            "1.450", "1.300", "KG", "regular"),
    ]
    run_test("Regular — 10 products (auto-paginate to 2 pages)", "regular", regular_10)

    print("\nAll tests complete.")
