# Document processing workflow

## Purpose and scope

This proposed business process converts supplied HCMUTE regulation PDFs into versioned, searchable chunks with traceable source references. It covers intake, extraction, chunking, indexing, validation and document revision.

The process supports [FR-001 through FR-008](../requirements/srs-functional-requirements.md) and [NFR-006 and NFR-013](../requirements/srs-quality-requirements.md). It supplies the document context used in regulation lookup.

## Participants and inputs

| Participant | Responsibility |
| --- | --- |
| Project operator | Supplies official PDFs and reviews ambiguous extraction or revision decisions. This is an internal processing activity. |
| Processing service | Extracts content, creates chunks, coordinates embedding and records processing results. |
| Model provider | Returns embeddings and available token usage for submitted chunks. |
| Document and vector store | Retains document versions, chunk metadata, vectors and processing status. |

Intake requires the PDF, its document identity and available edition information. The processing configuration supplies chunk limits, embedding model settings and provider request limits.

## Business process flow

```mermaid
flowchart TD
    A[Receive official PDF] --> B{Valid and changed}
    B -->|Invalid| C[Record intake failure]
    B -->|Unchanged| D[Reuse existing index]
    B -->|New or revised| E[Extract ordered content and source spans]
    E --> F{Extraction usable}
    F -->|No| G[Record page issues for review]
    F -->|Yes| H[Create contextual chunks]
    H --> I{Metadata and size valid}
    I -->|No| J[Record chunk issues]
    I -->|Yes| K[Generate embeddings within limits]
    K --> L{All required chunks indexed}
    L -->|No| M[Record failures and resume later]
    L -->|Yes| N[Validate index and activate version]
```

## Process steps

| Step | Activity and decision | Input | Output |
| --- | --- | --- | --- |
| 1 | Check that the PDF can be opened and identify its document and edition. Compare its content fingerprint with existing versions. | PDF, document identity, edition information | New or revised processing record, unchanged result, or intake failure |
| 2 | Extract text and layout in reading order. Preserve headings, paragraphs, table headers and rows, formulas and nearby definitions. Identify pages with insufficient text. | PDF pages and layout | Ordered content blocks and page diagnostics |
| 3 | Associate blocks with sections and subsections. Record PDF page numbers and reproducible line spans, using page layout when printed line numbers are absent. | Ordered blocks and headings | Source references tied to the document version |
| 4 | Split blocks into token-bounded chunks. Keep table headers with rows and formulas with their definitions. Apply limited overlap where useful. | Blocks, source spans, chunk limits | Chunks with stable identifiers and source metadata |
| 5 | Validate chunk sizes, required metadata and identifier uniqueness. Send valid chunks for embedding within configured request limits. | Validated chunks and model configuration | Embedding vectors, usage counts and per-chunk processing results |
| 6 | Store vectors with their chunk records. Reconcile expected and indexed chunk counts and sample source references against the PDF. | Chunk records, vectors and diagnostics | Validated index or a list of issues requiring review |
| 7 | Make the validated version available for retrieval. Record the result and retain the previous version until the revision policy is satisfied. | Validated version and previous version reference | Active document version and processing summary |

## Decisions and exception paths

| Condition | Handling | Result |
| --- | --- | --- |
| PDF is unreadable or identity is missing | Record the intake problem and request corrected input. | No new index is activated. |
| PDF matches an indexed version | Reuse the existing index and record the unchanged result. | No duplicate chunks are created. |
| Page is scanned or extraction is ambiguous | Flag the page for optional text recognition or manual review. Recheck the extracted content and source spans. | Hold the affected version until the issue is resolved. |
| Table, formula or source span cannot be preserved | Record the affected block and review its extraction or chunk boundaries. | Invalid chunks are excluded from indexing until corrected. |
| Chunk exceeds the embedding input limit | Split it while preserving necessary context and source references. | Revalidate the resulting chunks. |
| Provider limit or temporary failure interrupts embedding | Record completed and failed chunk IDs, usage and the retry state. Resume within configured limits. | Previously completed chunks are reused. |
| Vector storage or validation fails | Record the failed stage and keep the previous validated version available. | The new version remains inactive until validation succeeds. |
| Revised PDF changes existing sections | Process the new version, compare its chunks and validate its citations before activation. | Retrieval uses the selected validated version. |

## Data and traceability

Each chunk needs a document identity, version, chunk identifier, content type, text, section hierarchy, PDF page and line span. Store the vector alongside the chunk reference and record the embedding model configuration. Processing records should distinguish completed, failed and review-needed items.

Document embedding usage contributes to indexing cost reporting. Keep it distinguishable from query embedding usage in a chat session.

## Open decisions

- Confirm the initial document editions and how revised or withdrawn regulations are identified.
- Confirm the line numbering convention for pages without printed line numbers.
- Select the text recognition and manual review process for scanned or ambiguous pages.
- Confirm how long previous document versions remain available for citation lookup.
