import { apiRequest } from './api.js';

const form = /** @type {HTMLFormElement} */ (document.getElementById('register-form'));
const msg = document.getElementById('msg');

form.addEventListener('submit', async (e) => {
  e.preventDefault();
  msg.className = 'msg';
  msg.textContent = '';
  const fd = new FormData(form);
  const body = Object.fromEntries(fd.entries());

  const res = await apiRequest('POST', '/api/v1/auth/register', body);
  const out = /** @type {{ message?: string }} */ (/** @type {unknown} */(res.data));

  if (res.ok) {
    msg.classList.add('success');
    msg.textContent = out.message || 'User registered successfully';
    setTimeout(() => {
      window.location.href = '/login';
    }, 450);
    return;
  }

  msg.classList.add('error');
  msg.textContent = res.details || res.error || 'Registration failed.';
});
