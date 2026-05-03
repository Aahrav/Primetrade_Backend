import { apiRequest, clearToken, setToken } from './api.js';

const form = /** @type {HTMLFormElement} */ (document.getElementById('login-form'));
const msg = document.getElementById('msg');

clearToken();

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  msg.className = 'msg';
  msg.textContent = '';
  const fd = new FormData(form);

  const res = await apiRequest('POST', '/api/v1/auth/login', {
    email: String(fd.get('email') || ''),
    password: String(fd.get('password') || ''),
  });

  const payload = /** @type {{ token?: string }} */ (/** @type {unknown} */(res.data));
  const tok = typeof payload?.token === 'string' ? payload.token : '';

  if (!res.ok || !tok) {
    msg.classList.add('error');
    msg.textContent = /credential/i.test(String(res.error || ''))
      ? String(res.error || 'Invalid credentials')
      : 'Invalid credentials';
    return;
  }

  setToken(tok);
  window.location.href = '/dashboard';
});
