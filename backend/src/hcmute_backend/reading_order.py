"""Recover left-to-right reading order while retaining original PDF sources."""

from collections import defaultdict
from collections.abc import Iterator
from dataclasses import dataclass
from operator import attrgetter
from unicodedata import normalize

from .document import BoundingBox, DocumentPage, ExtractedDocument, PageBlock, Paragraph


def _display(box: BoundingBox, rotation: int | None) -> tuple[float, float, float, float]:
    """Left, top, right, bottom in display axes. Translation cancels in comparisons."""
    if rotation == 90:
        return box.y0, box.x0, box.y1, box.x1
    if rotation == 180:
        return -box.x1, box.y0, -box.x0, box.y1
    if rotation == 270:
        return -box.y1, -box.x1, -box.y0, -box.x0
    return box.x0, -box.y1, box.x1, -box.y0


@dataclass(frozen=True)
class _Item:
    block: PageBlock
    left: float
    top: float
    right: float
    bottom: float

    @property
    def height(self) -> float:
        return self.bottom - self.top


def _rows(items: list[_Item]) -> Iterator[list[_Item]]:
    """Keep fragments of the same line together despite small baseline differences."""
    start = 0
    while start < len(items):
        anchor = items[start]
        end = start + 1
        while end < len(items):
            item = items[end]
            overlap = min(anchor.bottom, item.bottom) - item.top
            if overlap < 0.25 * min(anchor.height, item.height):
                break
            # Successive OCR lines sometimes overlap vertically. Only join
            # fragments that occupy different horizontal space.
            if any(
                item.left < part.right and part.left < item.right for part in items[start:end]
            ):
                break
            end += 1
        yield items[start:end]
        start = end


def _column_support(items: list[_Item], top: float, bottom: float, width: float) -> float:
    """Measure text in the shared vertical band, ignoring narrow labels and cells."""
    if max(i.right for i in items) - min(i.left for i in items) < width / 7:
        return 0
    lines = [item for item in items if item.right - item.left >= width / 10]
    if len(lines) < 2 and len(items) > 1:
        return 0
    return sum(i.right - i.left for i in lines if i.top < bottom and i.bottom > top)


def _regions(
    rows: list[list[_Item]], edge: float, gap: float, center: float
) -> Iterator[tuple[int, int]]:
    """Keep spanning rows intact, including a lone title inside the gutter."""
    start = end = 0
    for row in rows:
        centered = len(row) == 1 and abs((row[0].left + row[0].right) / 2 - center) <= gap
        if centered or any(item.right > edge and item.left < edge + gap for item in row):
            if end - start >= 3:
                yield start, end
            start = end + len(row)
        end += len(row)
    if end - start >= 3:
        yield start, end


def _columns(items: list[_Item], width: float) -> Iterator[list[_Item]]:
    """Find a persistent vertical gutter, allowing titles and other spanning blocks."""
    if not items:
        return
    if len(items) == 1:
        yield items
        return
    rows = list(_rows(items))
    gap = 0.02 * width
    center = (min(i.left for i in items) + max(i.right for i in items)) / 2
    best = None
    # Require enough text on the weaker side for two 10%-wide lines or
    # one broad paragraph. Only test gutters with room for a block on the right.
    best_score = 0.2 * width
    last_edge = max(item.left for item in items) - gap
    for edge in sorted({item.right for item in items if item.right <= last_edge}):
        for start, end in _regions(rows, edge, gap, center):
            region = items[start:end]
            left = [item for item in region if item.right <= edge]
            right = [item for item in region if item.right > edge]
            if not left or not right:
                continue
            top = max(left[0].top, right[0].top)
            bottom = min(max(i.bottom for i in left), max(i.bottom for i in right))
            support = min(
                _column_support(left, top, bottom, width),
                _column_support(right, top, bottom, width),
            )
            if support > best_score:
                best_score = support
                best = start, end, left, right

    if best is None:
        for row in rows:
            yield sorted(row, key=attrgetter("left"))
        return
    start, end, left, right = best
    for section in (items[:start], left, right, items[end:]):
        yield from _columns(section, width)


def layout_rows(page: DocumentPage) -> Iterator[tuple[PageBlock, ...]]:
    """Yield positioned fragments by column and row before header suppression."""
    items = [
        _Item(block, *_display(block.bbox, page.rotation))
        for block in page.blocks
        if block.bbox is not None
    ]
    if not items:
        return
    items.sort(key=lambda item: (item.top, item.left, item.block.source_index))
    if page.bounds is None:
        width = max(item.right for item in items) - min(item.left for item in items)
    else:
        left, _, right, _ = _display(page.bounds, page.rotation)
        width = right - left
    for row in _columns(items, width):
        yield tuple(item.block for item in row)


def _ordered_page(page: DocumentPage) -> DocumentPage:
    ordered = (block for row in layout_rows(page) for block in row)
    # Blocks without layout remain in their supplied slots.
    blocks = tuple(next(ordered) if b.bbox is not None else b for b in page.blocks)
    return page.model_copy(update={"blocks": blocks})


def _header(page: DocumentPage) -> tuple[str, tuple[float, ...]] | None:
    """Consider only an isolated line at the very top of a page with known layout."""
    if page.bounds is None or len(page.blocks) < 2:
        return None
    first = page.blocks[0]
    if (
        not isinstance(first, Paragraph)
        or first.bbox is None
        or len(first.text.splitlines()) != 1
    ):
        return None
    text = normalize("NFC", " ".join(first.text.split()))
    if sum(char.isalpha() for char in text) < 3:
        return None

    x0, y0, x1, y1 = _display(page.bounds, page.rotation)
    width, height = x1 - x0, y1 - y0
    left, top, right, bottom = _display(first.bbox, page.rotation)
    margin = y0 + 0.08 * height
    if left < x0 or right > x1 or top < y0 or bottom > margin:
        return None
    body_start = max(margin, bottom + (bottom - top))
    for block in page.blocks[1:]:
        if block.bbox is None or _display(block.bbox, page.rotation)[1] < body_start:
            return None
    return text, (
        (left - x0) / width,
        (top - y0) / height,
        (right - x0) / width,
        (bottom - y0) / height,
    )


def recover_reading_order(document: ExtractedDocument) -> ExtractedDocument:
    """Order a version's pages independently, then suppress confirmed running headers."""
    pages = [_ordered_page(page) for page in document.pages]
    candidates: dict[str, list[tuple[int, tuple[float, ...]]]] = defaultdict(list)
    for index, page in enumerate(pages):
        if candidate := _header(page):
            text, position = candidate
            candidates[text].append((index, position))

    for matches in candidates.values():
        if len(matches) < 3:
            continue
        for index, position in matches:
            similar = sum(
                all(abs(a - b) <= 0.01 for a, b in zip(position, other))
                for _, other in matches
            )
            if similar >= 3:
                page = pages[index]
                pages[index] = page.model_copy(update={"blocks": page.blocks[1:]})
    return document.model_copy(update={"pages": tuple(pages)})
