# 1. Project Instructions

# Table of Contents

- [1. Project Instructions](#1-project-instructions)
  - [1.1. Project Context](#11-project-context)
  - [1.2. General Working Principles](#12-general-working-principles)
    - [1.2.1. Source of Truth](#121-source-of-truth)
  - [1.3. Technology and Architecture Guidelines](#13-technology-and-architecture-guidelines)
    - [1.3.1. RAG and AI Engineering Guidelines](#131-rag-and-ai-engineering-guidelines)
  - [1.4. Coding Standards](#14-coding-standards)
    - [1.4.1. General](#141-general)
    - [1.4.2. Configuration and Secrets](#142-configuration-and-secrets)
    - [1.4.3. Database](#143-database)
    - [1.4.4. API Development](#144-api-development)
    - [1.4.5. Frontend Development](#145-frontend-development)
  - [1.5. Task Management Rules](#15-task-management-rules)
    - [1.5.1. Task Status](#151-task-status)
    - [1.5.2. Before Starting a Task](#152-before-starting-a-task)
    - [1.5.3. During Implementation](#153-during-implementation)
    - [1.5.4. Completing a Task](#154-completing-a-task)
  - [1.6. Git and GitHub Workflow](#16-git-and-github-workflow)
    - [1.6.1. Step 1. Inspect the Working Directory](#161-step-1-inspect-the-working-directory)
    - [1.6.2. Step 2. Synchronize the Main Branch](#162-step-2-synchronize-the-main-branch)
    - [1.6.3. Step 3. Create a Task Branch](#163-step-3-create-a-task-branch)
    - [1.6.4. Step 4. Implement the Task](#164-step-4-implement-the-task)
    - [1.6.5. Step 5. Verify the Implementation](#165-step-5-verify-the-implementation)
    - [1.6.6. Step 6. Stage and Commit Changes](#166-step-6-stage-and-commit-changes)
    - [1.6.7. Step 7. Push the Branch](#167-step-7-push-the-branch)
    - [1.6.8. Step 8. Create a Pull Request](#168-step-8-create-a-pull-request)
    - [1.6.9. Step 9. Review and Merge](#169-step-9-review-and-merge)
    - [1.6.10. Step 10. Update Task Status and Clean Up](#1610-step-10-update-task-status-and-clean-up)
    - [1.6.11. Git Commit Management for Previously Completed Tasks](#1611-git-commit-management-for-previously-completed-tasks)
      - [1.6.11.1. Core Principle](#16111-core-principle)
      - [1.6.11.2. Commit Requirements](#16112-commit-requirements)
      - [1.6.11.3. Multiple Previous Tasks Example](#16113-multiple-previous-tasks-example)
      - [1.6.11.4. Task Attribution](#16114-task-attribution)
      - [1.6.11.5. Git Workflow Integration](#16115-git-workflow-integration)
  - [1.7. Documentation Guidelines](#17-documentation-guidelines)
  - [1.8. Security and Reliability](#18-security-and-reliability)
  - [1.9. Final Task Report](#19-final-task-report)

## 1.1. Project Context

This repository contains the HCMUTE University Regulations Chatbot, an AI-powered system designed to help users search, understand, and retrieve information from university regulations using Retrieval-Augmented Generation (RAG).

The system is expected to provide accurate, context-grounded answers with references to the original regulatory documents.

This is a personal development project maintained by a single developer.

All development work must follow the established project requirements, technical decisions, and conventions.

## 1.2. General Working Principles

Before implementing any task, the AI Agent MUST:

1. Understand the task requirements and expected outcomes.
2. Read this `AGENTS.md` and all applicable nested `AGENTS.md` files before starting work.
3. Inspect the current repository structure and relevant source code.
4. Read applicable project documentation before making implementation decisions.
5. Identify existing components, services, and patterns that can be reused.
6. Follow the current architecture and established coding conventions.
7. Keep changes within the current task and necessary related corrections. Avoid unnecessary refactoring, preserve backward compatibility unless the task requires a breaking change, and do not silently alter unrelated behavior.
8. Never assume that a feature is implemented simply because it is described in project documentation or marked as completed in the task management system.
9. Maintain traceability between changes and their task IDs. Changes to content from completed tasks must follow section 1.6.11 and be reported with their commit IDs.
10. Report missing information, conflicting requirements, and technical limitations instead of making unsupported assumptions.

### 1.2.1. Source of Truth

Use the following priority when determining the correct implementation:

1. Explicit requirements of the current task.
2. Approved project specifications and technical documentation.
3. Existing implementation and established repository conventions.
4. General engineering best practices.

If these sources conflict, do not silently choose one. Explain the conflict and request clarification when it affects implementation correctness.

## 1.3. Technology and Architecture Guidelines

- Follow the technology choices and versions already established by the repository.
- Inspect dependency manifests and existing implementations before introducing new dependencies.
- Maintain clear separation of responsibilities between application layers.
- Keep business logic independent of presentation and infrastructure concerns where appropriate.
- Prefer reusable, maintainable, and loosely coupled components.
- Avoid unnecessary abstractions and premature optimization.
- Do not introduce a new framework, database, library, or architectural pattern without a clear requirement or justification.
- Preserve backward compatibility unless the task explicitly requires breaking changes.

### 1.3.1. RAG and AI Engineering Guidelines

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

## 1.4. Coding Standards

### 1.4.1. General

- Write clean, readable, maintainable code.
- Use meaningful names for variables, functions, classes, and modules.
- Keep functions and classes focused on a single responsibility.
- Avoid duplicated business logic.
- Handle errors explicitly and consistently.
- Validate external inputs at appropriate boundaries.
- Use type hints and structured data models where supported by the language and framework.
- Do not leave temporary debugging code, unnecessary comments, or unused dependencies in production code.

### 1.4.2. Configuration and Secrets

- Store environment-specific configuration outside source code.
- Never hardcode API keys, passwords, access tokens, or other secrets.
- Use environment variables or the project's established configuration mechanism.
- Keep `.env` and other sensitive files out of version control.
- Update example configuration files when new environment variables are introduced, without exposing real credentials.

### 1.4.3. Database

- Follow the existing database design and data-access conventions.
- Use migrations for schema changes when a migration mechanism exists.
- Avoid destructive database operations unless explicitly required and properly justified.
- Consider data integrity, transaction boundaries, and backward compatibility.

### 1.4.4. API Development

- Follow existing API naming, routing, response, and error-handling conventions.
- Validate request data.
- Use appropriate HTTP methods and status codes.
- Avoid exposing internal exceptions, secrets, or sensitive information in API responses.
- Keep API documentation consistent with actual behavior.

### 1.4.5. Frontend Development

- Follow existing component and state-management conventions.
- Prefer reusable components when they provide meaningful reuse.
- Maintain consistency with the established interface design.
- Handle loading, empty, success, and error states appropriately.
- Ensure that frontend behavior matches the backend API contract.

## 1.5. Task Management Rules

The official task management source is:

[HCMUTE Chatbot Task Management](https://docs.google.com/spreadsheets/d/1a7XogdkixgU-h5UEi7Ll0TEiYc5YCYKB/edit?gid=885116206#gid=885116206)

The task management file contains exactly four fields:

| Field | Description |
|---|---|
| Task ID | Unique identifier of the task |
| Title | Short description of the task |
| Description | Detailed requirements and expected outcomes |
| Status | Current task status |

### 1.5.1. Task Status

Only two status values are allowed:

- `pending`: The task has not been completed.
- `done`: The task has been implemented, verified, and merged into the main branch.

Do not introduce additional status values or assume that other task-management fields exist.

### 1.5.2. Before Starting a Task

1. Identify the exact Task ID provided by the user.
2. Read the corresponding Task ID, Title, Description, and Status from the official task management source.
3. Confirm that the task exists and its status is `pending`.
4. Understand the requirements and expected outcomes described in the task.
5. Identify dependencies and potential impacts on existing functionality.
6. Inspect relevant source code and project documentation.
7. If the task information cannot be accessed, ask the user to provide the task details or the task file.
8. Do not invent missing requirements or modify the task scope without justification.

### 1.5.3. During Implementation

- Work only within the scope of the requested task.
- Do not automatically implement unrelated improvements.
- Do not modify unrelated files or functionality.
- If additional work is necessary, explain why and identify its relationship to the current task.
- Keep implementation aligned with the task description and acceptance criteria.
- Do not mark a task as `done` before its implementation and required verification are finished.

### 1.5.4. Completing a Task

A task can only be marked as `done` when:

1. Required implementation is complete.
2. Relevant existing verification has been executed successfully, or any limitations have been explicitly reported and accepted.
3. Changes have been committed and merged into the main branch.

Only update the corresponding task's Status field. Do not introduce additional columns or modify unrelated task records.

## 1.6. Git and GitHub Workflow

All development work MUST follow the Feature Branch Workflow, even though this is a single-developer project.

### 1.6.1. Step 1. Inspect the Working Directory

Before making changes:

```bash
git status
git branch --show-current
```

- Identify existing uncommitted changes.
- Never discard, overwrite, or reset unrelated user changes.
- Preserve unrelated changes and avoid including them in the current task.

### 1.6.2. Step 2. Synchronize the Main Branch

```bash
git fetch origin
git checkout main
git pull --ff-only origin main
```

If synchronization fails, investigate the cause before proceeding.

### 1.6.3. Step 3. Create a Task Branch

Create the branch from the latest main branch:

```bash
git checkout -b Task_<TASK_ID>
```

Example:

```bash
git checkout -b Task_CURHCMUTE_025
```

Use one task branch for one task unless the user explicitly specifies otherwise.

### 1.6.4. Step 4. Implement the Task

- Follow the task requirements and acceptance criteria.
- Reuse existing implementation patterns.
- Avoid unrelated changes.
- Keep changes focused and reviewable.

### 1.6.5. Step 5. Verify the Implementation

- Run relevant existing tests and checks.
- Run applicable formatting, linting, type-checking, or build commands when available.
- Inspect the final changes for unintended modifications.
- Report commands that could not be executed and explain why.

**Important testing distinction:**

Writing or adding a new unit test suite is a separate task unless explicitly included in the current task requirements.

For an ordinary implementation task, run existing relevant tests as verification, but do not automatically create or expand unit tests.

### 1.6.6. Step 6. Stage and Commit Changes

Review changes before staging:

```bash
git status
git diff
```

Stage one task group at a time. Keep the current task's changes separate from changes attributed to previously completed tasks. Follow section 1.6.11 when a change belongs to a previously completed task.

Stage only the files in the task group being committed:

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

### 1.6.7. Step 7. Push the Branch

```bash
git push -u origin Task_<TASK_ID>
```

### 1.6.8. Step 8. Create a Pull Request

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

### 1.6.9. Step 9. Review and Merge

- Review the pull request for correctness and scope.
- Resolve review comments and merge conflicts if any.
- Ensure required checks pass.
- Merge the pull request into `main` according to repository permissions and policies.

Do not bypass branch protection or required repository checks.

### 1.6.10. Step 10. Update Task Status and Clean Up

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

### 1.6.11. Git Commit Management for Previously Completed Tasks

#### 1.6.11.1. Core Principle

When work on a new task requires changes to code, documentation, or configuration introduced by a previously completed task, keep those changes distinct from the current task's implementation. Preserve traceability to the task that introduced the affected content.

#### 1.6.11.2. Commit Requirements

For changes to previously completed tasks:

1. Identify the original task ID associated with the content being changed.
2. Create a separate commit for each previously completed task that requires changes.
3. Use this commit message format:

```text
Modify <TASK_ID>: <description of changes>
```

4. Do not combine changes belonging to different previous tasks in one commit.
5. Combine multiple related changes for the same previous task into one commit when appropriate.
6. Do not change a previous task's ID or status merely because its implementation or documentation has been updated.

#### 1.6.11.3. Multiple Previous Tasks Example

If current task `CURHCMUTE_010` requires changes to content from three completed tasks, create three separate commits:

| Original Task | Required Modification | Commit Message |
|---|---|---|
| CURHCMUTE_001 | Update project architecture documentation | `Modify CURHCMUTE_001: Update architecture documentation` |
| CURHCMUTE_003 | Correct document processing instructions | `Modify CURHCMUTE_003: Correct processing instructions` |
| CURHCMUTE_005 | Update retrieval configuration | `Modify CURHCMUTE_005: Update retrieval configuration` |

Keep the implementation of `CURHCMUTE_010` in its own current-task commit.

#### 1.6.11.4. Task Attribution

- Use existing task documentation, Git history, task descriptions, and project structure to identify the original task.
- Do not assign a task ID arbitrarily. If the original task cannot be identified confidently, report the ambiguity and ask for clarification rather than inventing an ID.
- Do not change task IDs or statuses for previously completed tasks as part of this attribution.

#### 1.6.11.5. Git Workflow Integration

Before committing, review the changed files and diff, separate current-task changes from changes to previously completed tasks, and group the latter by original task ID. Stage and commit each group separately, then inspect the commit history to confirm each change has the correct attribution. Keep all task-group commits on the current task branch. Use the current task's commit format from Step 6 for current-task changes and the `Modify <TASK_ID>: <description of changes>` format for previously completed-task changes. Push and merge only according to the existing project workflow; do not bypass required checks or branch protection.

## 1.7. Documentation Guidelines

- Read relevant documentation before implementing a task.
- Update documentation when implementation changes affect documented behavior, APIs, architecture, configuration, or setup procedures.
- Keep documentation consistent with the actual implementation.
- Do not duplicate large sections of existing documentation unnecessarily.
- Do not treat outdated documentation as proof that a feature currently exists.

## 1.8. Security and Reliability

- Never expose credentials or sensitive information.
- Apply authentication and authorization where required.
- Validate and sanitize untrusted input.
- Handle failures gracefully.
- Avoid logging sensitive user data.
- Consider privacy, data integrity, and access control when modifying user-related functionality.
- Avoid introducing security vulnerabilities through dependencies, APIs, file processing, or database operations.

## 1.9. Final Task Report

After completing a task, provide a concise report containing:

1. **Task:** Task ID and title.
2. **Implementation:** Summary of completed changes.
3. **Files Changed:** Important modified or added files.
4. **Verification:** Tests and checks actually executed, including results.
5. **GitHub:** Branch, commit, and pull request information when available.
6. **Task Status:** Current status (`pending` or `done`).
7. **Limitations:** Outstanding issues, failed checks, or work requiring follow-up.

List each change group with its associated task ID and commit ID when prior completed-task content was modified.

Never report a task as completed if its required implementation or verification is incomplete.

---

**Core Principle:** Understand the existing project before changing it, follow the established requirements and conventions, make only necessary changes, verify the implementation, and integrate changes through the approved Git workflow.
