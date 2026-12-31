"""Check chunk boundaries and citations against positioned source fixtures."""

from uuid import UUID

import pytest

from hcmute_backend.chunk_validation import validate_chunks_for_indexing
from hcmute_backend.contracts import Chunk, ChunkContentType
from hcmute_backend.document import (
    BoundingBox,
    DocumentPage,
    ExtractedDocument,
    Formula,
    Paragraph,
    Table,
)
from hcmute_backend.formula_chunking import chunk_formulas
from hcmute_backend.identifiers import new_id
from hcmute_backend.paragraph_chunking import chunk_paragraphs
from hcmute_backend.source_lines import LineNumberingResult, assign_source_line_numbers
from hcmute_backend.table_chunking import chunk_tables

SECTION = "Chapter I > Article 1"


def _words(text: str) -> int:
    return len(text.split())


def _raw_page(pdf_page: int, *texts: str) -> DocumentPage:
    return DocumentPage(
        pdf_page=pdf_page,
        blocks=tuple(
            Paragraph(
                source_index=line,
                text=text,
                bbox=BoundingBox(x0=10, y0=800 - 20 * line, x1=300, y1=810 - 20 * line),
                section_path=SECTION,
            )
            for line, text in enumerate(texts, start=1)
        ),
    )


def _document(*pages: DocumentPage) -> ExtractedDocument:
    return ExtractedDocument(document_id=new_id(), version_id=new_id(), pages=pages)


def _check_batch(
    chunks: list[Chunk], numbered: LineNumberingResult, *, budget: int, start: int = 1
) -> None:
    assert [chunk.ordinal for chunk in chunks] == list(range(start, start + len(chunks)))
    assert all(0 < chunk.token_count == _words(chunk.text) <= budget for chunk in chunks)
    assert validate_chunks_for_indexing(
        [chunk.model_dump(mode="json") for chunk in chunks],
        max_tokens=budget,
        count_tokens=_words,
        source_maps=[numbered],
    ) == chunks


def _spans(chunk: Chunk) -> list[tuple[int, int, int]]:
    return [(span.pdf_page, span.line_start, span.line_end) for span in chunk.source_spans]


def test_short_sections_keep_their_own_text_and_citations() -> None:
    page = _raw_page(3, "Credit rules.", "Apply annually.", "Grading rules.")
    first, note, next_section = page.blocks
    section = "Chapter I > Article 2"
    page = page.model_copy(update={
        "blocks": (first, note, next_section.model_copy(update={"section_path": section})),
    })
    doc = _document(page)
    numbered = assign_source_line_numbers(doc, raw=doc)

    chunks = chunk_paragraphs(numbered.blocks, max_tokens=12, overlap_tokens=3, count_tokens=_words)

    assert [chunk.text for chunk in chunks] == [
        "Credit rules.\n\nApply annually.",
        "Grading rules.",
    ]
    assert [chunk.section_path for chunk in chunks] == [SECTION, section]
    assert [_spans(chunk) for chunk in chunks] == [[(3, 1, 1), (3, 2, 2)], [(3, 3, 3)]]
    _check_batch(chunks, numbered, budget=12)


@pytest.mark.parametrize(
    ("paragraph", "parts"),
    [
        (
            "Keep valid credits. Review course marks. Record final results.",
            ["Keep valid credits.", "Review course marks.", "Record final results."],
        ),
        ("one two three four five six seven", ["one two three", "four five six", "seven"]),
    ],
    ids=["sentences", "words"],
)
def test_oversized_paragraph_preserves_every_word_and_source(
    paragraph: str, parts: list[str]
) -> None:
    doc = _document(_raw_page(4, paragraph))
    numbered = assign_source_line_numbers(doc, raw=doc)

    chunks = chunk_paragraphs(numbered.blocks, max_tokens=4, overlap_tokens=1, count_tokens=_words)

    expected = [parts[0]]
    expected.extend(a.split()[-1] + "\n\n" + b for a, b in zip(parts, parts[1:]))
    assert [chunk.text for chunk in chunks] == expected
    assert all(chunk.content_type == ChunkContentType.PARAGRAPH for chunk in chunks)
    assert [_spans(chunk) for chunk in chunks] == [[(4, 1, 1)]] * len(parts)
    _check_batch(chunks, numbered, budget=4)


def test_multi_page_table_splits_with_page_local_headers_ids_and_spans() -> None:
    raw = _document(
        _raw_page(7, "Credit table", "Group | Count", "A | 10", "Page marker", "B | 20"),
        _raw_page(8, "Credit table", "Group | Count", "C | 30", "D | 40"),
    )
    pages = []
    table_ids: list[UUID] = []
    for page in raw.pages:
        caption, header, *body = (block for block in page.blocks if block.text != "Page marker")
        sources = (caption, header, *body)
        table = Table(
            source_index=6,
            text="\n".join(block.text for block in sources),
            section_path=SECTION,
            caption=caption.text,
            headers=("Group", "Count"),
            rows=tuple(tuple(line.text.split(" | ")) for line in body),
            source_block_ids=tuple(block.block_id for block in sources),
        )
        pages.append(page.model_copy(update={"blocks": (table,)}))
        table_ids.append(table.block_id)
    doc = raw.model_copy(update={"pages": tuple(pages)})
    numbered = assign_source_line_numbers(doc, raw=raw)

    chunks = chunk_tables(
        doc.iter_blocks(), numbered=numbered, max_tokens=8, count_tokens=_words, start_ordinal=6
    )

    assert [chunk.text for chunk in chunks] == [
        f"Credit table\nGroup | Count\n{row}" for row in ("A | 10", "B | 20", "C | 30", "D | 40")
    ]
    assert [chunk.table_id for chunk in chunks] == [table_ids[0]] * 2 + [table_ids[1]] * 2
    assert [_spans(chunk) for chunk in chunks] == [
        [(7, 1, 3), (7, 5, 5)],
        [(7, 1, 3), (7, 5, 5)],
        [(8, 1, 4)],
        [(8, 1, 4)],
    ]
    _check_batch(chunks, numbered, budget=8, start=6)


@pytest.fixture
def formula_document() -> tuple[ExtractedDocument, LineNumberingResult, DocumentPage]:
    page = _raw_page(
        9, "Apply this rule.", "S = a + b", "a is credits.", "b is bonus.", "Round after summing."
    )
    intro, expression, definition_a, definition_b, followup = page.blocks
    raw = _document(page)
    formula = Formula(
        source_index=6,
        section_path=SECTION,
        text=expression.text,
        definitions=(definition_a.text, definition_b.text),
        source_block_ids=tuple(
            block.block_id for block in (expression, definition_a, definition_b)
        ),
    )
    doc = raw.model_copy(update={
        "pages": (page.model_copy(update={"blocks": (intro, formula, followup)}),),
    })
    return doc, assign_source_line_numbers(doc, raw=raw), page


@pytest.mark.parametrize(
    ("budget", "first", "last", "spans"),
    [
        (11, 2, 4, [(9, 2, 4)]),
        (14, 1, 4, [(9, 1, 1), (9, 2, 4)]),
        (17, 1, 5, [(9, 1, 1), (9, 2, 4), (9, 5, 5)]),
    ],
    ids=["definitions-only", "with-introduction", "with-both-neighbors"],
)
def test_formula_keeps_definitions_and_only_cites_included_context(
    formula_document: tuple[ExtractedDocument, LineNumberingResult, DocumentPage],
    budget: int,
    first: int,
    last: int,
    spans: list[tuple[int, int, int]],
) -> None:
    doc, numbered, page = formula_document

    chunks = chunk_formulas(
        doc.iter_blocks(), numbered=numbered, max_tokens=budget, count_tokens=_words
    )

    chunk, = chunks
    assert chunk.content_type == ChunkContentType.FORMULA
    expected = ["S = a + b\na is credits.\nb is bonus."]
    if first == 1:
        expected.insert(0, "Apply this rule.")
    if last == 5:
        expected.append("Round after summing.")
    assert chunk.text == "\n\n".join(expected)
    assert chunk.source_block_ids == tuple(block.block_id for block in page.blocks[first - 1 : last])
    assert _spans(chunk) == spans
    _check_batch(chunks, numbered, budget=budget)


def test_formula_that_cannot_fit_fails_before_emitting_a_partial_chunk(
    formula_document: tuple[ExtractedDocument, LineNumberingResult, DocumentPage],
) -> None:
    doc, numbered, _ = formula_document

    with pytest.raises(ValueError, match="with its definitions exceeds max_tokens"):
        chunk_formulas(doc.iter_blocks(), numbered=numbered, max_tokens=10, count_tokens=_words)
