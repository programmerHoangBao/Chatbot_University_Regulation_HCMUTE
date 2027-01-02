# Design consistency review

## Scope and result

Reviewed the proposed [SAD](software-architecture.md), [database design](database-schema.md), [ERD](entity-relationship-diagram.md), [SQL schema](database/schema.sql), [API contract](api-contract.md), [chat design](chat-interface-design.md) and [account and administrator screens](account-and-admin-interface-design.md) against the [functional SRS](../requirements/srs-functional-requirements.md), [quality SRS](../requirements/srs-quality-requirements.md) and [use case specifications](../requirements/use-case-specifications.md). The [analysis traceability matrix](../analysis/requirements-traceability.md) provides the workflow references.

The baseline covers the main workflows at design level. The decisions below remain open or need clarification before the affected implementation is finalized. This review checks document consistency. Runtime behavior, performance and acceptance targets have not been tested.

## Functional coverage

| SRS | Use cases or flow | Design evidence | Review result |
| --- | --- | --- | --- |
| FR-001–004 | Document ingestion | SAD ingestion flow, version and span tables, ingestion API | Intake, extraction order, source spans and review diagnostics are represented. PDF line convention and unreadable-page handling need a final decision. |
| FR-005–008 | Document ingestion | SAD worker, chunks and embeddings, ingestion run API | Chunk context, vectors, unchanged versions and resumption are represented. Verify live output dimensions and the persisted progress needed to resume batches. |
| FR-009–011 | UC-001, UC-004, UC-005 | SAD chat sequence, sessions and messages, chat API | Session creation, ordered history, rewriting and original-question fallback are covered. Context selection limits need configuration. |
| FR-012–014 | UC-001, UC-004 | SAD retrieval flow, active versions and vector tables, chat response states | Top-K selection, source metadata and insufficient evidence are covered. Establish retrieval and evidence thresholds with labeled data. |
| FR-015–017 | UC-001, UC-004, UC-005 | Chat API event contract, citations and spans, chat wireframe | Vietnamese answers, citations and terminal stream states are represented. Align citation delivery timing as noted below. |
| FR-018–020 | UC-002, UC-003, UC-005, UC-007 | Account and history screens, users and sessions, account and history routes | Registration, profile updates and ordered history are covered. Account confirmation and history display details remain open. |
| FR-021–022 | UC-001–007 | Chat, account and dashboard wireframes, API error states | Vietnamese product labels and representative loading, empty, failure and quota states are covered. Verify accessibility and field feedback in the implemented interface. |
| FR-023–025 | UC-001, UC-004 | Usage events, session allowances, chat API and wireframes | Stage counts and the 10,000 and 50,000 token limits are represented. Concurrent accounting and unknown counts need an implementation decision. |
| FR-026–028 | UC-006 | Monthly usage route and schema, usage events, administrator wireframe | Monthly stage totals, estimated costs and empty months are covered. Define reporting boundaries and missing-value handling consistently. |
| FR-029–030 | Model processing | SAD model adapter and configuration, usage events | Limits, output caps and optional caching are described. Confirm provider capabilities, settings and pricing. |
| FR-031–032 | Evaluation workflow | SAD evaluation runner and [evaluation flow](../analysis/supplemental-workflows.md) | Ranking, accuracy, faithfulness and citation support are planned. Dataset and report formats and storage remain to be chosen. |

## Quality coverage

| SRS | Design response and verification still required |
| --- | --- |
| NFR-001–003 | Streaming and separated worker design support the latency and concurrency goals. Measure first fragment and completion over the proposed 100-request workload and run 10 concurrent sessions. Report simulated and live provider results separately. |
| NFR-004–006 | Terminal states and staged ingestion provide recovery paths. Run controlled failure, interrupted stream and resumed ingestion cases, checking the proposed 99% success target and unchanged chunk identities. |
| NFR-007–009 | Vietnamese wireframes cover navigation and states. Verify keyboard access and conduct the proposed five-participant source lookup exercise after implementation. |
| NFR-010–012 | Component tests, installation instructions and configurable model settings are planned. Verify test coverage, clean setup and configuration changes during delivery. |
| NFR-013–015 | Versioned spans, usage events and ordered messages provide the required records. Sample 50 cited claims, reconcile session and monthly totals and compare saved versus reopened messages. |

## Decisions and unresolved dependencies

| ID | Finding | Decision or next action |
| --- | --- | --- |
| D-01 | Source line references for PDFs without printed line numbers are not finalized. | Select a reproducible per-version line convention and validate it on paragraphs, tables and formulas. Retain cited versions for the agreed period. |
| D-02 | The logical dictionary lists running, completed, failed and review ingestion states. SQL and the API also include queued, and the SQL permits a missing start time. | Update the logical dictionary during implementation to include queued runs and nullable start time. Define how completed batches are recorded for resumption. |
| D-03 | The proposed SQL and the Gemini embedding adapter require 1,536 dimensions. Model availability, limits, prices and cache support depend on the selected provider configuration. | Verify live model availability and dimensions before ingestion. Benchmark ranking and latency on the actual corpus and configure rates and limits per environment. |
| D-04 | The API exposes paginated sessions and ordered messages, while history previews use short conversation titles. | Decide whether titles are stored and added to the session response or derived from the first question. Confirm how the list obtains the title without loading every conversation. |
| D-05 | Account screens show profile fields while FR-018 verification also calls for creation and update timestamps. | Include timestamps in the profile display or agree on their presentation. The account confirmation method remains an open integration decision. |
| D-06 | The SAD illustrates citations at completion while the API allows citation events before the terminal event. | Adopt the API event order for the client and update the sequence description. Check interrupted streams with partial citations. |
| D-07 | Monthly usage uses event times and nullable counts and costs. The dashboard examples use USD and the database notes propose UTC boundaries. | Confirm UTC month boundaries and currency handling. Do not combine different currencies or treat unknown counts and prices as zero. |
| D-08 | Allowance reconciliation for overlapping requests and unavailable usage is not specified in detail. | Define the accounting and reconciliation rules, then test below, at and above each allowance with overlapping and interrupted requests. |
| D-09 | Administrator chat, its allowance, conversation retention and transfer of casual history after registration remain undecided. | Confirm scope and retention with the project owner before implementing these behaviors. Keep the documented administrator dashboard separate from undecided chat behavior. |
| D-10 | Evaluation storage, the initial official PDF editions, hosting and acceptance thresholds remain proposed. | Select a versioned corpus and labeled dataset, define report artifacts, choose hosting and approve workload and success criteria before release evaluation. |
| D-11 | A citation row can identify one span or leave its span unspecified, while the API returns an array of spans. | Define how the response expands a chunk reference into ordered spans and how a specific span is selected. Verify cross-page citations against the stored version. |

## Review disposition

Use the proposed architecture and contracts as the implementation baseline subject to the decisions above. Recheck the affected SRS IDs and use cases when a decision changes. The business and quality targets remain proposals until measured and reviewed.
