# Stakeholders and users

## Purpose

The HCMUTE University Regulations Chatbot helps people find and understand university regulations using answers linked to the official PDF. The system has three user types. The questions below illustrate anticipated needs and do not state university policy.

## Casual users

People using the chatbot without a registered account.

### Goals

- Find an answer to a regulation question without creating an account.
- Understand the answer and check the relevant passage in the official PDF.
- Ask follow-up questions within the current conversation.

### Typical questions

- “Điều kiện để được dự thi cuối kỳ là gì?”
- “Quy định này áp dụng cho những trường hợp nào?”
- “Bạn có thể chỉ rõ điều, trang và dòng chứa quy định đó không?”

### Usage needs

- Immediate access to the chat interface in Vietnamese.
- Clear citations with section or subsection, PDF page and line references.
- Context retained within the conversation so follow-up questions can be understood.
- A visible session allowance of 10,000 tokens and a clear message when it is exhausted.

## Registered users

People who have an account and use the chatbot while signed in.

### Goals

- Ask regulation questions over multiple turns and revisit previous conversations.
- Compare relevant passages and verify the sources behind an answer.
- Manage their account profile and see session usage.

### Typical questions

- “Tóm tắt quy định về học lại và chỉ ra nguồn.”
- “Còn trường hợp học phần có thực hành thì sao?”
- “Tôi còn bao nhiêu token trong phiên này?”

### Usage needs

- Email registration and login, plus profile details including username and avatar URL.
- Conversation history that can be opened from the account interface.
- Vietnamese answers with traceable PDF citations and clear handling of insufficient evidence.
- A visible session allowance of 50,000 tokens and notice when it is exhausted.

## Administrators

People responsible for monitoring system usage and estimated model costs through the administrative dashboard.

### Goals

- Review monthly token consumption by processing stage.
- Understand estimated API costs for indexing, query rewriting and answer generation.
- Identify changes in usage that merit further investigation.

### Typical questions

- “Tháng này mỗi giai đoạn đã sử dụng bao nhiêu token?”
- “Chi phí ước tính cho việc lập chỉ mục tài liệu là bao nhiêu?”
- “Chi phí tạo câu trả lời trong tháng này thay đổi thế nào so với tháng trước?”

### Usage needs

- A Vietnamese dashboard with a month selector and stage-level usage and cost breakdowns.
- Separate counts for embedding input, rewriting input and output, and generation input and output tokens.
- Clear labels for estimated costs and months with no recorded usage.
- Administrator session quota and whether administrators also use standard chat features remain to be defined.

## Scope and open decisions

The three user types and the two chat quotas follow the supplied project requirements. Typical questions and goals are proposed examples for requirements validation. Confirm the administrator quota and chat behavior before specifying those rules in the SRS. Confirm any conversation retention policy before implementation.
