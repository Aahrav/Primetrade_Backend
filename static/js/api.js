async function parseJsonSafe(res) {
  try {
    return await res.json();
  } catch {
    return {};
  }
}

/** @typedef {{ Authorization?: string }} ApiHeadersShape */

export async function apiRequest(method, path, body = null, options = {}) {
  /** @type {ApiHeadersShape} */
  const headers = {};
  let payload;
  if (body && method !== 'GET' && method !== 'DELETE') {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  if (options.token) headers.Authorization = `Bearer ${options.token}`;

  const res = await fetch(path, {
    method,
    headers,
    body: payload,
  });

  const data = await parseJsonSafe(res);
  const message = typeof data?.error === 'string' ? data.error : '';

  return {
    ok: res.ok,
    status: res.status,
    data,
    error: message || (res.ok ? '' : `${res.status} ${res.statusText}`),
    details:
      typeof /** @type {{ details?: unknown }} */ (data).details === 'string'
        ? String((/** @type {{ details?: string }} */ (data)).details)
        : undefined,
  };
}

export function getToken() {
  return window.localStorage.getItem('jwt');
}

export function setToken(tok) {
  window.localStorage.setItem('jwt', tok);
}

export function clearToken() {
  window.localStorage.removeItem('jwt');
}
