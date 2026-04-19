import os
from pathlib import Path
from PIL import ImageFont, ImageDraw

FONTS_DIR = Path(__file__).parent.parent / "assets" / "fonts"

# Checked in priority order: assets/fonts/ first, then common Linux/Mac/Win paths.
_BOLD_CANDIDATES = [
    str(FONTS_DIR / "bold.ttf"),
    str(FONTS_DIR / "Montserrat-Bold.ttf"),
    str(FONTS_DIR / "Roboto-Bold.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans-Bold.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Bold.ttf",
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-Bold.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSansBold.ttf",
    "/System/Library/Fonts/Helvetica.ttc",
    "C:/Windows/Fonts/arialbd.ttf",
]
_REGULAR_CANDIDATES = [
    str(FONTS_DIR / "regular.ttf"),
    str(FONTS_DIR / "Montserrat-Regular.ttf"),
    str(FONTS_DIR / "Roboto-Regular.ttf"),
    "/usr/share/fonts/truetype/dejavu/DejaVuSans.ttf",
    "/usr/share/fonts/truetype/liberation/LiberationSans-Regular.ttf",
    "/usr/share/fonts/truetype/ubuntu/Ubuntu-R.ttf",
    "/usr/share/fonts/truetype/freefont/FreeSans.ttf",
    "C:/Windows/Fonts/arial.ttf",
]

# Cache resolved paths so we only scan once
_bold_path: str | None = next((p for p in _BOLD_CANDIDATES if os.path.exists(p)), None)
_regular_path: str | None = next((p for p in _REGULAR_CANDIDATES if os.path.exists(p)), None)

_font_cache: dict[tuple, ImageFont.FreeTypeFont] = {}


def get_font(size: int, bold: bool = True) -> ImageFont.FreeTypeFont:
    key = (size, bold)
    if key in _font_cache:
        return _font_cache[key]
    path = _bold_path if bold else _regular_path
    font: ImageFont.FreeTypeFont
    if path:
        try:
            font = ImageFont.truetype(path, size)
            _font_cache[key] = font
            return font
        except Exception:
            pass
    font = ImageFont.load_default()
    _font_cache[key] = font
    return font


def text_size(draw: ImageDraw.ImageDraw, text: str,
              font: ImageFont.FreeTypeFont) -> tuple[int, int]:
    bbox = draw.textbbox((0, 0), text, font=font)
    return bbox[2] - bbox[0], bbox[3] - bbox[1]


def draw_centered(draw: ImageDraw.ImageDraw, text: str, cx: int, y: int,
                  font: ImageFont.FreeTypeFont, color: str) -> int:
    """Draw single-line centered text. Returns y below the text."""
    w, h = text_size(draw, text, font)
    draw.text((cx - w // 2, y), text, font=font, fill=color)
    return y + h + 2


def draw_multiline_centered(draw: ImageDraw.ImageDraw, text: str, cx: int, y: int,
                             font: ImageFont.FreeTypeFont, color: str,
                             line_gap: int = 4) -> int:
    """Draw centered multiline text (split on \\n). Returns y below last line."""
    for line in text.split("\n"):
        y = draw_centered(draw, line, cx, y, font, color)
        y += line_gap
    return y


def draw_before_price(draw: ImageDraw.ImageDraw, before_price: str, unit: str,
                       cx: int, y: int, config: dict) -> int:
    """
    Yellow-highlighted 'Before X.XXX / unit' with strikethrough.
    Returns y below the badge.
    """
    font_size = config.get("before_price_font_size", 20)
    bg = config.get("before_price_bg", "#FFFF00")
    color = config.get("before_price_color", "#555555")
    font = get_font(font_size, bold=False)

    text = f"Before {before_price} / {unit}"
    tw, th = text_size(draw, text, font)
    px, py = 8, 4

    rx = cx - tw // 2 - px
    ry = y
    rw = tw + px * 2
    rh = th + py * 2

    draw.rectangle([rx, ry, rx + rw, ry + rh], fill=bg)
    draw.text((cx - tw // 2, y + py), text, font=font, fill=color)

    # Strikethrough
    mid = y + py + th // 2
    draw.line([(cx - tw // 2, mid), (cx + tw // 2, mid)], fill=color, width=2)

    return ry + rh + 6


def draw_current_price(draw: ImageDraw.ImageDraw, price: str, unit: str,
                        cx: int, y: int, config: dict) -> int:
    """
    Draws:  BD <price> / <unit>
    'BD ' and '/ unit' are smaller; the price number is large bold.
    Returns y below the price line.
    """
    price_sz = config.get("price_font_size", 46)
    unit_sz = config.get("unit_font_size", 20)
    color = config.get("price_color", "#CC0000")

    bd_font = get_font(int(price_sz * 0.55), bold=True)
    price_font = get_font(price_sz, bold=True)
    unit_font = get_font(unit_sz, bold=False)

    bd_w, bd_h = text_size(draw, "BD ", bd_font)
    p_w, p_h = text_size(draw, price, price_font)
    u_w, u_h = text_size(draw, f" / {unit}", unit_font)

    total_w = bd_w + p_w + u_w
    start_x = cx - total_w // 2

    # Bottom-align all three pieces
    base_y = y + p_h
    draw.text((start_x, base_y - bd_h), "BD ", font=bd_font, fill=color)
    draw.text((start_x + bd_w, y), price, font=price_font, fill=color)
    draw.text((start_x + bd_w + p_w, base_y - u_h), f" / {unit}", font=unit_font, fill=color)

    return y + p_h + 8


def draw_price_badge(draw: ImageDraw.ImageDraw, price: str, unit: str,
                      right_x: int, bottom_y: int, config: dict) -> None:
    """
    Red badge (used in vegetables template) anchored to bottom-right of the image area.
    """
    font_size = config.get("price_font_size", 30)
    bg = config.get("price_badge_color", "#CC0000")
    color = config.get("price_color", "#FFFFFF")
    font = get_font(font_size, bold=True)

    text = f"BD {price}"
    if unit and unit.lower() not in ("bunch", "pc", ""):
        text += f" /{unit}"

    tw, th = text_size(draw, text, font)
    px, py = 10, 6
    bw = tw + px * 2
    bh = th + py * 2

    bx = right_x - bw
    by = bottom_y - bh

    draw.rectangle([bx, by, bx + bw, by + bh], fill=bg)
    draw.text((bx + px, by + py), text, font=font, fill=color)
