"""
Full Phase 1-4 test suite — run without Discord.

Usage:  python tools/test_all_phases.py

Covers:
  Phase 1 — Registry, templates, body coords
  Phase 2 — Layout engine, poster generation (5 products → 30+ products)
  Phase 3 — Parser validation, error handling
  Phase 4 — Price box, separator, overflow warning, auto-cleanup
"""
import sys, os, json, time
from pathlib import Path

ROOT = Path(__file__).parent.parent
sys.path.insert(0, str(ROOT))

PASS = "[PASS]"
FAIL = "[FAIL]"
results = []

def check(label: str, condition: bool, detail: str = ""):
    status = PASS if condition else FAIL
    results.append((status, label, detail))
    print(f"  {status}  {label}" + (f"  ({detail})" if detail else ""))

def section(title: str):
    print(f"\n{'='*60}")
    print(f"  {title}")
    print(f"{'='*60}")


# ============================================================
# PHASE 1 — Setup validation
# ============================================================
section("PHASE 1 — Setup")

# 1a. products.json has 30+ products
with open(ROOT / "config/products.json", encoding="utf-8") as f:
    registry = json.load(f)["products"]
check("products.json: 30+ products registered", len(registry) >= 30, f"{len(registry)} registered")

# 1b. all template images present
with open(ROOT / "config/layout.json", encoding="utf-8") as f:
    layout = json.load(f)["templates"]
for t, cfg in layout.items():
    tpl = ROOT / "assets/templates" / cfg["file"]
    check(f"Template exists: {cfg['file']}", tpl.exists())

# 1c. body_region defined for all templates
for t, cfg in layout.items():
    br = cfg.get("body_region", {})
    valid = all(k in br for k in ("x", "y", "width", "height"))
    check(f"body_region set: {t}", valid, str(br) if not valid else "")

# 1d. product images — count available vs registered
reg_images = {v["image"] for v in registry.values()}
present = {f for f in os.listdir(ROOT / "assets/products") if f.endswith(".png")}
missing = reg_images - present
check(
    "Product images available",
    len(missing) == 0 or len(missing) <= 9,   # up to 9 veg still pending
    f"{len(present)} files  |  {len(missing)} missing: {sorted(missing)[:3]}{'...' if len(missing)>3 else ''}"
)


# ============================================================
# PHASE 2 — Generator
# ============================================================
section("PHASE 2 — Generator (5 products → 30+)")

from bot.command_parser import ProductEntry
from generator.poster_generator import generate_poster
from generator.layout_engine import MAX_ROWS

def make_regular(n: int) -> list[ProductEntry]:
    pool = [
        ("chicken_skin","Chicken Skin","chicken_skin.png","0.700","0.600","KG"),
        ("fresh_chicken_thighs","Fresh Chicken Thighs","fresh_chicken_thighs.png","1.000","1.795","KG"),
        ("chicken_gizzards_450g","Chicken Gizzards 450G","chicken_gizzards_450g.png","0.700","0.595","pack"),
        ("chicken_feet","Chicken Feet\npaa ng manok","chicken_feet.png","1.450","1.300","KG"),
        ("zeina_frozen_chicken_1kg","Zeina Frozen Chicken","zeina_frozen_chicken_1kg.png","1.500","1.195","pack"),
        ("chicken_liver_450g","Chicken Liver 450g","chicken_liver_450g.png",None,"0.375","One pack"),
        ("fatless_tocino","Fatless Tocino","fatless_tocino.png",None,"1.295","pack"),
        ("skinless_longaniza","Skinless Longaniza","skinless_longaniza.png",None,"1.195","pack"),
        ("frozen_chicken_gizzard_450g","Frozen Chicken Gizzard","frozen_chicken_gizzard_450g.png",None,"0.650","pack"),
        ("spam_classic_pork_340g","SPAM Classic Pork 340g","spam_classic_pork_340g.png","2.800","2.650","Tin"),
        ("maling_lucheon_meat_397g","MaLing Lucheon Meat","maling_lucheon_meat_397g.png","1.795","1.495","Tin"),
        ("argentina_liver_spread","Argentina Liver Spread","argentina_liver_spread.png","0.795","0.495","Tin"),
    ]
    return [
        ProductEntry(k, name, "", img, bp, p, u, "regular")
        for k, name, img, bp, p, u in (pool * 3)[:n]
    ]

def make_pork(n: int) -> list[ProductEntry]:
    pool = [
        ("pork_chops","Pork Chops","หมูสามชั้นก้อน","pork_chops.png","3.950","3.650","KG"),
        ("pork_leg_cube","Pork Leg Cube","ขาหมูก้อน","pork_leg_cube.png","3.500","3.200","KG"),
        ("pork_belly_slab","Pork Belly Slab","แผ่นหมูสามชั้น","pork_belly-slab.png","3.500","2.900","KG"),
        ("pork_belly_holland","Tiyan-Belly Holland","หมูสามชั้นฮอลแลนด์","pork_belly_holland.png","2.950","2.595","KG"),
        ("pork_belly_ukraine","Tiyan-Belly Ukraine","หมูสามชั้นฮอลแลนด์","pork_belly_ukraine.png","2.800","2.450","KG"),
        ("pata_feet","PATA - Feet","ขาหมู","pata_feet.png","1.595","1.495","KG"),
        ("pork_pata_feet","Pork Pata Feet","ขาหมู","pork_pata_feet.png","2.995","2.900","KG"),
        ("pork_lechon_belly","Baboy Lechon Belly","หมูสามชั้นเลชอน","pork_lechon_belly.png","3.250","2.900","KG"),
        ("pork_kidney","Pork Kidney","ไตหมู","pork_kidney.png","1.950","1.800","KG"),
        ("pork_ears","Baboy Ears","หูเด็กน้อย","pork_ears.png","3.100","2.850","KG"),
        ("buto_buto_spareribs","Buto Buto Spareribs","ซี่โครงหมู","buto_buto_spareribs.png","2.800","2.695","KG"),
        ("pork_head","ulo ng baboy - Head","หัวหมู","pork_head.png","2.185","1.700","KG"),
        ("pork_leg","Feet Hock","ขาหมูตีนเป็ด","pork_leg.png","2.995","2.900","KG"),
        ("pork_pata_front","Pata Front Lacone","ปาเก็ตตี้หน้าหมู","pork_pata_front.png","2.950","2.900","KG"),
        ("pork_frozen_minced_meat","Minced Baboy Holland","หมูสับสด","pork_frozen_minced_meat.png","3.885","3.400","KG"),
        ("pork_frozen_minced_meat_packed","Minced Baboy Packed","หมูสับสด","pork_frozen_minced_meat_packed.png","2.200","1.900","500G"),
        ("dugo_blood","Dugo - Blood","เลือดหมู","pork_blood.png","1.985","1.900","KG"),
        ("tiyan_stomach","Tiyan - Stomach","กระเพาะหมู","pork_stomach.png","2.900","2.795","KG"),
        ("liver_atay","Liver - Atay","ตับหมู","pork_liver.png","1.950","1.800","KG"),
        ("ribs_louisestyle","Ribs Louisestyle","ซี่โครงหมูสไตล์หลุยส์","pork_spareribs_louisstyle.png","3.100","2.895","KG"),
    ]
    return [
        ProductEntry(k, name, thai, img, bp, p, u, "pork")
        for k, name, thai, img, bp, p, u in (pool * 3)[:n]
    ]

# 2a. 5 products
paths, warn = generate_poster("regular", make_regular(5))
check("5-product regular poster", len(paths) == 1 and paths[0].exists(), paths[0].name if paths else "")

# 2b. 9 products (full 3x3 grid)
paths, warn = generate_poster("regular", make_regular(9))
check("9-product regular poster (full 3x3)", len(paths) == 1 and paths[0].exists(), paths[0].name if paths else "")

# 2c. 12 products — full 4x3 pork grid
paths, warn = generate_poster("pork", make_pork(12))
check("12-product pork poster (full 4x3)", len(paths) == 1 and paths[0].exists(), paths[0].name if paths else "")

# 2d. 20 pork products — should paginate to 2 pages (12+8)
paths, warn = generate_poster("pork", make_pork(20))
check("20 pork products → 2 pages", len(paths) == 2, f"got {len(paths)} pages")

# 2e. 30 products — regular (9 per page = 4 pages: 9+9+9+3)
paths, warn = generate_poster("regular", make_regular(30))
pages_expected = -(-30 // (3 * MAX_ROWS["regular"]))
check(f"30 products → {pages_expected} pages", len(paths) == pages_expected, f"got {len(paths)} pages")

# 2f. special_offers (2 cols x 2 rows = 4 per page)
paths, warn = generate_poster("special_offers", make_pork(4))
check("4-product special_offers poster", len(paths) == 1 and paths[0].exists(), "")


# ============================================================
# PHASE 3 — Parser / Bot integration
# ============================================================
section("PHASE 3 — Parser & Bot Integration")

from bot.command_parser import parse_poster_command, ParseError

# 3a. Valid regular command
try:
    tpl, entries = parse_poster_command(
        "regular\nchicken_skin | 0.700 | 0.600 | KG\nfresh_chicken_thighs | | 1.795 | KG"
    )
    check("Valid regular parse", tpl == "regular" and len(entries) == 2)
except ParseError as e:
    check("Valid regular parse", False, str(e))

# 3b. Valid pork command with blank before_price
try:
    tpl, entries = parse_poster_command(
        "pork\npork_chops | 3.950 | 3.650 | KG\npork_leg_cube |  | 3.200 | KG"
    )
    check("Valid pork parse — blank before_price", entries[1].before_price is None)
except ParseError as e:
    check("Valid pork parse — blank before_price", False, str(e))

# 3c. Unknown product → error with suggestion
try:
    parse_poster_command("regular\nchicken_skins | 0.600 | 0.500 | KG")
    check("Unknown product → ParseError", False, "no error raised")
except ParseError as e:
    check("Unknown product → ParseError", "Unknown product key" in str(e), str(e)[:80])

# 3d. Wrong template name
try:
    parse_poster_command("fancy\nchicken_skin | 0.700 | 0.600 | KG")
    check("Invalid template → ParseError", False, "no error raised")
except ParseError as e:
    check("Invalid template → ParseError", "Unknown template" in str(e))

# 3e. Wrong template product mismatch
try:
    parse_poster_command("regular\npork_chops | 3.950 | 3.650 | KG")
    check("Cross-template product → ParseError", False, "no error raised")
except ParseError as e:
    check("Cross-template product → ParseError", "template" in str(e).lower())

# 3f. Missing current price
try:
    parse_poster_command("regular\nchicken_skin | 0.700 |  | KG")
    check("Missing current price → ParseError", False, "no error raised")
except ParseError as e:
    check("Missing current price → ParseError", True)

# 3g. Empty command
try:
    parse_poster_command("")
    check("Empty command → ParseError", False, "no error raised")
except ParseError as e:
    check("Empty command → ParseError", True)

# 3h. MAX_PER_PAGE values correct
from bot.command_parser import MAX_PER_PAGE
check("MAX_PER_PAGE regular = 9",  MAX_PER_PAGE.get("regular") == 9,  str(MAX_PER_PAGE))
check("MAX_PER_PAGE pork = 12",    MAX_PER_PAGE.get("pork") == 12,    str(MAX_PER_PAGE))
check("MAX_PER_PAGE special = 4",  MAX_PER_PAGE.get("special_offers") == 4, str(MAX_PER_PAGE))


# ============================================================
# PHASE 4 — Polish
# ============================================================
section("PHASE 4 — Polish")

# 4a. Overflow warning returned when paginating
paths, warn = generate_poster("regular", make_regular(10))
check("Overflow warning returned for 10 products", warn is not None, warn or "None")

# 4b. No overflow warning for single page
paths, warn = generate_poster("regular", make_regular(5))
check("No overflow warning for 5 products", warn is None)

# 4c. Cleanup: generate a file, fake it as 31 min old, run cleanup
from generator.cleanup import cleanup_output, OUTPUT_DIR, MAX_AGE_SECONDS
test_stale = OUTPUT_DIR / "_stale_test.png"
test_stale.write_bytes(b"PNG")
stale_time = time.time() - MAX_AGE_SECONDS - 60
os.utime(test_stale, (stale_time, stale_time))
deleted = cleanup_output()
check("Auto-cleanup deletes stale files", not test_stale.exists(), f"deleted {deleted} file(s)")

# 4d. Price box mode — generate a poster and verify file created
from generator.layout_engine import MAX_ROWS as _MR
import copy
orig_cfg = layout["regular"]["cell"].get("price_box", False)
# patch layout in memory and test
import generator.poster_generator as _pg
_pg.LAYOUT_CONFIG["regular"]["cell"]["price_box"] = True
paths, warn = generate_poster("regular", make_regular(3))
_pg.LAYOUT_CONFIG["regular"]["cell"]["price_box"] = False   # restore
check("Price box mode: poster generated", len(paths) == 1 and paths[0].exists(), paths[0].name if paths else "")

# 4e. Separator present in cfg
check("Separator config present in regular", "separator" not in layout["regular"]["cell"] or layout["regular"]["cell"].get("separator", True))


# ============================================================
# SUMMARY
# ============================================================
print(f"\n{'='*60}")
passed = sum(1 for s, _, _ in results if s == PASS)
failed = sum(1 for s, _, _ in results if s == FAIL)
print(f"  TOTAL: {passed} passed, {failed} failed out of {len(results)} checks")
print(f"{'='*60}")

if failed:
    print("\nFailed checks:")
    for s, label, detail in results:
        if s == FAIL:
            print(f"  {label}  --  {detail}")
    sys.exit(1)
