# Use case specifications

## Scope

These proposed use cases describe the user-facing workflows of the HCMUTE University Regulations Chatbot. They use the three user types in the [stakeholder definitions](stakeholders-and-users.md) and refer to the [functional requirements](srs-functional-requirements.md). Administrator chat behavior and quota remain open decisions.

## UC-001 Casual chat

**Actor** Casual user

**Trigger** A person opens the chatbot and asks a regulation question without an account.

**Preconditions** The chat interface is available and a regulation index has been prepared.

**Main flow**

1. The user enters a question in Vietnamese.
2. The system creates or resumes the current casual session and checks the remaining allowance.
3. The system uses relevant conversation context, retrieves matching passages and generates a response.
4. The interface displays the streamed answer with section, PDF page and line references.
5. The system records usage and displays the remaining session allowance.
6. The user may ask a follow-up in the same session or open a citation.

**Alternative flows**

- An empty question is rejected with a message requesting input.
- When evidence is insufficient, the system explains the limitation and avoids an unsupported answer.
- When the 10,000-token allowance is exhausted, the system explains the limit and does not start another answer.
- If a provider or stream fails, the interface displays an incomplete or failed state and records available usage.

**Postconditions** The session contains the question and available response state. Recorded usage and citations can be inspected for completed requests.

**Requirements** FR-009 through FR-017, FR-021 through FR-025.

## UC-002 Register an account

**Actor** Casual user

**Trigger** A user selects registration from the account interface.

**Preconditions** The registration form is available.

**Main flow**

1. The user enters an email and the requested profile details.
2. The system validates the submitted fields and creates the account.
3. The system records the account creation and update timestamps.
4. The interface confirms registration and presents the login option.

**Alternative flows**

- A duplicate email produces a clear message and offers the login option.
- Missing or invalid profile fields are identified so the user can correct them.
- If account creation fails, the interface reports the failure without claiming success.

**Postconditions** A successfully created account contains the email, username, avatar URL when provided and timestamps.

**Requirements** FR-018, FR-021, FR-022.

## UC-003 Log in

**Actor** Registered user

**Trigger** A user selects login and submits the email-based login form.

**Preconditions** The user has an existing account.

**Main flow**

1. The user submits the requested login information.
2. The system processes the login and establishes the signed-in session.
3. The interface displays the registered user’s account and conversation navigation.
4. The user can open chat or saved history.

**Alternative flows**

- An unsuccessful login displays a clear failure state and allows another attempt.
- If the service is unavailable, the interface reports the problem and offers a retry.

**Postconditions** A successful login makes the registered user’s account features available.

**Requirements** FR-018, FR-020 through FR-022.

## UC-004 Registered chat

**Actor** Registered user

**Trigger** A signed-in user starts a conversation or continues an existing one.

**Preconditions** The user is signed in and the regulation index is available.

**Main flow**

1. The user opens a conversation and submits a question.
2. The system checks the registered session allowance and loads relevant prior turns.
3. The system rewrites contextual follow-ups, retrieves passages and generates a grounded answer.
4. The interface streams the answer and displays source citations.
5. The system saves the message sequence and usage for the conversation.
6. The interface displays the remaining allowance.

**Alternative flows**

- The system uses the original question if rewriting fails to produce a usable query.
- An unsupported question receives an insufficient-evidence response.
- At the 50,000-token session limit, the interface reports exhaustion before another answer begins.
- An interrupted response is marked incomplete and available usage is recorded.

**Postconditions** The conversation and its usage are available for subsequent turns and history display.

**Requirements** FR-009 through FR-017, FR-020 through FR-025.

## UC-005 Reopen conversation history

**Actor** Registered user

**Trigger** The user selects conversation history.

**Preconditions** The user is signed in.

**Main flow**

1. The system lists the user’s saved conversations.
2. The user selects a conversation.
3. The system displays its messages in order, including available citations.
4. The user may open a source reference or continue the conversation.

**Alternative flows**

- With no saved conversations, the interface shows an empty state and a way to start a chat.
- If a conversation cannot be loaded, the interface displays an error and a retry option.
- Continuing a conversation with an exhausted allowance displays the quota message.

**Postconditions** The selected history is displayed, with any new messages saved to the conversation.

**Requirements** FR-010, FR-016, FR-020 through FR-025.

## UC-006 Review monthly usage

**Actor** Administrator

**Trigger** The administrator opens the usage dashboard or selects a month.

**Preconditions** The administrator dashboard is available.

**Main flow**

1. The administrator selects a month.
2. The system aggregates recorded embedding input, rewriting input and output, and generation input and output tokens.
3. The system calculates estimated costs for indexing, rewriting and generation using the configured rates.
4. The dashboard displays the selected month, stage breakdowns and totals.
5. The administrator may select another month to compare usage.

**Alternative flows**

- A month without events displays an empty state.
- Missing usage or rate information is identified as unavailable for the affected estimate.
- If loading fails, the dashboard shows an error and permits a retry.

**Postconditions** The selected month’s recorded usage and available cost estimates are displayed.

**Requirements** FR-023, FR-026 through FR-028.

## UC-007 Update account profile

**Actor** Registered user

**Trigger** The user opens the profile screen and requests an update.

**Preconditions** The user is signed in and the account profile is available.

**Main flow**

1. The system displays the current email, username and avatar URL.
2. The user edits the available profile fields and submits the changes.
3. The system validates and saves the changes and records the update timestamp.
4. The interface displays the updated profile and confirms the save.

**Alternative flows**

- Invalid field values are identified so the user can correct them.
- If saving fails, the interface reports the failure and allows a retry.

**Postconditions** A successful update is reflected in the account profile and its last update timestamp.

**Requirements** FR-018, FR-019, FR-021, FR-022.

## Review notes

- Confirm whether administrators also use chat and which allowance would apply.
- Confirm conversation retention and whether a casual conversation should be transferred after registration.
- Validate these flows against the final interface design and API specification as those documents are produced.
