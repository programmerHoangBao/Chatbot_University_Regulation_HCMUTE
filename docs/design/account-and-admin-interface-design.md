# Account and administrator screen design

## Preview

Open the local wireframes in a browser. The review controls switch between screens, desktop and 390-pixel mobile layouts, and example states. All data and form confirmations are illustrative. No API is called.

- [Casual chat](wireframes/casual-chat.html)
- [Registered account](wireframes/registered-account.html)
- [Registered conversation history](wireframes/registered-history.html)
- [Administrator monthly usage](wireframes/admin-usage.html)

The screens follow the [stakeholder needs](../requirements/stakeholders-and-users.md), [functional requirements](../requirements/srs-functional-requirements.md) and [API contract](api-contract.md). The [chat design](chat-interface-design.md) describes the full conversation and citation interaction.

## Navigation and layout

| User type | Entry and navigation | Expected behavior |
| --- | --- | --- |
| Casual | Open chat directly. The header offers “Đăng nhập” to enter the account flow. | Show the 10,000-token session allowance, question composer and expandable source references. No saved account history is shown. |
| Registered | Use “Đăng nhập” or “Đăng ký”, then open “Hồ sơ” or “Lịch sử hội thoại”. | Display and edit the profile, open a saved conversation, start a new conversation and continue within the selected session. Show the 50,000-token session allowance. |
| Administrator | Open the monthly usage dashboard. Select the reporting month. | Show input and output tokens and estimated API cost by stage. Label unavailable prices and months without usage clearly. |

Account screens use a sidebar on wide screens and a wrapping navigation row on narrow screens. Dashboard summary cards stack on mobile and the usage table becomes labeled rows. The interface uses Vietnamese labels. The review controls are in English and sit outside the product preview.

## Account and history states

- Registration collects a display name and email, with an optional avatar URL. Login starts with an email. The account confirmation method remains an open integration decision.
- The profile form shows current values and offers save and reset actions. A successful save displays confirmation. Invalid fields should retain input and show a message beside the field. Duplicate email and unavailable service responses need actionable messages.
- History lists saved conversations and displays the selected conversation with its source references. A new conversation opens the chat workspace. A continuation stays in the selected session.
- Loading states show progress. Errors offer retry where appropriate. Empty history invites a new conversation. An exhausted allowance prevents further submissions in that session.
- Casual chat remains available without an account. Its empty state invites the first question. Loading disables submission, and an error preserves the opportunity to retry.

## Monthly usage states

The month selector controls the report. The example report separates index embedding, query embedding, rewriting and generation. Its illustrative totals are 256,000 input tokens, 28,000 output tokens and USD 0.0984 estimated cost. A month without records shows an empty message. If a rate is unavailable, show the affected cost and total as unknown. Loading and error states retain the month selection.

## Accessibility and implementation notes

Use labeled fields, visible keyboard focus, text labels alongside visual indicators and status announcements for feedback. Keep navigation and source details reachable with a keyboard. Associate table values with their stage and column labels on narrow screens. The preview demonstrates layout and state transitions. Live data, account confirmation, device behavior and assistive technology testing remain for implementation. Administrator chat behavior and its allowance remain undecided.
