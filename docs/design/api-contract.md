# FastAPI contract

## Scope and conventions

This proposed contract defines the application interface for the HCMUTE University Regulations Chatbot. It follows the [architecture](software-architecture.md), [database design](database-schema.md) and [functional SRS](../requirements/srs-functional-requirements.md). Routes describe the intended API and have not yet been implemented. Account identity integration and hosting remain separate design decisions.

All paths below are relative to `/api/v1`. JSON responses use UTF-8. The server assigns UUIDv7 strings to new records. Clients pass back the exact UUIDs they receive, including older UUID versions. Timestamps are ISO 8601 UTC strings. Fields marked optional may be omitted or null unless noted. An empty collection is an empty array. The interface presents messages in Vietnamese, using stable error codes for display.

## Routes

| Method and path | Request | Success | Expected errors |
| --- | --- | --- | --- |
| `POST /accounts` | `AccountCreate` | `201 Account` | `409` duplicate email, `422` invalid fields |
| `POST /account/login` | `LoginRequest` | `200 Account` | `401` login unsuccessful, `422` invalid fields, `503` service unavailable |
| `GET /me` | None | `200 Account` | `401` no current account, `503` unavailable |
| `PATCH /me` | `ProfileUpdate` | `200 Account` | `401` no current account, `409` duplicate email, `422` invalid fields |
| `POST /sessions` | Empty JSON object | `201 Session` | `503` unavailable |
| `GET /sessions` | Pagination query | `200 SessionPage` | `401` no current account, `422` invalid query |
| `GET /sessions/{session_id}` | Session UUID | `200 Session` | `404` session unavailable, `422` invalid UUID |
| `GET /sessions/{session_id}/messages` | Pagination query | `200 MessagePage` | `404` session unavailable, `422` invalid query |
| `POST /sessions/{session_id}/chat` | `ChatRequest` | `200` event stream | `404` session unavailable, `422` invalid input, `429` allowance exhausted, `503` processing unavailable |
| `POST /documents` | `DocumentCreate` | `201 Document` | `422` invalid input, `503` unavailable |
| `GET /documents/{document_id}/versions/{version_id}/pdf` | Document and version UUIDs | `200 application/pdf` | `404` source unavailable, `422` invalid UUID |
| `GET /admin/usage` | `month=YYYY-MM` | `200 MonthlyUsage` | `401` no current account, `403` view unavailable for account type, `422` invalid month, `503` unavailable |
| `POST /ingestion-runs` | Multipart PDF, `document_id`, optional `edition_label` | `202 IngestionRun`, or `200` for unchanged validated content | `422` invalid input, `503` unavailable |
| `GET /ingestion-runs/{run_id}` | Run UUID | `200 IngestionRun` | `404` run unavailable, `422` invalid UUID |

Ingestion routes are for the project operator's processing workflow. A run reports progress and review items. Resubmission of unchanged content reuses the existing version and resumes unfinished processing as appropriate. The account login method is an open integration decision. `LoginRequest` represents its agreed input once selected. A successful login establishes the current account context used by account and session routes.

## Request and response schemas

| Schema | Fields |
| --- | --- |
| `AccountCreate` | `email: string`, `username: string`, optional `avatar_url: string` |
| `LoginRequest` | `email: string`, `login_proof: string` as an opaque value from the selected login method. The method and proof format remain to be confirmed. |
| `ProfileUpdate` | One or more of `email: string`, `username: string`, `avatar_url: string or null`. Null clears the avatar. |
| `Account` | `user_id: UUID`, `email: string`, `username: string`, `avatar_url: string or null`, `user_type: registered or administrator`, `created_at: timestamp`, `updated_at: timestamp` |
| `Session` | `session_id: UUID`, `user_type: casual or registered`, `created_at: timestamp`, `allowance: Allowance` |
| `Allowance` | `limit: integer`, `used: integer or null`, `remaining: integer or null`. Unknown counts remain null until reconciled. |
| `ChatRequest` | `question: string` containing nonblank text. Input length is bounded by the configured model limits. |
| `Message` | `message_id: UUID`, `sequence_no: positive integer`, `role: user or assistant`, `content: string`, `state: complete or incomplete or insufficient_evidence or failed`, `citations: Citation[]`, `created_at: timestamp` |
| `Citation` | `label: string`, `document_id: UUID`, `version_id: UUID`, `chunk_id: UUID`, `section_path: string`, `spans: SourceSpan[]`, `pdf_path: string` |
| `SourceSpan` | `pdf_page: positive integer`, `line_start: positive integer`, `line_end: integer at least line_start`, `section_path: string` |
| `DocumentCreate` | `title: string`, optional `reference_code: string` |
| `Document` | `document_id: UUID`, `title: string`, `reference_code: string or null`, `active_version_id: UUID or null`, `created_at: timestamp` |
| `SessionPage` | `items: Session[]`, `next_cursor: string or null` |
| `MessagePage` | `items: Message[]`, `next_cursor: string or null` |
| `MonthlyUsage` | `month: YYYY-MM`, `stages: UsageStage[]`, `estimated_cost: decimal string or null`, `currency: string or null`, `empty: boolean` |
| `UsageStage` | `stage: index_embedding or query_embedding or rewriting or generation`, `model_id: string`, `input_tokens: integer or null`, `output_tokens: integer or null`, `estimated_cost: decimal string or null`, `currency: string or null` |
| `IngestionRun` | `run_id: UUID`, `version_id: UUID`, `state: queued or running or completed or failed or review`, `diagnostics: object or null` with affected page or chunk references, `started_at: timestamp or null`, `finished_at: timestamp or null` |

The initial session allowances are 10,000 tokens for casual users and 50,000 for registered users. Administrator chat remains undecided. Session creation uses the current account context when present and otherwise creates a casual session. Session listings contain saved conversations for the current account. Source PDF paths refer to the version in each citation.

## Pagination

`GET /sessions` and `GET /sessions/{session_id}/messages` accept `limit` from 1 to 100 with a default of 20 and an optional opaque `cursor` from the previous response. Sessions are ordered by creation time descending with UUID as a tie breaker. Messages are ordered by `sequence_no` ascending within the session. A null `next_cursor` indicates the last page. Invalid cursors or limits return `422`.

## Errors

Before streaming begins, errors use an `Error` object with `code: string`, `message: string` and optional `details: object`. Examples of stable codes include `invalid_input`, `duplicate_email`, `session_unavailable`, `allowance_exhausted` and `processing_unavailable`. A `503` may include `Retry-After` when a retry delay is known. Field validation details identify the affected fields.

```json
{
  "code": "allowance_exhausted",
  "message": "The session allowance has been used.",
  "details": { "limit": 10000, "remaining": 0 }
}
```

## Chat streaming

`POST /sessions/{session_id}/chat` accepts JSON and returns `text/event-stream` after input and allowance checks. Each event has an `event` name and one JSON `data` line followed by a blank line. The client reads the POST response as a stream. Events arrive in this order on a successful answer.

| Event | Data |
| --- | --- |
| `start` | `session_id`, `message_id` for the assistant response |
| `delta` | `text` fragment to append in arrival order |
| `citation` | One `Citation` object. Labels correspond to references in the answer. |
| `complete` | `state` and `allowance`. This is the terminal event for completed or insufficient-evidence responses. |
| `error` | `code`, `message`, `state` and `allowance` when known. This is the terminal event for a failure after streaming starts. |

An insufficient-evidence response emits `start`, an explanatory `delta` and `complete` with `state` set to `insufficient_evidence`. It has no unsupported citations. A provider interruption emits `error` with `state` set to `incomplete` when possible. If the connection closes before a terminal event, the client shows an incomplete state and can reload the saved history. Available usage is recorded even for interrupted responses. A new retry may incur additional usage.

### Chat example

Create a session with `POST /sessions` and `{}`. A `201` response contains the session ID and allowance.

```json
{
  "session_id": "01a2979d-5400-763c-bb67-5121c582aff2",
  "user_type": "casual",
  "created_at": "2026-12-21T08:00:00Z",
  "allowance": { "limit": 10000, "used": 0, "remaining": 10000 }
}
```

Then send `POST /sessions/01a2979d-5400-763c-bb67-5121c582aff2/chat` with the following body.

```json
{ "question": "Điều kiện dự thi là gì?" }
```

The following stream is illustrative and does not state an actual regulation.

```text
event: start
data: {"session_id":"01a2979d-5400-763c-bb67-5121c582aff2","message_id":"01a2979d-5402-7cf4-8409-739e69bd21ec"}

event: delta
data: {"text":"Bạn có thể xem quy định tại nguồn [1]."}

event: citation
data: {"label":"1","document_id":"01a2979d-4780-7732-b1fa-992fbd29e7a0","version_id":"01a2979d-47e4-7f0a-846e-54357f5aac12","chunk_id":"01a2979d-4848-7496-b32b-51c92f3890ed","section_path":"Section 2","spans":[{"pdf_page":8,"line_start":4,"line_end":9,"section_path":"Section 2"}],"pdf_path":"/api/v1/documents/01a2979d-4780-7732-b1fa-992fbd29e7a0/versions/01a2979d-47e4-7f0a-846e-54357f5aac12/pdf"}

event: complete
data: {"state":"complete","allowance":{"limit":10000,"used":420,"remaining":9580}}

```

## Session history example

`GET /sessions/01a2979d-5400-763c-bb67-5121c582aff2/messages?limit=20` returns an ordered page. The next request passes `next_cursor` as `cursor` when it is non-null.

```json
{
  "items": [
    {
      "message_id": "01a2979d-5400-797d-abaf-6dbe068aaa4c",
      "sequence_no": 1,
      "role": "user",
      "content": "Điều kiện dự thi là gì?",
      "state": "complete",
      "citations": [],
      "created_at": "2026-12-21T08:00:00Z"
    }
  ],
  "next_cursor": null
}
```

## Contract verification

Validate request and response models against representative success and error examples. Check empty history, cursor boundaries, invalid questions, exhausted allowances, insufficient evidence and interrupted streams. Confirm citation paths resolve to the matching PDF version and source spans. Check monthly totals against recorded usage, including missing rates and counts. Confirm the account integration, administrator chat policy and retention decisions before finalizing the contract.
