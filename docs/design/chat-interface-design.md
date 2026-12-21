# Chat interface design

## Preview

Open the [responsive wireframe](wireframes/chat.html) in a browser. The review controls select desktop or mobile width, casual or registered usage, and the chat, history, citation, loading, error, exhausted allowance, insufficient evidence and empty states. All content is illustrative. The preview runs locally without the API.

The design follows the [stakeholder needs](../requirements/stakeholders-and-users.md), [functional requirements](../requirements/srs-functional-requirements.md), [quality requirements](../requirements/srs-quality-requirements.md) and [API contract](api-contract.md).

## Layout

| Area | Desktop | Mobile |
| --- | --- | --- |
| Navigation | A left sidebar offers a new conversation and saved history for registered users. | A menu opens the history drawer. Selecting a conversation closes it. |
| Conversation | A scrollable message area distinguishes user questions and assistant responses. | Messages use the available width with smaller margins. The composer remains below the scrollable area. |
| Sources | A citation card opens a source detail panel with document version, section, page and line references. | Source detail opens as a bottom sheet. Closing returns to the conversation. |
| Allowance | The header shows remaining tokens and a visual indicator. | The allowance sits below the conversation heading and stays visible above messages. |
| Input | A multiline question field and send action occupy the bottom of the workspace. | The same controls fit the narrow width with a compact send action. |

The wireframe switches to the mobile layout at a container width of 650 pixels or less. The preview's mobile setting uses a 390-pixel frame. The desktop view uses the available width up to 1,160 pixels. The production interface should also adapt to short screens and the on-screen keyboard.

## States and actions

| State | Vietnamese interface behavior |
| --- | --- |
| New conversation | Show “Bắt đầu hội thoại mới” guidance and invite a question. Casual users can start without an account. |
| Chat | Display incoming answer fragments, then attach “Nguồn” references and the remaining allowance. Follow-up questions stay in the current conversation. |
| History | Registered users select a saved conversation from “Lịch sử”. Show messages in order and allow continuation. Casual users have no saved account history. |
| Citation detail | Show the version, section, PDF page and line span. Highlight the referenced passage and provide a way to close the detail view. |
| Loading | Show “Đang tìm và tổng hợp nguồn…” and prevent duplicate submission while the response is pending. |
| Error | Show “Không thể hoàn tất câu trả lời” with a retry action when appropriate. Keep any partial answer marked incomplete. |
| Quota exhausted | Show the used allowance and “Bạn đã dùng hết hạn mức token của phiên này.” Disable the composer for that session. |
| Insufficient evidence | Explain that the available documents do not support an answer. Allow the user to rephrase the question. |

Casual sessions show a 10,000-token limit and registered sessions show 50,000 tokens. Administrator chat behavior remains undecided and is outside this wireframe. The preview's new conversation action illustrates starting another session. The final product must reflect the session policy agreed during implementation.

## Interaction and accessibility

- Use Vietnamese labels and distinguish user and assistant messages with text as well as color.
- Keep the question field labeled, provide visible keyboard focus and announce new response states without reading every streamed fragment repeatedly.
- Open source details from a labeled citation button. Return focus to the invoking control when the panel closes and support Escape.
- On mobile, expose the history menu as a labeled control and close the drawer after selection. Ensure all actions remain reachable with a keyboard.
- Keep source identifiers and page references visible even when the passage cannot be loaded. Present a retry or unavailable state.

## Layout review

Reviewed the wireframe in Chrome at the desktop preview width and the 390-pixel mobile frame. The desktop sidebar and chat workspace fit together. The mobile view stacks the allowance, keeps the composer visible and opens history in a drawer. The citation sheet and exhausted-quota state were checked in the mobile preview. Selecting a saved conversation restored its question.

The preview is a design artifact with sample state transitions. Live streaming, actual PDF rendering, assistive technology testing and device keyboard behavior remain for frontend implementation and testing.
