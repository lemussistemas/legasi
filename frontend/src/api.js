export class ApiError extends Error {
  constructor(status, body) {
    super(messageFrom(body));
    this.status = status;
    this.body = body;
  }
}

function messageFrom(body) {
  if (!body || typeof body !== 'object') return 'No se pudo completar.';
  if (typeof body.detail === 'string') return body.detail;
  const first = Object.values(body)[0];
  if (Array.isArray(first) && first.length) return String(first[0]);
  if (typeof first === 'string') return first;
  return 'No se pudo completar.';
}

export function csrfToken() {
  const row = document.cookie.split('; ').find((item) => item.startsWith('csrftoken='));
  return row ? decodeURIComponent(row.slice('csrftoken='.length)) : '';
}

export async function ensureCsrf() {
  await fetch('/api/auth/csrf/', { credentials: 'include' });
}

export async function api(path, { method = 'GET', body, form } = {}) {
  const headers = { Accept: 'application/json' };
  if (method !== 'GET' && method !== 'HEAD') headers['X-CSRFToken'] = csrfToken();
  let payload;
  if (form) {
    payload = form;
  } else if (body !== undefined) {
    headers['Content-Type'] = 'application/json';
    payload = JSON.stringify(body);
  }
  let response;
  try {
    response = await fetch(path, { method, credentials: 'include', headers, body: payload });
  } catch {
    throw new ApiError(0, { detail: 'No hay conexión con el servidor.' });
  }
  const text = await response.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      throw new ApiError(response.status, { detail: 'La respuesta no se pudo leer.' });
    }
  }
  if (!response.ok) throw new ApiError(response.status, data);
  return data;
}
