# BRD system scope

## Purpose and boundary

The HCMUTE University Regulations Chatbot helps users find and understand university regulations in Vietnamese. It answers questions using the supplied official PDF regulations and provides source references so users can check the underlying text. This scope is proposed for requirements review.

## In scope

| Area | Included capabilities |
| --- | --- |
| Regulation documents | Process supplied PDFs containing paragraphs, tables, formulas and document headings. Preserve document versions, section hierarchy, page numbers and reproducible line references. |
| Search preparation | Split content into contextual chunks, generate embeddings and store vectors with source metadata for semantic retrieval. Support reprocessing revised documents. |
| Chat | Accept Vietnamese questions, use conversation context to rewrite follow-ups, retrieve the most relevant Top-K chunks and generate grounded answers. Display citations for sections, subsections, PDF pages and lines. Explain when evidence is insufficient. |
| Casual users | Allow chat without an account and maintain context within a session. Apply the 10,000-token session allowance. |
| Registered users | Provide email registration, login, profile information and conversation history. Apply the 50,000-token session allowance. |
| Administrators | Provide monthly token consumption and estimated API cost breakdowns for indexing, rewriting and generation. Administrator chat behavior and quota remain open decisions. |
| Usage and efficiency | Track stage-level token usage, enforce defined chat quotas, respect provider limits and configure output caps. Use prompt caching where supported and evaluate its effect on cost and quality. |
| Application | Provide a FastAPI backend with streaming responses, a Vietnamese React interface and PostgreSQL storage with vector support. |
| Delivery | Evaluate retrieval relevance and answer faithfulness using labeled datasets. Test components and integrated workflows, document installation and deployment, and prepare the application for production release. |

## Out of scope

- Issuing, changing or approving university regulations.
- Making binding academic decisions or replacing the university office responsible for interpreting a regulation.
- Providing answers from external websites or unapproved document collections in the initial release.
- Supporting additional universities or languages in the initial release.
- Building a native mobile application or integrating with university systems without a separately defined requirement.

## Assumptions and dependencies

- Official PDFs and their applicable versions are supplied for ingestion. Complex or unreadable content may require manual review.
- Line references are derived consistently from extracted page layout when the PDF does not provide printed line numbers.
- The chosen Gemini models, quotas, pricing and caching support must be confirmed against the available provider account before deployment.
- Deployment requires a PostgreSQL instance, model API access and a chosen hosting environment.
- Business success targets are proposed in the objectives section and require baseline measurements and review.

## Decisions for scope review

- Confirm which documents and editions form the initial release corpus.
- Confirm conversation retention expectations and how administrators use chat, including any session allowance.
- Confirm the production hosting environment and acceptance thresholds.

## Scope baseline

Use this document with the [business objectives](brd-business-objectives.md) and [stakeholder definitions](stakeholders-and-users.md) to review scope. Record agreed decisions and changes before treating the scope as an approved baseline.
