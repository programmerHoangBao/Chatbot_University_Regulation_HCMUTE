"""Attach section identifiers to source blocks in their supplied reading order."""

from __future__ import annotations

import re
from hashlib import file_digest
from pathlib import Path
from typing import NamedTuple
from unicodedata import normalize

from pydantic import Field

from .contracts import ContractModel
from .document import ExtractedDocument, Heading, Paragraph, Position, Text


class _Marker(NamedTuple):
    level: int
    label: str
    declared_level: int | None = None

    def replaces(self, previous: _Marker) -> bool:
        # Use declared levels between typed headings. A raw sibling must
        # still close its predecessor when the PDF skips intermediate levels.
        if self.declared_level is not None and previous.declared_level is not None:
            return self.declared_level <= previous.declared_level
        return self.level <= previous.level


def _advance(stack: list[_Marker], marker: _Marker) -> None:
    """Replace the first matching level and all of its descendants."""
    for index, previous in enumerate(stack):
        if marker.replaces(previous):
            del stack[index:]
            break
    stack.append(marker)


_IDENTIFIER = r"(?:[1-9][0-9]*(?:\.[0-9]+)*[a-zđ]?|[ivxlcdm]+)"


def _prefix(name: str, identifier: str = _IDENTIFIER) -> re.Pattern[str]:
    return re.compile(rf"{name} ({identifier})(?=$|[ .:)–—-])", re.I)


# Vietnamese Mục and Tiểu mục group articles. Numbered clauses and lettered
# points subdivide them. Match OCR variants only in the heading prefix.
_HEADERS = (
    (_prefix(r"ch(?:ương|uong|ucrng)"), 1, "Chương"),
    (_prefix(r"ph[ụu] l(?:ục|uc|vc|ijc)", rf"{_IDENTIFIER}|[a-z]"), 1, "Phụ lục"),
    (_prefix(r"m[ụu]c"), 2, "Mục"),
    (_prefix(r"ti[ểe]u m[ụu]c"), 3, "Tiểu mục"),
    (_prefix(r"(?:[đd]i[ềe]u|[de]i(?:6|ii|i:|ij)u)"), 4, "Điều"),
    (_prefix(r"kho[ảa]n"), 5, "Khoản"),
    (_prefix(r"[đd]i[ểe]m", r"[a-zđ]"), 6, "Điểm"),
    (_prefix("chapter"), 1, "Chapter"),
    (_prefix("appendix", rf"{_IDENTIFIER}|[a-z]"), 1, "Appendix"),
    (_prefix("article"), 4, "Article"),
    (_prefix("section"), 5, "Section"),
    (_prefix("subsection", rf"{_IDENTIFIER}|\([a-z]\)|[a-z]"), 6, "Subsection"),
)
_DECISION = re.compile(r"quy[ếe]t [đde][ịi]nh:?", re.I)
_CLAUSE = re.compile(r"(?:\. *)?([1-9][0-9]?|l)[.)](?=[^0-9])")
_POINT = re.compile(r"(?:\. *)?([a-zđ])\)")
_DECIMAL = re.compile(r"([1-9][0-9]*(?:\.[0-9]+)+)\.?(?: |$)")


class _Correction(ContractModel, frozen=True):
    pdf_page: Position
    source_index: Position
    source_text: Text
    marker: Text | None


class _Transcriptions(ContractModel, frozen=True):
    pdf_sha256: str = Field(pattern=r"^[0-9a-f]{64}$")
    markers: tuple[_Correction, ...]


def _load_markers(
    pdf_path: str | Path | None, transcriptions: str | Path | None
) -> dict[tuple[int, int], _Correction]:
    if transcriptions is None:
        return {}
    if pdf_path is None:
        raise ValueError("section transcriptions require the source PDF")
    data = _Transcriptions.model_validate_json(Path(transcriptions).read_bytes())
    with Path(pdf_path).open("rb") as stream:
        if file_digest(stream, "sha256").hexdigest() != data.pdf_sha256:
            raise ValueError("section transcriptions belong to a different PDF")
    entries = {(item.pdf_page, item.source_index): item for item in data.markers}
    if len(entries) != len(data.markers):
        raise ValueError("duplicate section transcription")
    return entries


def _named_marker(text: str, heading: bool) -> _Marker | None:
    if _DECISION.fullmatch(text):
        return _Marker(1, "Quyết định")
    for pattern, level, label in _HEADERS:
        match = pattern.match(text)
        if not match:
            continue
        # A wrapped reference such as "Điều 4 của Quy chế này" is prose.
        tail = text[match.end():].strip()
        if tail and not heading and tail[0] not in ".:)–—-" and not tail[0].isupper():
            return None
        number = match[1].strip("()")
        if number.isalpha():
            number = number.lower() if label in ("Điểm", "Subsection") else number.upper()
        return _Marker(level, f"{label} {number}")
    return None


def _marker(source: str, block: Paragraph | Heading, stack: list[_Marker]) -> _Marker | None:
    text = normalize("NFC", " ".join(source.split()))
    named = _named_marker(text, isinstance(block, Heading))
    declared = block.level if isinstance(block, Heading) else None
    if named:
        return _Marker(named.level, named.label, declared)
    if declared:
        return _Marker(declared, text, declared)

    if match := _DECIMAL.match(text):
        # Only nest a decimal heading under its own parent. Standalone
        # decimal values in the regulations often denote scores.
        parent = match[1].rsplit(".", 1)[0]
        for item in reversed(stack):
            if item.label in (parent, f"Khoản {parent}", f"Section {parent}"):
                if isinstance(block, Heading) or text[match.end():][:1].isupper():
                    return _Marker(item.level + 1, match[1])
                break
    # Bare list markers need a structural parent. A page number or a
    # decimal score must not start a new clause.
    if stack and (match := _CLAUSE.match(text)):
        number = "1" if match[1] == "l" else match[1]
        return _Marker(5, f"Khoản {number}")
    if stack and stack[-1].level >= 5 and (match := _POINT.match(text)):
        return _Marker(6, f"Điểm {match[1]}")
    if isinstance(block, Heading):
        return _Marker(1, text)
    return None


def identify_section_hierarchy(
    document: ExtractedDocument,
    *,
    pdf_path: str | Path | None = None,
    transcriptions: str | Path | None = None,
) -> ExtractedDocument:
    """Assign paths after reading order and table/formula grouping.

    Supply the PDF alongside optional reviewed marker transcriptions. Preserve
    block types because a marker and substantive text can share the same line.
    """
    entries = _load_markers(pdf_path, transcriptions)
    stack: list[_Marker] = []
    pages = []
    for page in document.pages:
        if pages and page.pdf_page != pages[-1].pdf_page + 1:
            stack.clear()
        blocks = []
        for block in page.blocks:
            correction = entries.pop((page.pdf_page, block.source_index), None)
            if correction and (
                not isinstance(block, Paragraph) or block.text != correction.source_text
            ):
                raise ValueError("section transcription does not match the source paragraph")
            source = correction.marker if correction else block.text
            if source is None:
                stack.clear()
            elif isinstance(block, (Heading, Paragraph)):
                marker = _marker(source, block, stack)
                if correction and marker is None:
                    raise ValueError("unrecognized section transcription")
                if marker:
                    _advance(stack, marker)
            path = " > ".join(item.label for item in stack) or "Root"
            blocks.append(block.model_copy(update={"section_path": path}))
        pages.append(page.model_copy(update={"blocks": tuple(blocks)}))
    if entries:
        raise ValueError("section transcription has no matching block")
    return document.model_copy(update={"pages": tuple(pages)})
