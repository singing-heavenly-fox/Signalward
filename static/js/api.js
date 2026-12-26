/* Signalward — typed fetch wrappers for /api/* */

const BASE = "";

async function _json(res) {
  if (!res.ok) {
    let detail = res.statusText;
    try {
      const err = await res.json();
      detail = err.detail || JSON.stringify(err);
    } catch (_) { /* ignore */ }
    throw new Error(detail || `Request failed (${res.status})`);
  }
  if (res.status === 204) return null;
  return res.json();
}

export const api = {
  // Health / stats
  health: () => fetch(`${BASE}/api/health`).then(_json),
  stats: () => fetch(`${BASE}/api/stats`).then(_json),

  // Monitors
  listMonitors: () => fetch(`${BASE}/api/monitors`).then(_json),
  getMonitor: (id) => fetch(`${BASE}/api/monitors/${id}`).then(_json),
  createMonitor: (payload) =>
    fetch(`${BASE}/api/monitors`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(_json),
  updateMonitor: (id, patch) =>
    fetch(`${BASE}/api/monitors/${id}`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(patch),
    }).then(_json),
  deleteMonitor: (id) =>
    fetch(`${BASE}/api/monitors/${id}`, { method: "DELETE" }).then(_json),

  // Checks
  checkMonitor: (payload) =>
    fetch(`${BASE}/api/check`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(_json),
  simulateMonitor: (payload) =>
    fetch(`${BASE}/api/simulate`, {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify(payload),
    }).then(_json),

  // Alerts
  listAlerts: (unreadOnly = false) =>
    fetch(`${BASE}/api/alerts${unreadOnly ? "?unread_only=true" : ""}`).then(_json),
  getAlertDiff: (id) =>
    fetch(`${BASE}/api/alerts/${id}/diff`).then(_json),
  markAlertRead: (id) =>
    fetch(`${BASE}/api/alerts/${id}/read`, {
      method: "PATCH",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ read: true }),
    }).then(_json),
};
