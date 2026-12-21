# SRS functional requirements

## Scope and references

This section specifies the functional behavior of the HCMUTE University Regulations Chatbot. It is a proposed requirements baseline for review. See the [system scope](brd-system-scope.md), [business objectives](brd-business-objectives.md) and [stakeholder definitions](stakeholders-and-users.md).

Each requirement has a stable ID and a verification condition. Quality targets and measurement methods are described in the business objectives and will be refined in the quality requirements.

## User and feature matrix

| Feature | Casual user | Registered user | Administrator |
| --- | --- | --- | --- |
| Ask regulation questions and view citations | Yes | Yes | To be decided |
| Continue the current conversation | Yes | Yes | To be decided |
| Register and log in by email | Can register or log in | Can log in | Account workflow to be confirmed |
| View and update profile | No account | Yes | To be decided |
| Reopen saved conversation history | No account history | Yes | To be decided |
| Session token allowance | 10,000 | 50,000 | To be decided |
| Monthly usage and estimated cost dashboard | No | No | Yes |

The matrix describes product features. Administrator chat behavior and account details require a separate decision.

## Document processing and indexing

| ID | Requirement | Verification condition |
| --- | --- | --- |
| FR-001 | The system shall accept supplied regulation PDFs and record each document's identity and version. | A processed document can be identified by its document and version references. |
| FR-002 | The system shall extract paragraphs, headings, tables and mathematical formulas in document reading order. | Representative pages retain their text, table headers and formula context in the extracted representation. |
| FR-003 | The system shall preserve section and subsection identifiers, PDF page numbers and reproducible line references for extracted content. | A sampled extracted passage can be located on the corresponding PDF page using its recorded references. |
| FR-004 | The system shall report unreadable pages and ambiguous extraction for review. | An unreadable page produces a diagnostic with its document and page reference. |
| FR-005 | The system shall split content into token-bounded chunks while preserving paragraph, table and formula context. | Sample chunks retain source spans and required table headers or formula definitions. |
| FR-006 | The system shall generate embeddings using the configured embedding model and store vectors with chunk metadata. | Indexed chunks can be retrieved with their vectors and source references. |
| FR-007 | The system shall support reprocessing a revised document and avoid duplicate records for unchanged content. | Repeating ingestion preserves one current record per unchanged chunk and distinguishes revised content. |
| FR-008 | The system shall report indexing progress and failed chunks so an interrupted ingestion can be reviewed and resumed. | A failed ingestion exposes its failed items and a later run can process them. |

## Conversation and retrieval

| ID | Requirement | Verification condition |
| --- | --- | --- |
| FR-009 | The system shall create a conversation session for a casual or registered user. | A new session has a distinct identifier and the applicable user type. |
| FR-010 | The system shall retain messages in conversation order and use relevant prior turns to rewrite follow-up questions as standalone queries. | A follow-up with an omitted subject resolves to the subject in the earlier turn. |
| FR-011 | The system shall use the original question when rewriting produces no usable query and report the fallback internally. | A rewriting failure does not prevent retrieval using the original question. |
| FR-012 | The system shall embed the standalone query and retrieve the Top-K relevant chunks from the vector store. | Results are ranked by relevance and contain no more than the configured K chunks. |
| FR-013 | The system shall preserve source metadata when ranking and preparing context for answer generation. | Every selected chunk has a resolvable document, section, page and line reference. |
| FR-014 | The system shall handle empty retrieval results and questions unsupported by the available regulations. | The response explains that evidence is insufficient and avoids presenting unsupported claims as regulation. |

## Answer generation

| ID | Requirement | Verification condition |
| --- | --- | --- |
| FR-015 | The system shall generate Vietnamese answers from the retrieved regulation context using the configured answer model. | An answerable test question produces an answer consistent with the supplied passages. |
| FR-016 | The system shall associate relevant answer claims with citations containing the document section or subsection, PDF page and line span. | Each displayed citation resolves to the supporting source passage. |
| FR-017 | The system shall stream answer text and communicate completion or failure to the client. | A completed stream displays the answer and citations, and an interrupted stream shows an incomplete state. |

## Accounts and interface

| ID | Requirement | Verification condition |
| --- | --- | --- |
| FR-018 | The system shall allow registration and login using email and store the email, username, avatar URL, creation date and last update date for each account. | A registered account shows the recorded profile fields and timestamps. |
| FR-019 | The system shall allow registered users to view and update profile information. | A valid profile update is displayed and the update timestamp changes. |
| FR-020 | The system shall let registered users list and reopen their saved conversations. | Selecting a saved conversation displays its messages in order. |
| FR-021 | The interface shall default to Vietnamese and display chat, citations, session usage and applicable account views. | The main screens show Vietnamese labels and render the relevant response and usage states. |
| FR-022 | The interface shall show actionable messages for invalid input, unavailable services and exhausted session allowances. | Representative failures display a clear message and allow recovery where applicable. |

## Usage and administration

| ID | Requirement | Verification condition |
| --- | --- | --- |
| FR-023 | The system shall record embedding input tokens, rewriting input and output tokens, and generation input and output tokens. | Recorded stage totals match the usage returned for the tested requests. |
| FR-024 | The system shall enforce a 10,000-token allowance for casual sessions and a 50,000-token allowance for registered sessions. | Requests at the limit receive an exhaustion response and concurrent requests do not bypass the allowance. |
| FR-025 | The system shall show used and remaining tokens for the current chat session. | Displayed totals reconcile with recorded session usage. |
| FR-026 | The system shall provide administrators with monthly token totals by processing stage. | A selected month displays embedding input, rewriting input and output, and generation input and output separately. |
| FR-027 | The system shall show estimated monthly API costs for indexing, rewriting and generation using configured model rates. | Stage costs reconcile with recorded usage and the rates used for the estimate. |
| FR-028 | The system shall show an empty state for months without recorded usage. | Selecting a month with no events displays the corresponding empty state. |

## Processing controls and evaluation

| ID | Requirement | Verification condition |
| --- | --- | --- |
| FR-029 | The system shall apply configured model input, output and request limits and report when a provider limit delays or prevents processing. | A simulated limit produces the documented wait or failure state. |
| FR-030 | The system shall reuse eligible cached prompt content where the selected model supports caching. | Supported requests reuse eligible content and unsupported requests continue without caching. |
| FR-031 | The project shall evaluate retrieval against labeled relevant passages and report ranking metrics. | A versioned evaluation run produces results for the chosen Top-K settings. |
| FR-032 | The project shall evaluate answer accuracy, faithfulness and citation support against labeled questions. | The evaluation report records results and identifies unsupported claims. |

## Traceability and open decisions

| Business objective | Functional requirements |
| --- | --- |
| BO-01 Faster regulation lookup | FR-009, FR-012, FR-015, FR-017 |
| BO-02 Verifiable answers | FR-002, FR-003, FR-013, FR-014, FR-016, FR-032 |
| BO-03 Contextual follow-ups | FR-010, FR-011, FR-020 |
| BO-04 Monthly usage visibility | FR-023, FR-026, FR-027, FR-028 |
| BO-05 Session allowances | FR-024, FR-025 |

Confirm the initial document editions, conversation retention period, administrator chat behavior and administrator quota during requirements review. Provider model availability, limits, pricing and caching support require confirmation before deployment.
