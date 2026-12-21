# SRS quality requirements

## Purpose

This section defines proposed non-functional requirements for the HCMUTE University Regulations Chatbot. The targets are acceptance proposals and have not been measured or approved. Review them against the deployment environment, provider allowances and available evaluation data.

See the [functional requirements](srs-functional-requirements.md), [business objectives](brd-business-objectives.md) and [system scope](brd-system-scope.md).

## Performance

| ID | Requirement and proposed target | Verification |
| --- | --- | --- |
| NFR-001 | For a typical answerable question, the interface shall display the first answer fragment within 3 seconds at the 95th percentile under the reference workload. | Measure from question submission to the first displayed fragment across at least 100 requests. Report provider time and application time separately. |
| NFR-002 | For answers capped at 300 output tokens, the interface shall finish displaying the answer within 15 seconds at the 95th percentile under the reference workload. | Measure submission to completion for the same workload. Record timeouts and failures alongside latency percentiles. |
| NFR-003 | The application shall support 10 concurrent chat sessions in the reference workload without losing messages or mixing session results. | Run 10 parallel sessions with a simulated model provider and verify message order and source references for every session. Measure real provider behavior separately. |

The proposed reference workload uses a representative indexed PDF, Vietnamese questions and a documented deployment configuration. Simulated provider latency and rate limits shall be recorded. Real-provider measurements shall respect the configured request and token allowances.

## Reliability and recovery

| ID | Requirement and proposed target | Verification |
| --- | --- | --- |
| NFR-004 | At least 99% of valid requests shall complete successfully in a controlled 100-request run with the database and simulated provider available. | Count completed requests and failures. Report the workload, environment and failure causes with the result. |
| NFR-005 | The application shall provide a clear terminal state for every tested timeout, provider failure, empty retrieval and interrupted stream. | Run the documented failure cases and verify the interface state, saved message state and recorded usage where available. |
| NFR-006 | Interrupted document processing shall be resumable without duplicating unchanged chunks. | Interrupt and resume ingestion of a test document. Compare the final chunk IDs and counts with an uninterrupted run. |

## Usability and accessibility

| ID | Requirement and proposed target | Verification |
| --- | --- | --- |
| NFR-007 | The main chat, account and dashboard screens shall use Vietnamese labels and present meaningful empty, loading and error states. | Review the screens against a checklist covering each state and user type. Record any untranslated labels. |
| NFR-008 | Users shall be able to submit a question, navigate citations and open conversation history using a keyboard. | Complete these workflows with keyboard navigation and verify visible focus at each interactive control. |
| NFR-009 | In a formative test, at least 4 of 5 representative participants shall find a cited passage from an answer without assistance. | Give participants the same source lookup task and record completion, time and difficulties. Treat the result as an initial usability measure. |

## Maintainability

| ID | Requirement and proposed target | Verification |
| --- | --- | --- |
| NFR-010 | Core extraction, chunking, retrieval, quota and citation components shall have automated tests for normal and relevant boundary cases. | Run the component suites and inspect the case list for each named component. Record failures and uncovered cases. |
| NFR-011 | A developer shall be able to start the application and run its tests from the documented instructions in a clean environment. | Follow the installation guide on a fresh setup and record the startup and test results. |
| NFR-012 | Model IDs, limits, output caps and pricing shall be configurable without changing the pipeline implementation. | Change a test configuration and verify the affected model adapter and cost calculations use the new values. |

## Data handling and traceability

| ID | Requirement and proposed target | Verification |
| --- | --- | --- |
| NFR-013 | Every indexed chunk used in a cited answer shall retain its document version, section, PDF page and line span. | Sample at least 50 cited claims and locate the referenced passage in the corresponding document version. Record missing or incorrect references. |
| NFR-014 | Usage totals shall reconcile with recorded stage events for each tested session and month. | Compare embedding, rewriting and generation token totals with the event records, including interrupted requests. |
| NFR-015 | Conversation messages shall retain their order when saved and reopened. | Save and reload a multi-turn conversation and compare message order and content with the original sequence. |

## Review and measurement

- Record the environment, document version, model configuration and test data with each result.
- Report pass rates, latency percentiles and exceptions alongside sample sizes. Keep simulated and live-provider results separate.
- Confirm the production workload, availability target and conversation retention period before approving the final baseline.
- Revisit proposed thresholds after baseline measurements and record agreed changes.
