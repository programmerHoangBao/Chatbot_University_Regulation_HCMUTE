# Activity diagrams

## Regulation chat

![Regulation chat activity](diagrams/activity/svg/chat-activity.svg)

The diagram covers question submission, contextual query preparation, retrieval, evidence review, streaming, citations and usage. It includes invalid input, quota exhaustion, insufficient evidence and interrupted responses.

The flow corresponds to [UC-001 and UC-004](../requirements/use-case-specifications.md) and [FR-009 through FR-017 and FR-023 through FR-025](../requirements/srs-functional-requirements.md). Provider and retrieval failures follow the error states described in the use cases.

## PDF ingestion

![PDF ingestion activity](diagrams/activity/svg/ingestion-activity.svg)

The diagram covers PDF intake, extraction review, chunk validation, embedding, index validation and version activation. An unchanged document reuses its index. Failed or ambiguous processing holds the new version for correction or retry.

The flow corresponds to [FR-001 through FR-008](../requirements/srs-functional-requirements.md) and [NFR-006 and NFR-013](../requirements/srs-quality-requirements.md). Text recognition and review procedures remain subject to the document processing decisions.

## Editing the diagrams

The [chat source](diagrams/activity/graphviz/chat-activity.dot) and [ingestion source](diagrams/activity/graphviz/ingestion-activity.dot) use Graphviz DOT. Regenerate the SVG files with the Graphviz `dot` command using the SVG output format. The filled circles mark the start and end, rounded boxes represent activities and diamonds mark decisions.
