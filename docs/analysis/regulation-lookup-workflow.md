# Regulation lookup workflow

## Purpose and scope

This analysis describes how a casual or registered user asks a regulation question and receives a source-linked answer. It covers the request from question submission through usage recording and conversation display. Document ingestion supplies the prepared index and is a separate workflow.

The analysis follows [UC-001 and UC-004](../requirements/use-case-specifications.md) and [FR-009 through FR-017 and FR-023 through FR-025](../requirements/srs-functional-requirements.md). Administrator chat behavior remains undecided.

## Participants

| Participant | Responsibility |
| --- | --- |
| Casual or registered user | Submit a question, review the answer and open source references or ask a follow-up. |
| Chat interface | Display the question, streamed answer, citations, usage and failure states in Vietnamese. |
| Backend | Coordinate the conversation, retrieval, answer generation and usage records. |
| Model services | Rewrite contextual queries, generate embeddings and produce answers from supplied passages. |
| Document and vector store | Return ranked chunks with source metadata and retain conversation and usage records. |

## Preconditions

- The official regulation document has been processed and its chunks indexed.
- The user has an active conversation or can start one.
- The configured model services and database are available for the normal flow.

## Process flow

```mermaid
flowchart TD
    A[Submit question] --> B[Validate input and session]
    B --> C{Allowance available}
    C -->|No| D[Show quota message]
    C -->|Yes| E[Resolve conversation context]
    E --> F[Prepare standalone query]
    F --> G[Embed query and retrieve Top-K chunks]
    G --> H{Sufficient evidence}
    H -->|No| I[Explain insufficient evidence]
    H -->|Yes| J[Generate answer from passages]
    J --> K[Resolve source citations]
    K --> L[Display answer and citations]
    I --> M[Record available usage and response state]
    L --> M
    M --> N[Show remaining allowance]
```

## Normal flow

| Step | Activity | Input | Output |
| --- | --- | --- | --- |
| 1 | Accept the question and locate or create the conversation. Check the input and remaining session allowance. | Question text, session reference, user type, recorded usage | Valid question and session context, or a validation or quota response |
| 2 | Select relevant prior messages and prepare a standalone query. Use the original question when no rewrite is needed or the rewrite is unusable. | Current question and relevant prior turns | Standalone query and any rewriting usage |
| 3 | Generate the query embedding and search the indexed regulation chunks. | Standalone query, configured embedding model and Top-K | Ranked chunks with similarity scores and source references |
| 4 | Select the passages that fit the answer context and assess whether they support the question. | Ranked chunks and source metadata | Generation context with citation labels, or an insufficient-evidence outcome |
| 5 | Generate a Vietnamese answer from the selected passages. Stream answer fragments to the interface. | Question, labeled passages and answer instructions | Answer text, citation labels and generation usage |
| 6 | Resolve citation labels to the document version, section or subsection, PDF page and line span. | Answer labels and chunk metadata | Traceable citations for supported claims |
| 7 | Save the response state and recorded usage. Display the completed answer and remaining allowance. | Message text, resolved citations and stage usage | Updated conversation and session usage display |

## Data exchanged

| Data | Origin | Use |
| --- | --- | --- |
| Question and prior messages | Chat interface and conversation store | Resolve references in follow-up questions and display the conversation. |
| Session reference and user type | Session record | Select the applicable allowance of 10,000 tokens for casual users or 50,000 for registered users. |
| Standalone query | Query preparation | Generate the retrieval embedding. |
| Ranked chunks | Vector store | Supply relevant regulation text, scores and source references. |
| Source metadata | Indexed document blocks | Resolve citations to the correct document version, section, PDF page and line span. |
| Answer and response state | Generation and backend | Display a completed, incomplete or insufficient-evidence response. |
| Stage usage | Model responses and usage records | Track embedding input, rewriting input and output, and generation input and output tokens. |

## Alternative and failure paths

| Condition | System outcome | User outcome |
| --- | --- | --- |
| Empty or invalid question | Stop before retrieval and return a validation response. | Prompt the user to enter a question. |
| Allowance exhausted | Do not start another model stage. Record the session state. | Show the session limit message. |
| Rewriting fails or yields no usable query | Use the original question and record the fallback. | Continue the lookup when possible. |
| No relevant passages or insufficient evidence | Return an insufficient-evidence response. | Explain that the available regulations do not support an answer. |
| Embedding or retrieval unavailable | Record the failed stage and available usage. | Show a retryable error when appropriate. |
| Citation label cannot be resolved | Omit the unresolved reference and flag the affected answer for review. | Avoid displaying a citation that points to an unrelated passage. |
| Generation or stream interrupted | Preserve available usage and mark the response incomplete. | Show the incomplete state and a retry option when appropriate. |
| Provider request limit reached | Report the delay or failure and retain available usage. | Show a clear temporary-unavailability message. |

## Example follow-up

The user asks “Điều kiện dự thi là gì?” and then “Còn học phần thực hành thì sao?”. Query preparation uses the prior turn to produce a standalone question about exam eligibility for practical courses. Retrieval returns relevant passages for the new question. The answer cites the actual matching PDF passages when available.

This example illustrates context handling and makes no claim about the university’s exam rules.

## Analysis notes

- Citation line references must be reproducible for the indexed document version. Confirm the line numbering convention on the supplied PDF during document analysis.
- The session allowance includes embedding input, rewriting input and output, and generation input and output tokens. Confirm handling of missing provider usage counts before implementation.
- Validate the normal and alternative flows against the [quality requirements](../requirements/srs-quality-requirements.md) during integration testing.
