import { vi } from 'vitest';
import examples from '../../backend/examples/service_contracts.json';

export const exampleQuestion = 'Điều kiện dự thi cuối kỳ là gì?';
export const chatPath = `/api/v1/sessions/${examples.message.session_id}/chat`;

// The browser receives chat events from FastAPI, never the provider SDK response.
export function mockChatFetch() {
  const { message, chat_usage_event: usage } = examples;
  const used = usage.input_tokens + usage.output_tokens;
  const limit = 10_000;
  const events = [
    ['start', { session_id: message.session_id, message_id: message.message_id }],
    ['delta', { text: message.content }],
    ...message.citations.map((citation) => ['citation', citation]),
    ['complete', { state: message.state, allowance: { limit, used, remaining: limit - used } }],
  ];
  const body = events
    .map(([event, data]) => `event: ${event}\ndata: ${JSON.stringify(data)}\n\n`)
    .join('');
  const fetchMock = vi.fn(async (url, options) => {
    if (url !== chatPath || options?.method !== 'POST') {
      throw new Error('Expected a POST to the sample chat session');
    }
    return new Response(body, { headers: { 'Content-Type': 'text/event-stream' } });
  });
  vi.stubGlobal('fetch', fetchMock);
  return fetchMock;
}
