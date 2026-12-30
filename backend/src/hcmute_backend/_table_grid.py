"""Find ruled grids in a grayscale page rendered at up to three pixels per point."""

from collections.abc import Iterator
from dataclasses import dataclass
from itertools import pairwise

import cv2
import numpy as np

from .document import MergedCell


@dataclass(frozen=True)
class Grid:
    xs: list[int]
    ys: list[int]
    # None means the rules do not enclose unambiguous rectangular cells.
    merged_cells: tuple[MergedCell, ...] | None


def _positions(mask: np.ndarray, offset: int) -> list[int]:
    """Collapse thick or slightly sloped rules to their center lines."""
    counts = np.count_nonzero(mask, axis=1)
    hits = np.flatnonzero(counts >= max(15, mask.shape[1] * 0.05))
    bands = np.split(hits, np.flatnonzero(np.diff(hits) > 8) + 1)
    return [offset + int((band[0] + band[-1]) // 2) for band in bands if band.size]


def _walls(image: np.ndarray, rules: list[int], cuts: list[int]) -> np.ndarray:
    """Check each segment on the original scan, allowing for faint or broken ink."""
    walls = np.zeros((len(rules), len(cuts) - 1), dtype=bool)
    for i, y in enumerate(rules):
        strip = image[max(0, y - 6) : y + 7, cuts[0] : cuts[-1]]
        ink = strip.min(axis=0) < 195
        for j, (left, right) in enumerate(pairwise(cuts)):
            # Trim crossing lines at both ends. Text alone rarely fills this band.
            margin = min(6, (right - left) // 4)
            segment = ink[left - cuts[0] + margin : right - cuts[0] - margin]
            walls[i, j] = segment.mean() >= 0.7
    return walls


def _spans(image: np.ndarray, xs: list[int], ys: list[int]) -> tuple[MergedCell, ...] | None:
    horizontal = _walls(image, ys, xs)
    vertical = _walls(image.T, xs, ys).T
    if not horizontal[[0, -1]].all() or not vertical[:, [0, -1]].all():
        return None

    spans = []
    for row in range(len(ys) - 1):
        for col in range(len(xs) - 1):
            if not (horizontal[row, col] and vertical[row, col]):
                continue
            # Follow the top-left slot to its bottom and right boundaries.
            bottom = row + 1
            while not horizontal[bottom, col]:
                bottom += 1
            right = col + 1
            while not vertical[row, right]:
                right += 1
            if (
                not horizontal[[row, bottom], col:right].all()
                or not vertical[row:bottom, [col, right]].all()
                or horizontal[row + 1 : bottom, col:right].any()
                or vertical[row:bottom, col + 1 : right].any()
            ):
                return None
            if bottom > row + 1 or right > col + 1:
                spans.append(
                    MergedCell(
                        row=row + 1,
                        column=col + 1,
                        row_span=bottom - row,
                        column_span=right - col,
                    )
                )
    return tuple(spans)


def find_grids(image: np.ndarray) -> Iterator[Grid]:
    """Separate connected line networks before projecting rows and columns."""
    # Suppress the printed dot pattern in shaded headers, then bridge small gaps.
    blurred = cv2.GaussianBlur(image, (3, 3), 0)
    ink = cv2.threshold(blurred, 160, 255, cv2.THRESH_BINARY_INV)[1]
    ink = cv2.morphologyEx(ink, cv2.MORPH_CLOSE, np.ones((3, 3), np.uint8))
    horizontal = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((1, 55), np.uint8))
    vertical = cv2.morphologyEx(ink, cv2.MORPH_OPEN, np.ones((45, 1), np.uint8))
    network = cv2.dilate(horizontal | vertical, np.ones((9, 9), np.uint8))
    _, labels, stats, _ = cv2.connectedComponentsWithStats(network)
    for label, (x, y, width, height, _) in enumerate(stats[1:].tolist(), start=1):
        if width < 100 or height < 60:
            continue
        box = np.s_[y : y + height, x : x + width]
        component = labels[box] == label
        xs = _positions((vertical[box] * component).T, x)
        ys = _positions(horizontal[box] * component, y)
        if len(xs) >= 3 and len(ys) >= 3:
            yield Grid(xs, ys, _spans(image, xs, ys))
