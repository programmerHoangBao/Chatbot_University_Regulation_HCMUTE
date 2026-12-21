# BRD business objectives

## Business problem

HCMUTE regulations are provided as official PDF documents. Finding an answer can require searching across sections, interpreting tables or formulas and checking whether a passage applies to the question. Follow-up questions can lose context when users search manually. The project addresses the need for a convenient Vietnamese question interface with answers that can be checked against the official source.

Administrators also need a monthly view of model usage and estimated costs to understand resource consumption. Current lookup times, error rates and operating costs have not been measured. Establish a baseline before evaluating benefits.

## Business objectives

| ID | Objective | Expected benefit | Primary users |
| --- | --- | --- | --- |
| BO-01 | Reduce the time needed to locate relevant regulations. | Casual and registered users can find information more quickly. | Casual and registered users |
| BO-02 | Make answers verifiable against the official PDF. | Users can check the basis of an answer and identify unsupported claims. | Casual and registered users |
| BO-03 | Support contextual follow-up questions. | Users can continue a conversation without repeating all prior details. | Casual and registered users |
| BO-04 | Make monthly model consumption and estimated costs visible. | Administrators can review spending estimates and usage by processing stage. | Administrators |
| BO-05 | Keep model usage within defined session allowances. | Casual and registered sessions have predictable consumption limits. | Casual and registered users |

## Proposed success criteria

These are proposed acceptance targets for requirements review. They are not measured results or approved university targets.

| Objective | Measure and proposed target | Measurement method |
| --- | --- | --- |
| BO-01 | Median time to a correct, source-supported answer is at least 30% lower than the manual PDF lookup baseline. | Time the same set of at least 30 representative questions using manual lookup and the chatbot. Use the same participants and comparable conditions. Compare medians for correctly answered questions and report completion rates separately. |
| BO-02 | At least 90% of answerable evaluation questions receive a factually correct answer. At least 95% of cited claims have a citation that resolves to the supporting PDF passage. | Review at least 50 labeled questions covering paragraphs, tables and formulas. Score correctness against reference answers and verify each cited claim against its section, page and line references. |
| BO-03 | At least 90% of labeled follow-up questions preserve the intended subject and constraints. | Evaluate at least 20 multi-turn examples against expected standalone queries. Record failures by reference type and topic change. |
| BO-04 | Monthly dashboard totals match the underlying usage records for every tested stage and month. | Reconcile embedding input, rewriting input and output, and generation input and output tokens. Recalculate estimated costs from the recorded rates and compare stage totals. |
| BO-05 | All quota acceptance cases respect the 10,000-token casual and 50,000-token registered session limits. | Test sessions below, at and above each limit, including overlapping requests and interrupted responses. Reconcile recorded usage with the session total. |

## Measurement and review

1. Select representative questions from the supplied regulations and prepare reference answers and source locations.
2. Record the manual lookup baseline before measuring time savings.
3. Run the evaluation against a versioned document set and record the model configuration, test data and results.
4. Review failures with the requirement IDs and revise targets if the baseline or practical constraints justify a change. Record any agreed changes before the final acceptance run.

## Scope and assumptions

- The chatbot supports regulation lookup and source verification. University officials remain the authority for interpreting and issuing regulations.
- The project includes casual users, registered users and administrators. Administrator session quotas and whether administrators use standard chat features remain open decisions.
- No baseline measurements or achieved benefits have been supplied. The targets above require validation during requirements review.

## Related requirements

See [Stakeholders and users](stakeholders-and-users.md) for user goals, example questions and usage needs.
