import { fireEvent, render, screen } from '@testing-library/react';
import { expect, test } from 'vitest';
import App from '../src/App.jsx';
import { chatPath, exampleQuestion, mockChatFetch } from './fixtures.js';

test('selecting an example fills the question and submitting shows the current notice', () => {
  render(<App />);
  const question = screen.getByRole('textbox', { name: 'Câu hỏi của bạn' });
  fireEvent.click(screen.getByRole('button', { name: exampleQuestion }));
  expect(question.value).toBe(exampleQuestion);
  expect(document.activeElement).toBe(question);

  fireEvent.click(screen.getByRole('button', { name: 'Gửi câu hỏi' }));
  expect(screen.getByRole('status').textContent).toContain('sẽ được kết nối');
});

test('the offline chat stream includes a cited answer and the remaining quota', async () => {
  mockChatFetch();
  const response = await fetch(chatPath, {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ question: exampleQuestion }),
  });
  expect(response.headers.get('Content-Type')).toBe('text/event-stream');

  const events = (await response.text()).trim().split('\n\n').map((block) => {
    const [event, data] = block.split('\n');
    return { name: event.slice('event: '.length), data: JSON.parse(data.slice('data: '.length)) };
  });
  expect(events.map(({ name }) => name)).toEqual(['start', 'delta', 'citation', 'complete']);
  const [start, answer, citation, complete] = events;
  expect(chatPath).toBe(`/api/v1/sessions/${start.data.session_id}/chat`);
  expect(answer.data.text).toContain(`[${citation.data.label}]`);
  expect(complete.data.state).toBe('complete');
  const { limit, used, remaining } = complete.data.allowance;
  expect(used + remaining).toBe(limit);
});
