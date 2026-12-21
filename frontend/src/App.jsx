import { useRef, useState } from 'react';

const examples = [
  'Điều kiện dự thi cuối kỳ là gì?',
  'Quy định về học lại như thế nào?',
  'Làm sao để tra cứu quy chế đào tạo?',
];

export default function App() {
  const [question, setQuestion] = useState('');
  const [notice, setNotice] = useState('');
  const input = useRef(null);

  function selectExample(example) {
    setQuestion(example);
    setNotice('');
    input.current?.focus();
  }

  function handleSubmit(event) {
    event.preventDefault();
    if (question.trim()) {
      setNotice('Chức năng trả lời sẽ được kết nối trong bước phát triển tiếp theo.');
    }
  }

  return (
    <>
      <header className="site-header">
        <div className="header-inner">
          <span className="brand-mark" aria-hidden="true">H</span>
          <div>
            <div className="brand-name">Trợ lý quy chế HCMUTE</div>
            <div className="brand-caption">Tra cứu văn bản quy định</div>
          </div>
        </div>
      </header>
      <main className="page">
        <section className="welcome" aria-labelledby="welcome-title">
          <div className="eyebrow">Tra cứu quy chế</div>
          <h1 id="welcome-title">Bạn muốn tìm hiểu điều gì?</h1>
          <p className="intro">Đặt câu hỏi bằng tiếng Việt để tra cứu quy định của trường và xem nguồn tham khảo.</p>
          <div className="examples" aria-label="Câu hỏi gợi ý">
            {examples.map((example) => (
              <button key={example} type="button" onClick={() => selectExample(example)}>
                {example}
              </button>
            ))}
          </div>
          <form className="question-form" onSubmit={handleSubmit}>
            <label htmlFor="question">Câu hỏi của bạn</label>
            <textarea
              id="question"
              ref={input}
              value={question}
              onChange={(event) => { setQuestion(event.target.value); setNotice(''); }}
              placeholder="Nhập câu hỏi về quy chế…"
              rows="3"
              required
            />
            <div className="form-footer">
              <span>Chỉ sử dụng nguồn quy chế được cung cấp.</span>
              <button className="send-button" type="submit">Gửi câu hỏi</button>
            </div>
            {notice && <p className="notice" role="status">{notice}</p>}
          </form>
        </section>
      </main>
    </>
  );
}
