"""Verify exact cosine ordering and metadata against a local pgvector database."""

import argparse
import json
import os
from math import dist, hypot, isclose

from dotenv import load_dotenv
from sqlalchemy import Connection, create_engine, make_url, text

from hcmute_backend.contracts import Chunk, ChunkContentType, SourceSpan
from hcmute_backend.identifiers import new_id
from hcmute_backend.vector_store import VECTOR_DIMENSIONS, read_chunk_metadata, write_chunk_metadata

_TITLE = "Tài liệu mẫu kiểm tra tìm kiếm"
_SOURCE = "synthetic://vector-search-fixture.pdf"
_CONTENT = (
    "Sinh viên đăng ký học phần trên cổng thử nghiệm.",
    "Lịch thi kết thúc học phần có trong bảng thử nghiệm.",
    "Xem lịch thi và kế hoạch đăng ký học phần.",
)
_VECTORS = ((7, 0, 1), (0, 5, 1), (1, 1, 1))
_QUERIES = (
    ("Em đăng ký học phần ở đâu?", (2, 0, 0), (1, 3, 2)),
    ("Lịch thi kết thúc học phần ở đâu?", (0, 3, 0), (2, 3, 1)),
)
_SEARCH = text("""
    SELECT c.chunk_id, d.title, v.source_location,
           e.embedding <=> CAST(:query_vector AS vector) AS distance
    FROM documents AS d
    JOIN document_versions AS v
      ON v.version_id = d.active_version_id AND v.document_id = d.document_id
    JOIN chunks AS c ON c.version_id = v.version_id
    JOIN chunk_embeddings AS e
      ON e.chunk_id = c.chunk_id AND e.model_id = v.embedding_model_id
    WHERE d.document_id = :document_id AND v.state = 'validated'
    ORDER BY distance, c.ordinal
""")
_INSERT_VERSION = text("""
    INSERT INTO document_versions
        (version_id, document_id, content_hash, source_location, state, embedding_model_id)
    VALUES (:version_id, :document_id, :content_hash, :source, :state, :model_id)
""")
_INSERT_VECTOR = text("""
    INSERT INTO chunk_embeddings (chunk_id, model_id, embedding)
    VALUES (:chunk_id, :model_id, CAST(:vector AS vector))
""")


def _vector(components: tuple[int, int, int]) -> str:
    return json.dumps([*components, *([0] * (VECTOR_DIMENSIONS - len(components)))])


def _seed(connection: Connection) -> list[Chunk]:
    document_id, active_id, retired_id = new_id(), new_id(), new_id()
    model_id = f"synthetic-{document_id}"
    other_model_id = f"{model_id}-other"
    connection.execute(
        text("INSERT INTO embedding_models (model_id, dimensions) VALUES (:id, :dimensions)"),
        [{"id": identifier, "dimensions": VECTOR_DIMENSIONS} for identifier in (model_id, other_model_id)],
    )
    connection.execute(
        text("INSERT INTO documents (document_id, title) VALUES (:id, :title)"),
        {"id": document_id, "title": _TITLE},
    )
    connection.execute(
        _INSERT_VERSION,
        [
            {
                "version_id": version_id,
                "document_id": document_id,
                "content_hash": state,
                "source": _SOURCE,
                "state": state,
                "model_id": model_id,
            }
            for version_id, state in ((active_id, "validated"), (retired_id, "retired"))
        ],
    )
    connection.execute(
        text("UPDATE documents SET active_version_id = :version_id WHERE document_id = :id"),
        {"id": document_id, "version_id": active_id},
    )
    chunks = []
    for ordinal, (content, components) in enumerate(zip(_CONTENT, _VECTORS, strict=True), start=1):
        section = f"Mẫu thử nghiệm > Mục {ordinal}"
        is_table = ordinal == 2
        spans = [
            SourceSpan(pdf_page=ordinal, line_start=4, line_end=5, section_path=section),
        ]
        if is_table:
            spans.append(
                SourceSpan(pdf_page=ordinal + 1, line_start=1, line_end=2, section_path=section)
            )
        chunk = Chunk(
            document_id=document_id,
            version_id=active_id,
            ordinal=ordinal,
            content_type=ChunkContentType.TABLE if is_table else ChunkContentType.PARAGRAPH,
            table_id=new_id() if is_table else None,
            source_block_ids=tuple(new_id() for _ in spans),
            text=content,
            section_path=section,
            source_spans=spans,
            token_count=len(content.split()),  # Fixture metadata only.
        )
        write_chunk_metadata(connection, chunk)
        connection.execute(
            _INSERT_VECTOR,
            {"chunk_id": chunk.chunk_id, "model_id": model_id, "vector": _vector(components)},
        )
        chunks.append(chunk)

    # Both distractors would outrank the expected first hit for one query.
    retired = chunks[0].model_copy(update={"chunk_id": new_id(), "version_id": retired_id})
    write_chunk_metadata(connection, retired)
    connection.execute(
        _INSERT_VECTOR,
        [
            dict(chunk_id=retired.chunk_id, model_id=model_id, vector=_vector((1, 0, 0))),
            dict(chunk_id=chunks[2].chunk_id, model_id=other_model_id, vector=_vector((0, 1, 0))),
        ],
    )
    return chunks


def verify(connection: Connection) -> list[str]:
    """Return the observed query orders after checking exact search and provenance."""
    connection.execute(text("SET LOCAL enable_indexscan TO off"))
    chunks = _seed(connection)
    lines = []
    for query, components, expected_order in _QUERIES:
        rows = connection.execute(
            _SEARCH, {"document_id": chunks[0].document_id, "query_vector": _vector(components)}
        ).all()
        expected = [chunks[ordinal - 1] for ordinal in expected_order]
        actual_ids = [row.chunk_id for row in rows]
        if actual_ids != [chunk.chunk_id for chunk in expected]:
            raise AssertionError(f"Unexpected cosine ordering for {query!r}: {actual_ids}")
        unit_query = tuple(value / hypot(*components) for value in components)
        for row, chunk in zip(rows, expected, strict=True):
            vector = _VECTORS[chunk.ordinal - 1]
            # Squared Euclidean distance between unit vectors is twice cosine distance.
            unit_vector = tuple(value / hypot(*vector) for value in vector)
            expected_distance = dist(unit_query, unit_vector) ** 2 / 2
            if not isclose(row.distance, expected_distance, abs_tol=1e-6):
                raise AssertionError(
                    f"Unexpected cosine distance for {query!r}, chunk {chunk.ordinal}: "
                    f"expected {expected_distance}, got {row.distance}"
                )
            if (row.title, row.source_location) != (_TITLE, _SOURCE):
                raise AssertionError(f"Document metadata round trip failed for chunk {row.chunk_id}")
            if read_chunk_metadata(connection, row.chunk_id) != chunk:
                raise AssertionError(f"Metadata round trip failed for chunk {row.chunk_id}")
        ranking = " > ".join(
            f"Mục {chunk.ordinal} ({row.distance:.6f})" for row, chunk in zip(rows, expected, strict=True)
        )
        lines.append(f"{query} {ranking}")
    return lines


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--env-file", help="Load settings from a local dotenv file")
    args = parser.parse_args()
    if args.env_file and not load_dotenv(args.env_file):
        parser.error("The specified dotenv file is missing or empty")
    database_url = os.environ.get("HCMUTE_DATABASE_URL")
    if not database_url:
        parser.error("Set HCMUTE_DATABASE_URL to a local PostgreSQL database with the baseline schema")
    url = make_url(database_url)
    if url.drivername not in {"postgresql", "postgresql+psycopg"}:
        parser.error("Use postgresql:// or postgresql+psycopg:// for HCMUTE_DATABASE_URL")
    engine = create_engine(url.set(drivername="postgresql+psycopg"))
    try:
        with engine.connect() as connection:
            # Closing a connection without committing rolls back the entire fixture.
            lines = verify(connection)
    finally:
        engine.dispose()
    print("\n".join(lines))
    print("Exact similarity ordering and metadata round trips verified. Fixture rolled back.")


if __name__ == "__main__":
    main()
