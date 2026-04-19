import math
from dataclasses import dataclass

# Maximum rows per template type — keeps cells large enough to be readable.
# If more products than columns × max_rows, generate_poster auto-paginates.
MAX_ROWS: dict[str, int] = {
    "regular": 3,
    "vegetables": 3,
    "pork": 3,
    "special_offers": 2,
}


@dataclass
class Cell:
    index: int
    x: int
    y: int
    width: int
    height: int


def calculate_cells(body_region: dict, columns: int, product_count: int,
                    template_type: str = "") -> list[Cell]:
    """
    Return one Cell per product, all equal-sized, filling the body region.
    Cell height is always body_height / max_rows so spacing is consistent
    even when a page has fewer items than the maximum.
    """
    bx = body_region["x"]
    by = body_region["y"]
    bw = body_region["width"]
    bh = body_region["height"]

    max_rows = MAX_ROWS.get(template_type, 4)
    per_page = columns * max_rows

    count = min(product_count, per_page)
    cell_w = bw // columns
    cell_h = bh // max_rows        # fixed height regardless of actual row count

    cells = []
    for i in range(count):
        col = i % columns
        row = i // columns
        cells.append(Cell(
            index=i,
            x=bx + col * cell_w,
            y=by + row * cell_h,
            width=cell_w,
            height=cell_h,
        ))
    return cells


def paginate(entries: list, columns: int, template_type: str) -> list[list]:
    """Split entries into page-sized chunks."""
    page_size = columns * MAX_ROWS.get(template_type, 4)
    return [entries[i:i + page_size] for i in range(0, len(entries), page_size)]
