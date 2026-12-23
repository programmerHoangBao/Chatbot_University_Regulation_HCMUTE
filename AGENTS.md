# Project Instructions

## 1. Project Context

This repository contains the HCMUTE University Regulations Chatbot, an AI-powered system designed to help users search, understand, and retrieve information from university regulations using Retrieval-Augmented Generation (RAG).

The system is expected to provide accurate, context-grounded answers with references to the original regulatory documents.

This is a personal development project maintained by a single developer.

All development work must follow the established project requirements, technical decisions, and conventions.

## 2. General Working Principles

Before implementing any task, the AI Agent MUST:

1. Understand the task requirements and expected outcomes.
2. Inspect the current repository structure and relevant source code.
3. Read applicable project documentation before making implementation decisions.
4. Identify existing components, services, and patterns that can be reused.
5. Follow the current architecture and established coding conventions.
6. Avoid unnecessary refactoring or changes unrelated to the task.
7. Never assume that a feature is implemented simply because it is described in project documentation or marked as completed in the task management system.
8. Report missing information, conflicting requirements, and technical limitations instead of making unsupported assumptions.

### 2.1. Source of Truth

Use the following priority when determining the correct implementation:

1. Explicit requirements of the current task.
2. Approved project specifications and technical documentation.
3. Existing implementation and established repository conventions.
4. General engineering best practices.

If these sources conflict, do not silently choose one. Explain the conflict and request clarification when it affects implementation correctness.

## 3. Technology and Architecture Guidelines

- Follow the technology choices and versions already established by the repository.
- Inspect dependency manifests and existing implementations before introducing new dependencies.
- Maintain clear separation of responsibilities between application layers.
- Keep business logic independent of presentation and infrastructure concerns where appropriate.
- Prefer reusable, maintainable, and loosely coupled components.
- Avoid unnecessary abstractions and premature optimization.
- Do not introduce a new framework, database, library, or architectural pattern without a clear requirement or justification.
- Preserve backward compatibility unless the task explicitly requires breaking changes.

### 3.1. RAG and AI Engineering Guidelines

For AI, NLP, document processing, and RAG-related tasks:

1. Preserve the relationship between extracted content and its original source.
2. Handle different document structures, including headings, paragraphs, tables, and mathematical expressions.
3. Design chunking strategies that retain sufficient semantic and structural context.
4. Keep document metadata available throughout indexing and retrieval.
5. Use retrieved evidence as the basis for regulatory answers.
6. Do not fabricate regulatory information, citations, page numbers, or source locations.
7. Clearly communicate when retrieved information is insufficient to answer a question.
8. Evaluate retrieval quality and answer faithfulness when required by the task.
9. Follow configured token limits, model constraints, and cost-control requirements.
10. Verify the availability and compatibility of AI models before integrating or changing model identifiers. Never silently substitute a model.

## 4. Coding Standards

### 4.1. General

- Write clean, readable, maintainable code.
- Use meaningful names for variables, functions, classes, and modules.
- Keep functions and classes focused on a single responsibility.
- Avoid duplicated business logic.
- Handle errors explicitly and consistently.
- Validate external inputs at appropriate boundaries.
- Use type hints and structured data models where supported by the language and framework.
- Do not leave temporary debugging code, unnecessary comments, or unused dependencies in production code.

### 4.2. Configuration and Secrets

- Store environment-specific configuration outside source code.
- Never hardcode API keys, passwords, access tokens, or other secrets.
- Use environment variables or the project's established configuration mechanism.
- Keep `.env` and other sensitive files out of version control.
- Update example configuration files when new environment variables are introduced, without exposing real credentials.

### 4.3. Database

- Follow the existing database design and data-access conventions.
- Use migrations for schema changes when a migration mechanism exists.
- Avoid destructive database operations unless explicitly required and properly justified.
- Consider data integrity, transaction boundaries, and backward compatibility.

### 4.4. API Development

- Follow existing API naming, routing, response, and error-handling conventions.
- Validate request data.
- Use appropriate HTTP methods and status codes.
- Avoid exposing internal exceptions, secrets, or sensitive information in API responses.
- Keep API documentation consistent with actual behavior.

### 4.5. Frontend Development

- Follow existing component and state-management conventions.
- Prefer reusable components when they provide meaningful reuse.
- Maintain consistency with the established interface design.
- Handle loading, empty, success, and error states appropriately.
- Ensure that frontend behavior matches the backend API contract.

## 5. Task Management Rules

The official task management source is:

[HCMUTE Chatbot Task Management](https://docs.google.com/spreadsheets/d/1a7XogdkixgU-h5UEi7Ll0TEiYc5YCYKB/edit?gid=885116206#gid=885116206)

The task management file contains exactly four fields:

| Field | Description |
|---|---|
| Task ID | Unique identifier of the task |
| Title | Short description of the task |
| Description | Detailed requirements and expected outcomes |
| Status | Current task status |

### 5.1. Task Status

Only two status values are allowed:

- `pending`: The task has not been completed.
- `done`: The task has been implemented, verified, and merged into the main branch.

Do not introduce additional status values or assume that other task-management fields exist.

### 5.2. Before Starting a Task

1. Identify the exact Task ID provided by the user.
2. Read the corresponding Task ID, Title, Description, and Status from the official task management source.
3. Confirm that the task exists and its status is `pending`.
4. Understand the requirements and expected outcomes described in the task.
5. Identify dependencies and potential impacts on existing functionality.
6. Inspect relevant source code and project documentation.
7. If the task information cannot be accessed, ask the user to provide the task details or the task file.
8. Do not invent missing requirements or modify the task scope without justification.

### 5.3. During Implementation

- Work only within the scope of the requested task.
- Do not automatically implement unrelated improvements.
- Do not modify unrelated files or functionality.
- If additional work is necessary, explain why and identify its relationship to the current task.
- Keep implementation aligned with the task description and acceptance criteria.
- Do not mark a task as `done` before its implementation and required verification are finished.

### 5.4. Completing a Task

A task can only be marked as `done` when:

1. Required implementation is complete.
2. Relevant existing verification has been executed successfully, or any limitations have been explicitly reported and accepted.
3. Changes have been committed and merged into the main branch.

Only update the corresponding task's Status field. Do not introduce additional columns or modify unrelated task records.

## 6. Git and GitHub Workflow

All development work MUST follow the Feature Branch Workflow, even though this is a single-developer project.

### Step 1. Inspect the Working Directory

Before making changes:

```bash
git status
git branch --show-current
```

- Identify existing uncommitted changes.
- Never discard, overwrite, or reset unrelated user changes.
- Preserve unrelated changes and avoid including them in the current task.

### Step 2. Synchronize the Main Branch

```bash
git fetch origin
git checkout main
git pull --ff-only origin main
```

If synchronization fails, investigate the cause before proceeding.

### Step 3. Create a Task Branch

Create the branch from the latest main branch:

```bash
git checkout -b Task_<TASK_ID>
```

Example:

```bash
git checkout -b Task_CURHCMUTE_025
```

Use one task branch for one task unless the user explicitly specifies otherwise.

### Step 4. Implement the Task

- Follow the task requirements and acceptance criteria.
- Reuse existing implementation patterns.
- Avoid unrelated changes.
- Keep changes focused and reviewable.

### Step 5. Verify the Implementation

- Run relevant existing tests and checks.
- Run applicable formatting, linting, type-checking, or build commands when available.
- Inspect the final changes for unintended modifications.
- Report commands that could not be executed and explain why.

**Important testing distinction:**

Writing or adding a new unit test suite is a separate task unless explicitly included in the current task requirements.

For an ordinary implementation task, run existing relevant tests as verification, but do not automatically create or expand unit tests.

### Step 6. Stage and Commit Changes

Review changes before staging:

```bash
git status
git diff
```

Stage only files related to the current task:

```bash
git add <relevant-files>
```

Use the following commit message convention:

```text
Task [TASK_ID]: Task Title
```

Example:

```text
Task [CURHCMUTE_025]: Implement document retrieval service
```

### Step 7. Push the Branch

```bash
git push -u origin Task_<TASK_ID>
```

### Step 8. Create a Pull Request

Create a pull request targeting `main`.

Use the following structure:

```markdown
## Objective

Describe the purpose and expected outcome of the task.

## Implementation Summary

Summarize the changes made.

## Approach

Explain the technical approach and important implementation decisions.

## Verification

List the commands executed and their results.

Mention any checks that could not be completed.

## Related Task

- Task ID: <TASK_ID>
```

Do not claim that a check passed unless it was actually executed successfully.

### Step 9. Review and Merge

- Review the pull request for correctness and scope.
- Resolve review comments and merge conflicts if any.
- Ensure required checks pass.
- Merge the pull request into `main` according to repository permissions and policies.

Do not bypass branch protection or required repository checks.

### Step 10. Update Task Status and Clean Up

Only after the implementation has been merged and verified:

- Update the corresponding task's Status from `pending` to `done`.
- Synchronize the local main branch.
- Remove the completed task branch when appropriate.

Example:

```bash
git checkout main
git pull --ff-only origin main
git branch -d Task_<TASK_ID>
```

## 7. Documentation Guidelines

- Read relevant documentation before implementing a task.
- Update documentation when implementation changes affect documented behavior, APIs, architecture, configuration, or setup procedures.
- Keep documentation consistent with the actual implementation.
- Do not duplicate large sections of existing documentation unnecessarily.
- Do not treat outdated documentation as proof that a feature currently exists.

## 8. Security and Reliability

- Never expose credentials or sensitive information.
- Apply authentication and authorization where required.
- Validate and sanitize untrusted input.
- Handle failures gracefully.
- Avoid logging sensitive user data.
- Consider privacy, data integrity, and access control when modifying user-related functionality.
- Avoid introducing security vulnerabilities through dependencies, APIs, file processing, or database operations.

## 9. Final Task Report

After completing a task, provide a concise report containing:

1. **Task:** Task ID and title.
2. **Implementation:** Summary of completed changes.
3. **Files Changed:** Important modified or added files.
4. **Verification:** Tests and checks actually executed, including results.
5. **GitHub:** Branch, commit, and pull request information when available.
6. **Task Status:** Current status (`pending` or `done`).
7. **Limitations:** Outstanding issues, failed checks, or work requiring follow-up.

Never report a task as completed if its required implementation or verification is incomplete.

---

**Core Principle:** Understand the existing project before changing it, follow the established requirements and conventions, make only necessary changes, verify the implementation, and integrate changes through the approved Git workflow.