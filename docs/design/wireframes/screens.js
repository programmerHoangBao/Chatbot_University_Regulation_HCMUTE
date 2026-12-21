const pages = [
  ['casual', 'Casual chat', 'casual-chat.html'],
  ['account', 'Account', 'registered-account.html'],
  ['history', 'History', 'registered-history.html'],
  ['admin', 'Admin usage', 'admin-usage.html']
];
const labels = { normal: 'Normal', loading: 'Loading', error: 'Error', empty: 'Empty', quota: 'Quota exhausted', missing: 'Missing rates' };
const copy = {
  casual: { loading: 'Đang tìm và tổng hợp nguồn…', error: 'Không thể hoàn tất câu trả lời. Vui lòng thử lại.', empty: 'Bắt đầu hội thoại mới. Hãy nhập câu hỏi về quy chế.', quota: 'Bạn đã dùng hết 10.000 token của phiên này.' },
  account: { loading: 'Đang tải thông tin tài khoản…', error: 'Không thể lưu thông tin. Vui lòng thử lại.', empty: 'Chưa có thông tin tài khoản.' },
  history: { loading: 'Đang tải lịch sử hội thoại…', error: 'Không thể tải hội thoại. Vui lòng thử lại.', empty: 'Chưa có hội thoại đã lưu. Hãy bắt đầu một hội thoại mới.', quota: 'Phiên này đã dùng hết 50.000 token.' },
  admin: { loading: 'Đang tải số liệu sử dụng…', error: 'Không thể tải báo cáo. Vui lòng thử lại.', empty: 'Không có dữ liệu sử dụng trong tháng đã chọn.' }
};
const page = document.body.dataset.page;
const review = document.getElementById('review');
review.innerHTML = '<div class="review-title"><h1>Account and usage wireframes</h1><p>Design preview · illustrative data</p></div>' +
  '<nav aria-label="Wireframe pages">' + pages.map(([id, label, path]) => `<a href="${path}" ${id === page ? 'aria-current="page"' : ''}>${label}</a>`).join('') + '</nav>' +
  '<label>Screen size <span class="size-buttons"><button type="button" data-size="desktop" aria-pressed="true">Desktop</button><button type="button" data-size="mobile" aria-pressed="false">Mobile</button></span></label>' +
  '<label>Preview state <select id="preview-state"></select></label>';
const selector = document.getElementById('preview-state');
const states = document.body.dataset.states.split(' ');
states.forEach(state => selector.add(new Option(labels[state], state)));
const frame = document.querySelector('.preview-frame');
function showState(state) {
  selector.value = state;
  document.querySelectorAll('[data-case]').forEach(el => { el.hidden = el.dataset.case !== (state === 'missing' ? 'normal' : state); });
  const missingNote = document.getElementById('missing-note');
  if (missingNote) missingNote.hidden = state !== 'missing';
  document.querySelectorAll('[data-known-cost]').forEach(el => {
    el.textContent = state === 'missing' ? el.dataset.missingCost : el.dataset.knownCost;
  });
  document.querySelectorAll('.composer textarea, .composer button').forEach(el => { el.disabled = state === 'quota' || state === 'loading'; });
  const month = document.getElementById('month');
  if (month) month.value = state === 'empty' ? '2026-11' : '2026-12';
  document.querySelectorAll('[data-quota]').forEach(el => { el.textContent = state === 'quota' ? 'Còn 0 / 10.000 token' : 'Còn 8.600 / 10.000 token'; });
  const message = document.getElementById('state-message');
  if (message) {
    message.hidden = state === 'normal' || state === 'missing';
    message.className = 'notice ' + (state === 'error' ? 'error' : 'info');
    message.querySelector('p').textContent = copy[page][state] || '';
    message.querySelector('button').hidden = state === 'loading';
  }
}
selector.addEventListener('change', () => showState(selector.value));
document.querySelectorAll('[data-size]').forEach(button => button.addEventListener('click', () => {
  frame.classList.toggle('mobile', button.dataset.size === 'mobile');
  document.querySelectorAll('[data-size]').forEach(b => b.setAttribute('aria-pressed', String(b === button)));
}));
document.querySelectorAll('[data-reset]').forEach(button => button.addEventListener('click', () => showState('normal')));
function showView(name) {
  document.querySelectorAll('[data-view-panel]').forEach(el => { el.hidden = el.dataset.viewPanel !== name; });
  document.querySelectorAll('[data-view]').forEach(b => b.setAttribute('aria-pressed', String(b.dataset.view === name)));
}
document.querySelectorAll('[data-view]').forEach(b => b.addEventListener('click', () => showView(b.dataset.view)));
const requestedView = new URLSearchParams(location.search).get('view');
if (requestedView && [...document.querySelectorAll('[data-view-panel]')].some(el => el.dataset.viewPanel === requestedView)) showView(requestedView);
const month = document.getElementById('month');
if (month) month.addEventListener('change', () => showState(month.value === '2026-11' ? 'empty' : 'normal'));
document.querySelectorAll('[data-demo-form]').forEach(form => form.addEventListener('submit', event => {
  event.preventDefault();
  const feedback = document.getElementById('feedback');
  if (feedback) { feedback.hidden = false; feedback.textContent = form.dataset.confirm || 'Đã cập nhật bản xem trước.'; }
}));
document.querySelectorAll('[data-message]').forEach(button => button.addEventListener('click', () => {
  const feedback = document.getElementById('feedback');
  if (feedback) { feedback.hidden = false; feedback.textContent = button.dataset.message; }
}));
showState('normal');
