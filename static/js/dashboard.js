import { apiRequest, clearToken, getToken } from './api.js';

const logoutBtn = document.getElementById('logout');
const userLine = document.getElementById('user-line');
const listMount = document.getElementById('task-list');
const listMsg = document.getElementById('list-msg');
const createMsg = document.getElementById('create-msg');
const createForm = /** @type {HTMLFormElement} */ (document.getElementById('create-form'));
const tpl = /** @type {HTMLTemplateElement} */ (document.getElementById('task-row-template'));

function routeIfNoJwt() {
  const tok = getToken();
  if (!tok) {
    window.location.replace('/login');
  }
  return tok;
}

function toast(el, ok, msg) {
  el.className = ok ? 'msg success' : 'msg error';
  el.textContent = msg;
}

/** @param {HTMLElement} scope */
function attachRowHandlers(scope) {
  scope.querySelectorAll('.task-card').forEach((node) => {
    const article = /** @type {HTMLElement} */ (node);
    const tok = /** @type {string} */ (getToken());
    const sid = Number(article.dataset.taskId);

    article.querySelector('.save')?.addEventListener('click', async () => {
      const sel = article.querySelector('.status');
      const statusVal = sel instanceof HTMLSelectElement ? sel.value : 'pending';
      const descArea = article.querySelector('.description');
      const description = descArea instanceof HTMLTextAreaElement ? descArea.value : '';
      const titleEl = article.querySelector('.title');
      const title = titleEl instanceof HTMLInputElement ? titleEl.value : '';

      const res = await apiRequest(
        'PUT',
        `/api/v1/tasks/${sid}`,
        { title, description, status: statusVal },
        { token: tok },
      );

      toast(listMsg, res.ok, res.ok ? `Task #${sid} saved` : `${res.details || res.error}`);
      await loadTasks();
    });

    article.querySelector('.delete')?.addEventListener('click', async () => {
      const res = await apiRequest('DELETE', `/api/v1/tasks/${sid}`, null, { token: tok });
      toast(listMsg, res.ok, res.ok ? 'Task deleted' : `${res.details || res.error}`);
      await loadTasks();
    });
  });
}

async function loadTasks() {
  const tok = getToken();
  if (!tok) return;
  toast(listMsg, true, '');
  const res = await apiRequest('GET', '/api/v1/tasks', null, { token: tok });

  const body = /** @type {{ tasks?: unknown }} */ (/** @type {unknown} */ (res.data));
  const rows = Array.isArray(body?.tasks) ? body.tasks : [];

  /** @typedef {{ id: number }} Row */
  /** @typedef {{ id: number, title?: string, description?: string|null, status?: string, owner?: {email?: string, name?: string} }} TaskRow */

  /** @type {TaskRow[]} */
  const uiTasks =
    rows.filter((row) =>
      !!row &&
      typeof row === 'object' &&
      'id' in row &&
      typeof /** @type {{ id: number }} */ (row).id === 'number',
    );

  if (!res.ok) {
    toast(listMsg, false, `${res.details || res.error}`);
    listMount.innerHTML = '';
    return;
  }

  listMount.innerHTML = '';
  for (const t of uiTasks) {
    const frag = tpl.content.cloneNode(true);
    const root = frag.querySelector('.task-card');
    if (!root || !(root instanceof HTMLElement)) continue;

    root.dataset.taskId = String(t.id);

    const titleInput = frag.querySelector('.title');
    if (titleInput instanceof HTMLInputElement) titleInput.value = t.title || '';

    const desc = frag.querySelector('.description');
    if (desc instanceof HTMLTextAreaElement) desc.value = t.description || '';

    const statusSel = frag.querySelector('.status');
    if (statusSel instanceof HTMLSelectElement) statusSel.value = t.status || 'pending';

    if (t.owner && typeof t.owner === 'object' && t.owner.email) {
      const subtitle = document.createElement('small');
      subtitle.className = 'muted';
      subtitle.textContent = `Owner: ${t.owner.name ?? ''} (${t.owner.email})`;
      frag.querySelector('header')?.after(subtitle);
    }

    listMount.appendChild(frag);
  }

  attachRowHandlers(listMount);
}

async function loadMe(tok) {
  const res = await apiRequest('GET', '/api/v1/auth/me', null, { token: tok });
  const me = /** @type {{ name?: string, email?: string, role?: string }} */ (
    /** @type {unknown} */ (res.data)
  );
  userLine.textContent = res.ok
    ? `${me?.name ?? 'User'} — ${me?.email ?? ''} (${me?.role ?? ''})`
    : 'Signed in';
}

createForm.addEventListener('submit', async (e) => {
  e.preventDefault();
  const tok = getToken();
  if (!tok) return;

  toast(createMsg, true, '');
  const fd = new FormData(createForm);
  const body = Object.fromEntries(fd.entries());
  const res = await apiRequest('POST', '/api/v1/tasks', body, { token: tok });

  if (res.ok) {
    toast(createMsg, true, 'Task created!');
    createForm.reset();
    await loadTasks();
    return;
  }

  toast(createMsg, false, `${res.details || res.error}`);
});

logoutBtn?.addEventListener('click', () => {
  clearToken();
  window.location.href = '/login';
});

const jwt = routeIfNoJwt();
if (jwt) {
  loadMe(jwt).then(() => {});
  loadTasks().then(() => {});
}
