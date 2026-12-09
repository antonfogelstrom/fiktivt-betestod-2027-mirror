// One function per operationId in fiktivt-betestod-2027-openapi/openapi.yaml (spec 6.3, 7.3).
import { ApiError } from './errors';
import * as mock from './mock';

export { ApiError };

// Must be written exactly like this so Expo inlines it at build time.
// render.yaml sets it for the deployed site; locally we call the dev API.
export const API_URL = process.env.EXPO_PUBLIC_API_URL ?? 'http://localhost:8000';

// EXPO_PUBLIC_API_MOCK=1 serves the spec's fixture data without a backend (until #9 is built).
export const MOCK = process.env.EXPO_PUBLIC_API_MOCK === '1';

// A free-tier cold start takes about a minute.
const TIMEOUT_MS = 75000;

async function request(path, { method = 'GET', body } = {}) {
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), TIMEOUT_MS);
  let response;
  try {
    response = await fetch(`${API_URL}${path}`, {
      method,
      headers: body === undefined ? undefined : { 'Content-Type': 'application/json' },
      body: body === undefined ? undefined : JSON.stringify(body),
      signal: controller.signal,
    });
  } catch (error) {
    const timedOut = error?.name === 'AbortError';
    throw new ApiError(0, timedOut ? 'The API did not answer in time.' : 'Could not reach the API.');
  } finally {
    clearTimeout(timer);
  }

  let payload = null;
  try {
    payload = await response.json();
  } catch {
    // Non-JSON body; the status says enough.
  }
  if (!response.ok) {
    throw new ApiError(response.status, payload?.detail ?? `HTTP ${response.status}`);
  }
  return payload;
}

function query(params) {
  const parts = Object.entries(params)
    .filter(([, v]) => v !== undefined && v !== null && v !== '')
    .map(([k, v]) => `${encodeURIComponent(k)}=${encodeURIComponent(v)}`);
  return parts.length ? `?${parts.join('&')}` : '';
}

// GET /health -> {status: "ok"}
export function health() {
  if (MOCK) return mock.health();
  return request('/health');
}

// POST /berakna -> BerakningResponse
export function berakna(body) {
  if (MOCK) return mock.berakna(body);
  return request('/berakna', { method: 'POST', body });
}

// GET /beslut -> BeslutLista {total, limit, offset, items}
export function listBeslut({ beslut, lan, orsak, limit, offset } = {}) {
  if (MOCK) return mock.listBeslut({ beslut, lan, orsak, limit, offset });
  return request(`/beslut${query({ beslut, lan, orsak, limit, offset })}`);
}

// GET /ansokan/{ansokan_id} -> AnsokanDetalj (404 if unknown)
export function getAnsokan(id) {
  if (MOCK) return mock.getAnsokan(id);
  return request(`/ansokan/${encodeURIComponent(id)}`);
}

// GET /statistik -> Statistik
export function getStatistik() {
  if (MOCK) return mock.getStatistik();
  return request('/statistik');
}

// Human-readable message for any error thrown above.
export function errorMessage(error) {
  if (error instanceof ApiError) {
    if (error.status === 0) return error.message;
    if (error.status === 404) return 'Not found (404).';
    if (Array.isArray(error.detail)) {
      return error.detail.map((d) => `${(d.loc ?? []).slice(1).join('.')}: ${d.msg}`).join('\n');
    }
    return `${error.message} (HTTP ${error.status})`;
  }
  return String(error);
}
