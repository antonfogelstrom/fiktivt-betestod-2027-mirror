// Thrown by src/api.js (and src/mock.js). status 0 = no response (network error or timeout).
// For a 422, `detail` is FastAPI's list of {loc, msg}.
export class ApiError extends Error {
  constructor(status, detail) {
    super(typeof detail === 'string' ? detail : `HTTP ${status}`);
    this.name = 'ApiError';
    this.status = status;
    this.detail = detail;
  }
}
