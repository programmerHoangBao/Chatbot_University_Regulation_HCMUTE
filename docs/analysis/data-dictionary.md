# Data dictionary

## Scope

This proposed logical dictionary describes the records exchanged by regulation ingestion and chat. It supports the [document processing workflow](document-processing-workflow.md), [regulation lookup workflow](regulation-lookup-workflow.md) and [functional requirements](../requirements/srs-functional-requirements.md). Physical table names, indexes and storage engines will be finalized during database design.

## Conventions

New UUID identifiers use UUIDv7. Preserve existing identifiers, including earlier UUID versions, on reads, updates and retries. `PK` identifies a primary key and `FK` a reference to another record. Foreign keys reuse the referenced identifier. Required fields cannot be null. Timestamps use UTC. Text values preserve Vietnamese Unicode. A nullable field may be absent when its value is unknown or does not apply.

## Document

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| document_id | UUID | Yes | PK for a regulation across editions. |
| title | text | Yes | Official document title. |
| reference_code | text | No | Published regulation number or other official reference. |
| active_version_id | UUID | No | FK to a validated version of this document. Null until a version is activated. |
| created_at | timestamp | Yes | Time the document record was created. |

## Document version

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| version_id | UUID | Yes | PK for one edition of a document. |
| document_id | UUID | Yes | FK to Document. |
| edition_label | text | No | Edition or revision label supplied with the PDF. |
| content_hash | text | Yes | Fingerprint of the PDF, unique within its document. |
| source_location | text | Yes | Reference to the stored PDF used for citation lookup. |
| state | enum | Yes | `staged`, `review`, `failed`, `validated` or `retired`. Only validated versions may become active. |
| created_at | timestamp | Yes | Time the version was first recorded. |

## Chunk

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| chunk_id | UUID | Yes | PK for a chunk in one document version. |
| version_id | UUID | Yes | FK to Document version. |
| ordinal | integer | Yes | Positive position in reading order, unique within the version. |
| content_type | enum | Yes | `paragraph`, `table`, `formula` or `mixed`. |
| text | text | Yes | Extracted content with necessary table headers or formula context. |
| section_path | text | Yes | Section and subsection hierarchy, with an explicit root label for unsectioned content. |
| source_spans | list of objects | Yes | Nonempty list of PDF page number and inclusive line start and end. Page and line values start at 1. |
| token_count | integer | Yes | Nonnegative count under the configured embedding tokenizer. |
| embedding | vector | No | Model output, absent until indexing succeeds. Dimensions must match the embedding model. |
| embedding_model | text | No | Model identifier associated with the stored vector. Required when a vector exists. |

## User

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| user_id | UUID | Yes | PK for a registered account or administrator. Casual users have no User record. |
| email | text | Yes | Account email, unique after normalization. |
| username | text | Yes | Display name. |
| avatar_url | text | No | Optional profile image reference. |
| user_type | enum | Yes | `registered` or `administrator`. |
| created_at | timestamp | Yes | Account creation time. |
| updated_at | timestamp | Yes | Last profile update time, no earlier than creation. |

## Session

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| session_id | UUID | Yes | PK for a conversation session. |
| user_id | UUID | No | FK to User for an account session. Null for a casual session. |
| user_type | enum | Yes | `casual`, `registered` or `administrator`. Administrator chat policy remains undecided. |
| token_allowance | integer | Yes | Session limit in tokens. Proposed values are 10,000 for casual and 50,000 for registered sessions. |
| created_at | timestamp | Yes | Session start time. |

## Message

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| message_id | UUID | Yes | PK for one conversation turn component. |
| session_id | UUID | Yes | FK to Session. |
| sequence | integer | Yes | Positive position, unique within the session. |
| role | enum | Yes | `user` or `assistant`. |
| content | text | Yes | Submitted text or available answer text. |
| state | enum | Yes | `complete`, `incomplete`, `insufficient_evidence` or `failed`. |
| created_at | timestamp | Yes | Time the message was recorded. |

## Citation

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| citation_id | UUID | Yes | PK for a source reference in an answer. |
| message_id | UUID | Yes | FK to the assistant Message. |
| chunk_id | UUID | Yes | FK to the supporting Chunk. Its version and source spans identify the PDF passage. |
| label | text | Yes | Reference label displayed in the answer, unique within the message. |

## Ingestion run

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| run_id | UUID | Yes | PK for a processing attempt. |
| version_id | UUID | Yes | FK to the version being processed. |
| state | enum | Yes | `running`, `completed`, `failed` or `review`. |
| diagnostics | JSON | No | Page issues and failed chunk identifiers for review or resumption. |
| started_at | timestamp | Yes | Start of the attempt. |
| finished_at | timestamp | No | End of the attempt when known. |

## Usage event

| Attribute | Type | Required | Meaning and rules |
| --- | --- | --- | --- |
| usage_id | UUID | Yes | PK for a recorded model operation. |
| session_id | UUID | No | FK to Session for chat operations. |
| run_id | UUID | No | FK to Ingestion run for indexing operations. Exactly one of session_id and run_id is set. |
| stage | enum | Yes | `index_embedding`, `query_embedding`, `rewriting` or `generation`. |
| model_id | text | Yes | Model used for the operation. |
| input_tokens | integer | No | Nonnegative provider-reported input count. Null when unavailable. |
| output_tokens | integer | No | Nonnegative provider-reported output count where applicable. Null when unavailable. |
| estimated_cost | decimal | No | Estimated charge in the configured currency when usage and rates are known. |
| currency | text | No | Currency code required when estimated_cost is present. |
| recorded_at | timestamp | Yes | Event time used for monthly reporting. |

## Relationships and validation

- A Document has many versions and at most one active version. Each version belongs to that document.
- A version has many chunks and ingestion runs. Unchanged content reuses the existing version and indexed chunks.
- A User may have many sessions. A Session contains ordered messages and may have many usage events.
- A Message may have many citations. A Chunk may support many citations. Preserve referenced versions for as long as citations must resolve.
- An Ingestion run may have many usage events. Indexing events contribute to monthly costs without consuming chat session allowances.
- Session totals aggregate available chat-stage token counts. Missing counts and costs remain unknown until reconciled. Retention periods, line numbering for PDFs without printed lines and administrator chat allowances remain open decisions.
