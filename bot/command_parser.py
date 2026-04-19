import json
from pathlib import Path
from dataclasses import dataclass
from typing import Optional

CONFIG_PATH = Path(__file__).parent.parent / "config" / "products.json"
LAYOUT_PATH = Path(__file__).parent.parent / "config" / "layout.json"

with open(CONFIG_PATH, encoding="utf-8") as f:
    PRODUCT_REGISTRY = json.load(f)["products"]

with open(LAYOUT_PATH, encoding="utf-8") as f:
    _layout = json.load(f)["templates"]

from generator.layout_engine import MAX_ROWS as _MAX_ROWS

MAX_PER_PAGE: dict[str, int] = {
    t: cfg["columns"] * _MAX_ROWS.get(t, 4)
    for t, cfg in _layout.items()
}

VALID_TEMPLATES = set(_layout.keys())


@dataclass
class ProductEntry:
    key: str
    display_name: str
    thai_label: str
    image: str
    before_price: Optional[str]
    price: str
    unit: str
    template: str


class ParseError(Exception):
    pass


def parse_poster_command(raw_text: str) -> tuple[str, list[ProductEntry]]:
    """
    Parse a !poster command body into (template_type, [ProductEntry]).

    Format:
        <template>
        product_key | before_price | current_price | unit
        product_key |              | current_price        <- before_price blank = no strikethrough
        ...

    Validation:
      - template must be one of: regular, vegetables, pork, special_offers
      - product_key must exist in products.json
      - current_price is required; before_price and unit are optional
      - all products must belong to the chosen template (no cross-template mixing)
      - if count exceeds one page the generator auto-paginates (warned here)
    """
    lines = [l.strip() for l in raw_text.strip().splitlines() if l.strip()]

    if not lines:
        raise ParseError("Command is empty. Provide a template type and at least one product.")

    template_type = lines[0].lower()
    if template_type not in VALID_TEMPLATES:
        raise ParseError(
            f"Unknown template `{template_type}`.\n"
            f"Valid options: {', '.join(sorted(VALID_TEMPLATES))}"
        )

    if len(lines) < 2:
        raise ParseError("No products listed after the template type.")

    entries: list[ProductEntry] = []
    errors: list[str] = []

    for i, line in enumerate(lines[1:], start=2):
        parts = [p.strip() for p in line.split("|")]

        if len(parts) < 3:
            errors.append(
                f"Line {i}: `{line}`\n"
                f"  Need at least 3 columns: product_key | before_price | current_price"
            )
            continue

        key = parts[0].lower().replace(" ", "_").replace("-", "_")
        before_price = parts[1] if parts[1] else None
        price = parts[2]

        if not price:
            errors.append(f"Line {i}: `{key}` — current price is required.")
            continue

        if key not in PRODUCT_REGISTRY:
            suggestion = _suggest(key)
            hint = f"\n  Did you mean `{suggestion}`?" if suggestion else ""
            errors.append(f"Line {i}: Unknown product key `{key}`.{hint}")
            continue

        product = PRODUCT_REGISTRY[key]

        if product["template"] != template_type:
            errors.append(
                f"Line {i}: `{key}` belongs to template `{product['template']}`, "
                f"not `{template_type}`."
            )
            continue

        unit = parts[3] if len(parts) >= 4 and parts[3] else product["default_unit"]

        entries.append(ProductEntry(
            key=key,
            display_name=product["display_name"],
            thai_label=product.get("thai_label", ""),
            image=product["image"],
            before_price=before_price,
            price=price,
            unit=unit,
            template=product["template"],
        ))

    if errors:
        raise ParseError(
            f"**{len(errors)} error(s) found — fix and retry:**\n"
            + "\n".join(f"• {e}" for e in errors)
        )

    if not entries:
        raise ParseError("No valid products parsed.")

    # Pagination notice (informational, not an error)
    per_page = MAX_PER_PAGE.get(template_type, 9)
    pages_needed = -(-len(entries) // per_page)  # ceiling division
    if pages_needed > 1:
        entries[0].__class__._pagination_notice = (
            f"Note: {len(entries)} products will be split into {pages_needed} posters "
            f"(max {per_page} per page for `{template_type}`)."
        )

    return template_type, entries


def _suggest(key: str) -> Optional[str]:
    """Return closest registered key by character overlap, or None."""
    best, best_score = None, 0
    for known in PRODUCT_REGISTRY:
        score = sum(c in known for c in key)
        if score > best_score:
            best, best_score = known, score
    return best if best_score >= max(3, len(key) // 2) else None
