# Use case diagram

![Use case diagram](diagrams/use-case/svg/use-case-diagram.svg)

The system boundary contains the seven user-facing use cases described in the [written specifications](../requirements/use-case-specifications.md). Lines show direct actor participation.

| Actor | Use cases |
| --- | --- |
| Casual user | UC-001 Casual chat, UC-002 Register an account |
| Registered user | UC-003 Log in, UC-004 Registered chat, UC-005 Reopen conversation history, UC-007 Update account profile |
| Administrator | UC-006 Review monthly usage |

Administrator chat behavior remains undecided. The diagram shows the documented user-facing flows and leaves internal document processing to the [document processing workflow](document-processing-workflow.md).

The [PlantUML source](diagrams/use-case/plantuml/use-case-diagram.puml) can be edited to update the diagram. Keep the SVG and actor mapping aligned when use cases change.
