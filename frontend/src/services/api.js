// Thin fetch wrapper around the FastAPI backend (proxied by Vite).
const BASE = import.meta.env.VITE_API_BASE_URL || '';

export function buildUrl(path, params = {}) {
  const query = new URLSearchParams(
    Object.entries(params).filter(([, value]) => value !== '' && value != null),
  ).toString();
  return `${BASE}${path}${query ? `?${query}` : ''}`;
}

async function request(url, options) {
  let response;
  try {
    response = await fetch(url, options);
  } catch (error) {
    if (error.name === 'AbortError') throw error;
    throw new Error('Cannot reach the API. Is the backend running on port 8000?');
  }
  const body = await response.json().catch(() => null);
  if (!response.ok) {
    const detail = typeof body?.detail === 'string' ? body.detail : null;
    throw new Error(detail || `Request failed (${response.status}). Is the backend running?`);
  }
  return body;
}

export const getJson = (path, params, signal) => request(buildUrl(path, params), { signal });

export const postJson = (path, body) =>
  request(buildUrl(path), {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: body ? JSON.stringify(body) : undefined,
  });
