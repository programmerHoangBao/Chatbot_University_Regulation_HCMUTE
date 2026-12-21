# System analysis traceability

## Scope and references

This matrix maps the proposed [functional SRS](../requirements/srs-functional-requirements.md) and [quality SRS](../requirements/srs-quality-requirements.md) to analysis artifacts and logical data elements. Coverage means the design path is described or a verification method is identified. It does not mean the application has been implemented or tested.

Artifact references use these links throughout the matrix.

- [Ingestion](document-processing-workflow.md) describes PDF processing and index activation.
- [Chat](regulation-lookup-workflow.md) describes contextual lookup and citation handling.
- [Sequences](sequence-diagrams.md) show component interactions for chat and ingestion.
- [Activities](activity-diagrams.md) show decision paths for chat and ingestion.
- [Use cases](use-case-diagram.md) show actor participation for UC-001 through UC-007.
- [Supplemental flows](supplemental-workflows.md) cover account and history, monthly usage and evaluation.
- [Dictionary](data-dictionary.md) defines the logical records and their attributes.

## Functional requirements

| SRS ID | Analysis coverage | Data elements |
| --- | --- | --- |
| FR-001 | Ingestion intake and version identity | Document, Document version |
| FR-002 | Ingestion extraction and reading order | Chunk.text, Chunk.content_type |
| FR-003 | Ingestion source locations | Chunk.section_path, Chunk.source_spans |
| FR-004 | Ingestion review and failure paths | Ingestion run.diagnostics, Ingestion run.state |
| FR-005 | Ingestion contextual splitting and validation | Chunk.text, Chunk.token_count, Chunk.source_spans |
| FR-006 | Ingestion embedding and storage | Chunk.embedding, Chunk.embedding_model |
| FR-007 | Ingestion unchanged and revised content paths | Document version.content_hash, Chunk.version_id |
| FR-008 | Ingestion resume and failure reporting | Ingestion run.state, Ingestion run.diagnostics |
| FR-009 | Chat session creation and continuation | Session.session_id, Session.user_type |
| FR-010 | Chat history and contextual query preparation | Message.sequence, Message.content, Session |
| FR-011 | Chat rewrite fallback | Message.content, Usage event.stage |
| FR-012 | Chat embedding and Top-K retrieval | Chunk.embedding, Chunk.text |
| FR-013 | Chat passage selection and source references | Chunk.section_path, Chunk.source_spans, Document version |
| FR-014 | Chat insufficient-evidence path | Message.state |
| FR-015 | Chat grounded Vietnamese answer | Message.content, Chunk.text |
| FR-016 | Chat citation resolution and display | Citation, Chunk.source_spans, Document version.source_location |
| FR-017 | Sequences and chat streaming and interruption | Message.state, Message.content, Citation |
| FR-018 | Supplemental account registration and login, UC-002 and UC-003 | User |
| FR-019 | Supplemental profile update, UC-007 | User.username, User.avatar_url, User.updated_at |
| FR-020 | Supplemental history listing and reopening, UC-005 | Session.user_id, Message.sequence, Citation |
| FR-021 | Chat and supplemental interface flows in Vietnamese | Session, Message, Citation, User, Usage event |
| FR-022 | Chat, ingestion and supplemental error paths | Message.state, Ingestion run.diagnostics |
| FR-023 | Chat and ingestion usage recording | Usage event.stage, input_tokens, output_tokens |
| FR-024 | Chat allowance check before model work | Session.token_allowance, Usage event |
| FR-025 | Chat remaining allowance display | Session.token_allowance, Usage event |
| FR-026 | Supplemental monthly usage aggregation, UC-006 | Usage event.recorded_at, stage, input_tokens, output_tokens |
| FR-027 | Supplemental monthly cost calculation | Usage event.estimated_cost, currency, model_id |
| FR-028 | Supplemental empty-month state | Usage event.recorded_at |
| FR-029 | Ingestion and chat provider limit paths, supplemental evaluation reporting | Usage event, Ingestion run.diagnostics |
| FR-030 | Supplemental model processing notes for supported prompt caching | Usage event.model_id, stage |
| FR-031 | Supplemental evaluation run compares ranked passages with labels | Chunk.chunk_id, Chunk.version_id |
| FR-032 | Supplemental evaluation run assesses answers and citation support | Message, Citation, Chunk |

## Quality requirements

| SRS IDs | Analysis coverage and verification to perform |
| --- | --- |
| NFR-001, NFR-002 | Measure chat time to first fragment and completion with the SRS reference workload. Record provider and application time separately. |
| NFR-003, NFR-004 | Run concurrent and controlled request workloads against the chat flow. Compare session messages and report success rates. |
| NFR-005 | Exercise chat and supplemental failure paths and inspect displayed and recorded terminal states. |
| NFR-006 | Interrupt and resume ingestion. Compare chunk identities and counts with an uninterrupted run. |
| NFR-007, NFR-008, NFR-009 | Review Vietnamese states and keyboard navigation across chat and supplemental screens. Observe participants locating a cited passage. |
| NFR-010 | Check automated cases for extraction, chunking, retrieval, quota and citation behavior described by the workflows. |
| NFR-011, NFR-012 | Verify installation instructions and configurable model settings when implementation and deployment documents exist. |
| NFR-013 | Sample cited claims and resolve Citation through Chunk and Document version to the source PDF. |
| NFR-014 | Reconcile session and monthly totals against Usage event records, including incomplete responses. |
| NFR-015 | Save and reopen a conversation in the supplemental history flow. Compare Message.sequence and content. |

## Gaps resolved and decisions remaining

| Finding | Resolution or next decision |
| --- | --- |
| Profile updates lacked a diagram path. | Added UC-007 to the use case diagram and supplemental account flow, including validation and save failure. |
| Registration, login and history were absent from the chat sequence. | Added supplemental navigation and history paths, with continuation into chat. |
| Monthly reporting lacked a process flow. | Added the month selection, aggregation, missing data and empty state paths. |
| Evaluation requirements lacked an operational flow. | Added a labeled retrieval and answer evaluation flow. Dataset and report storage remain to be designed. |
| Provider limits and caching are configuration dependent. | Recorded processing considerations in the supplemental flows. Confirm supported settings and rates before deployment. |
| Administrator chat, retention and PDF line numbering remain undecided. | Carry these decisions into system design. Confirm whether casual history transfers after registration and how long cited versions remain available. |


The [requirements coverage review](../requirements/requirements-coverage-review.md) records the candidate baseline and acceptance decisions. Update this matrix when requirement IDs, data definitions or workflows change.
