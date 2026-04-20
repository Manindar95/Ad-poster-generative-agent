import json
import uuid
from pathlib import Path
from PIL import Image, ImageDraw

from generator.layout_engine import calculate_cells, paginate, Cell, MAX_ROWS
from generator.cleanup import cleanup_output
from generator.text_renderer import (
    get_font,
    draw_multiline_centered,
    draw_separator,
    draw_before_price,
    draw_current_price,
    draw_price_badge,
)

BASE_DIR = Path(__file__).parent.parent
CONFIG_PATH = BASE_DIR / "config" / "layout.json"
ASSETS_DIR = BASE_DIR / "assets"
OUTPUT_DIR = BASE_DIR / "output"

with open(CONFIG_PATH, encoding="utf-8") as f:
    LAYOUT_CONFIG: dict = json.load(f)["templates"]


# ---------------------------------------------------------------------------
# Image helpers
# ---------------------------------------------------------------------------

def _load_product_image(filename: str, target_w: int, target_h: int) -> Image.Image:
    """
    Load product PNG, fit inside target_w × target_h preserving aspect ratio,
    centered on a transparent canvas. Returns an RGBA image.
    """
    path = ASSETS_DIR / "products" / filename
    canvas = Image.new("RGBA", (target_w, target_h), (0, 0, 0, 0))

    if not path.exists():
        # Grey placeholder so layout is still visible during testing
        placeholder = Image.new("RGBA", (target_w - 20, target_h - 20), (210, 210, 210, 255))
        canvas.paste(placeholder, (10, 10))
        return canvas

    src = Image.open(path).convert("RGBA")
    src.thumbnail((target_w, target_h), Image.LANCZOS)
    ox = (target_w - src.width) // 2
    oy = (target_h - src.height) // 2
    canvas.paste(src, (ox, oy), src)
    return canvas


def _load_template(template_type: str, poster_size: tuple[int, int]) -> Image.Image:
    cfg = LAYOUT_CONFIG[template_type]
    path = ASSETS_DIR / "templates" / cfg["file"]

    if path.exists():
        img = Image.open(path).convert("RGBA")
        if img.size != poster_size:
            img = img.resize(poster_size, Image.LANCZOS)
        return img

    # Fallback: draw a simple KSK-style placeholder template
    return _make_placeholder_template(poster_size)


def _make_placeholder_template(size: tuple[int, int]) -> Image.Image:
    w, h = size
    img = Image.new("RGBA", size, (255, 255, 255, 255))
    draw = ImageDraw.Draw(img)
    header_h = footer_h = 165
    green = "#2E7D32"
    draw.rectangle([0, 0, w, header_h], fill=green)
    draw.rectangle([0, h - footer_h, w, h], fill=green)
    font = get_font(48, bold=True)
    draw.text((w // 2 - 150, 50), "KSK FRESH MARKET", font=font, fill="white")
    font_sm = get_font(22, bold=False)
    draw.text((40, h - 130), "KSK Fresh Market", font=font_sm, fill="white")
    draw.text((w // 2 - 180, h - 100), "WhatsApp: +973 3593 5010", font=font_sm, fill="#FFFF00")
    draw.text((w - 300, h - 130), "Free Delivery", font=font_sm, fill="white")
    draw.text((w - 300, h - 100), "All over Bahrain", font=font_sm, fill="white")
    return img


# ---------------------------------------------------------------------------
# Cell renderers
# ---------------------------------------------------------------------------

def _render_regular_cell(poster: Image.Image, draw: ImageDraw.ImageDraw,
                          cell: Cell, entry, cfg: dict) -> None:
    padding = cfg.get("padding", 20)
    img_h = cfg.get("image_height", 220)

    inner_w = cell.width - padding * 2
    inner_x = cell.x + padding
    cx = cell.x + cell.width // 2

    # 1. Product image
    img = _load_product_image(entry.image, inner_w, img_h)
    poster.paste(img, (inner_x, cell.y + padding), img)

    text_y = cell.y + padding + img_h + padding // 2

    # 2. Thai label (pork template only)
    thai = getattr(entry, "thai_label", "").strip()
    if thai:
        thai_font = get_font(cfg.get("thai_label_font_size", 18), bold=False)
        thai_color = cfg.get("thai_label_color", "#CC0000")
        text_y = draw_multiline_centered(draw, thai, cx, text_y, thai_font, thai_color)

    # 3. English product name
    name_font = get_font(cfg.get("name_font_size", 28), bold=True)
    name_color = cfg.get("name_color", "#1a1a1a")
    text_y = draw_multiline_centered(draw, entry.display_name, cx, text_y, name_font, name_color)

    # 4. Separator line
    if cfg.get("separator", True):
        text_y = draw_separator(draw, cx, text_y, cell.width, cfg)
    else:
        text_y += 4

    # 5. Before price (optional strikethrough badge)
    if entry.before_price:
        text_y = draw_before_price(draw, entry.before_price, entry.unit, cx, text_y, cfg)

    # 6. Current price (plain text or boxed, controlled by price_box in layout.json)
    draw_current_price(draw, entry.price, entry.unit, cx, text_y, cfg)


def _render_vegetable_cell(poster: Image.Image, draw: ImageDraw.ImageDraw,
                            cell: Cell, entry, cfg: dict) -> None:
    padding = cfg.get("padding", 18)
    img_h = cfg.get("image_height", 230)

    inner_w = cell.width - padding * 2
    inner_x = cell.x + padding
    cx = cell.x + cell.width // 2
    img_y = cell.y + padding

    # 1. Product image
    img = _load_product_image(entry.image, inner_w, img_h)
    poster.paste(img, (inner_x, img_y), img)

    # 2. Price badge anchored to bottom-right of image area
    if cfg.get("price_badge", False):
        draw_price_badge(
            draw, entry.price, entry.unit,
            right_x=inner_x + inner_w,
            bottom_y=img_y + img_h,
            config=cfg,
        )

    # 3. Product name below image
    name_font = get_font(cfg.get("name_font_size", 26), bold=True)
    name_color = cfg.get("name_color", "#1a1a1a")
    draw_multiline_centered(draw, entry.display_name, cx,
                            img_y + img_h + 8, name_font, name_color)


def _render_special_offers_cell(poster: Image.Image, draw: ImageDraw.ImageDraw,
                                 cell: Cell, entry, cfg: dict) -> None:
    """Special offers uses larger images + bigger text — same flow as regular."""
    _render_regular_cell(poster, draw, cell, entry, cfg)


# ---------------------------------------------------------------------------
# Public API
# ---------------------------------------------------------------------------

_RENDERERS = {
    "regular": _render_regular_cell,
    "vegetables": _render_vegetable_cell,
    "pork": _render_regular_cell,
    "special_offers": _render_special_offers_cell,
}


def generate_poster(template_type: str, entries: list) -> tuple[list[Path], str | None]:
    """
    Generate one PNG per page.

    Returns:
        (output_paths, overflow_warning)
        overflow_warning is a non-None string when entries span multiple pages,
        so the caller (Discord bot) can inform the user before sending.
    """
    OUTPUT_DIR.mkdir(exist_ok=True)

    # Phase 4: auto-cleanup stale files before generating new ones
    cleanup_output()

    cfg = LAYOUT_CONFIG[template_type]
    body = cfg["body_region"]
    columns = cfg["columns"]
    cell_cfg = cfg["cell"]
    poster_size: tuple[int, int] = tuple(cfg["poster_size"])  # type: ignore[assignment]

    per_page = columns * MAX_ROWS.get(template_type, 4)
    pages = paginate(entries, columns, template_type)
    overflow_warning: str | None = None

    if len(pages) > 1:
        overflow_warning = (
            f"{len(entries)} products exceed the {per_page}-per-page limit for "
            f"`{template_type}` ({columns} cols x {MAX_ROWS.get(template_type, 4)} rows). "
            f"Sending as **{len(pages)} separate posters**."
        )

    renderer = _RENDERERS[template_type]
    output_paths: list[Path] = []

    for page_idx, page_entries in enumerate(pages):
        cells = calculate_cells(body, columns, len(page_entries), template_type)
        poster = _load_template(template_type, poster_size)
        draw = ImageDraw.Draw(poster)

        for cell, entry in zip(cells, page_entries):
            renderer(poster, draw, cell, entry, cell_cfg)

        tag = uuid.uuid4().hex[:8]
        suffix = f"_p{page_idx + 1}" if len(pages) > 1 else ""
        out_path = OUTPUT_DIR / f"poster_{template_type}_{tag}{suffix}.png"
        poster.convert("RGB").save(str(out_path), "PNG", optimize=True)
        output_paths.append(out_path)

    return output_paths, overflow_warning
