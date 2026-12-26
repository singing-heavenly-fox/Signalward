/* Signalward — dashboard state, polling, sidebar, modals, alert feed */

import { api } from "./api.js";
import { DiffViewer } from "./diff_viewer.js";

let state = {
  monitors: [],
  selectedId: null,
  alerts: [],
  pollInterval: null,
  mockMode: false,
};

const els = {
  headerStatus: document.getElementById("status-chip"),
  monitorList: document.getElementById("monitor-list"),
  btnAdd: document.getElementById("btn-add"),
  btnCheck: document.getElementById("btn-check"),
  btnSim: document.getElementById("btn-sim"),
  modalAdd: document.getElementById("modal-add"),
  modalClose: document.getElementById("modal-close"),
  modalCancel: document.getElementById("modal-cancel"),
  formAdd: document.getElementById("form-add"),
  inputName: document.getElementById("input-name"),
  inputTarget: document.getElementById("input-target"),
  labelTarget: document.getElementById("label-target"),
  inputKeywords: document.getElementById("input-keywords"),
  inputType: document.getElementById("input-type"),
  inputInterval: document.getElementById("input-interval"),
  statTotal: document.getElementById("stat-total"),
  statActive: document.getElementById("stat-active"),
  statAlerts: document.getElementById("stat-alerts"),
  statUnread: document.getElementById("stat-unread"),
  alertList: document.getElementById("alert-list"),
  diffContainer: document.getElementById("diff-container"),
  diffTitle: document.getElementById("diff-title"),
  btnClearDiff: document.getElementById("btn-clear-diff"),
  toast: document.getElementById("toast"),
};

const diffViewer = new DiffViewer(els.diffContainer);

function toast(msg, kind = "info") {
  els.toast.textContent = msg;
  els.toast.className = "toast show";
  setTimeout(() => els.toast.classList.remove("show"), 2500);
}

async function init() {
  try {
    const health = await api.health();
    state.mockMode = !!health.mock_mode;
    els.headerStatus.textContent = state.mockMode ? "MOCK MODE" : "LIVE";
    els.headerStatus.className = "status-chip ok";
  } catch (e) {
    els.headerStatus.textContent = "OFFLINE";
    els.headerStatus.className = "status-chip";
    toast("Backend unreachable. Is the server running?", "error");
  }
  renderStats();
  loadMonitors();
  loadAlerts();
  startPoll();
}

function startPoll() {
  if (state.pollInterval) clearInterval(state.pollInterval);
  state.pollInterval = setInterval(async () => {
    await loadAlerts();
    renderStats();
  }, 5000);
}

async function loadMonitors() {
  try {
    state.monitors = await api.listMonitors();
    renderMonitorList();
    renderStats();
  } catch (e) {
    toast("Failed to load monitors", "error");
  }
}

function renderMonitorList() {
  els.monitorList.innerHTML = "";
  if (state.monitors.length === 0) {
    els.monitorList.innerHTML = `
      <div class="empty-state" style="height:auto;padding:24px 16px;">
        <div>No monitors yet</div>
        <div style="font-size:12px;color:var(--muted);margin-top:6px;">Add your first URL or topic monitor.</div>
      </div>
    `;
    return;
  }
  for (const m of state.monitors) {
    const item = document.createElement("div");
    item.className = `monitor-item ${m.id === state.selectedId ? "selected" : ""}`;
    item.dataset.id = m.id;
    item.innerHTML = `
      <div class="name">${escapeHtml(m.name)}</div>
      <div class="target" title="${escapeHtml(m.target)}">${escapeHtml(m.target)}</div>
      <div class="meta">
        <span class="badge ${m.monitor_type === "topic" ? "type-topic" : "type-url"}">${escapeHtml(m.monitor_type)}</span>
        <span class="badge ${m.active ? "active" : ""}">${m.active ? "active" : "paused"}</span>
        <span class="monitor-actions">
          <button type="button" class="small js-toggle">${m.active ? "Pause" : "Resume"}</button>
          <button type="button" class="small danger js-delete">Del</button>
        </span>
      </div>
    `;
    item.onclick = () => selectMonitor(m.id);
    item.querySelector(".js-toggle").onclick = async (e) => {
      e.stopPropagation();
      try {
        await api.updateMonitor(m.id, { active: !m.active });
        await loadMonitors();
        renderStats();
        toast(m.active ? "Monitor paused" : "Monitor resumed");
      } catch (err) {
        toast("Update failed: " + err.message, "error");
      }
    };
    item.querySelector(".js-delete").onclick = async (e) => {
      e.stopPropagation();
      try {
        await api.deleteMonitor(m.id);
        if (state.selectedId === m.id) state.selectedId = null;
        await loadMonitors();
        renderStats();
        toast("Monitor deleted");
      } catch (err) {
        toast("Delete failed: " + err.message, "error");
      }
    };
    els.monitorList.appendChild(item);
  }
}

async function selectMonitor(id) {
  state.selectedId = id;
  renderMonitorList();
  const m = state.monitors.find((x) => x.id === id);
  if (!m) return;
  try {
    const res = await api.checkMonitor({ monitor_id: id });
    renderDiff(res);
    toast(res.changed ? "Change detected!" : "No change since last check.", res.changed ? "warn" : "info");
    loadAlerts();
    renderStats();
  } catch (e) {
    toast("Check failed: " + e.message, "error");
  }
}

function renderDiff(res) {
  els.diffTitle.textContent = res.url || "Diff";
  diffViewer.render(res.diff || "");
}

async function loadAlerts() {
  try {
    state.alerts = await api.listAlerts(false);
    renderAlerts();
    renderStats();
  } catch (e) {
    /* silent on poll failure */
  }
}

function formatTimestamp(ts) {
  if (!ts) return "";
  const iso = ts.includes("T") ? ts : ts.replace(" ", "T") + "Z";
  const d = new Date(iso);
  return Number.isNaN(d.getTime()) ? ts : d.toLocaleString();
}

function renderAlerts() {
  els.alertList.innerHTML = "";
  if (state.alerts.length === 0) {
    els.alertList.innerHTML = `
      <div class="empty-state" style="height:auto;padding:16px;">
        <div>No alerts yet</div>
      </div>
    `;
    return;
  }
  for (const a of state.alerts) {
    const item = document.createElement("div");
    item.className = `alert-item ${a.read ? "" : "unread"}`;
    item.innerHTML = `
      <div class="alert-head">
        <div class="alert-title">${escapeHtml(a.title || "Untitled alert")}</div>
        <span class="alert-sev ${escapeHtml(a.severity)}">${escapeHtml(a.severity)}</span>
      </div>
      <div class="alert-meta">
        <span>${escapeHtml(formatTimestamp(a.created_at))}</span>
        <span>${escapeHtml(a.url || "")}</span>
      </div>
      <div class="alert-summary">${escapeHtml(a.summary || "")}</div>
    `;
    item.onclick = async () => {
      try {
        const d = await api.getAlertDiff(a.id);
        els.diffTitle.textContent = `Alert #${a.id} — ${a.title || ""}`;
        diffViewer.render(d.diff || "");
        if (!a.read) {
          await api.markAlertRead(a.id);
          await loadAlerts();
        }
      } catch (e) {
        toast("Failed to load diff", "error");
      }
    };
    els.alertList.appendChild(item);
  }
}

function renderStats() {
  const total = state.monitors.length;
  const active = state.monitors.filter((m) => m.active).length;
  const alerts = state.alerts.length;
  const unread = state.alerts.filter((a) => !a.read).length;
  els.statTotal.textContent = total;
  els.statActive.textContent = active;
  els.statAlerts.textContent = alerts;
  els.statUnread.textContent = unread;
}

/* Add monitor modal */
function updateTargetInputMode() {
  const isTopic = els.inputType.value === "topic";
  els.labelTarget.textContent = isTopic ? "Topic query" : "Target URL";
  els.inputTarget.placeholder = isTopic
    ? "e.g. AI regulation updates"
    : "https://example.com/pricing";
}

els.inputType.onchange = updateTargetInputMode;

els.btnAdd.onclick = () => {
  els.formAdd.reset();
  updateTargetInputMode();
  els.modalAdd.classList.add("open");
};
els.modalClose.onclick = () => els.modalAdd.classList.remove("open");
els.modalCancel.onclick = () => els.modalAdd.classList.remove("open");
els.modalAdd.onclick = (e) => {
  if (e.target === els.modalAdd) els.modalAdd.classList.remove("open");
};

els.formAdd.onsubmit = async (e) => {
  e.preventDefault();
  const rawKeywords = (els.inputKeywords.value || "")
    .split(",")
    .map((k) => k.trim())
    .filter(Boolean);
  const payload = {
    name: els.inputName.value.trim(),
    target: els.inputTarget.value.trim(),
    monitor_type: els.inputType.value,
    keywords: rawKeywords,
    interval_seconds: parseInt(els.inputInterval.value || "3600", 10),
    active: true,
  };
  try {
    const created = await api.createMonitor(payload);
    els.modalAdd.classList.remove("open");
    state.selectedId = created.id;
    await loadMonitors();
    renderStats();
    toast("Monitor created");
  } catch (err) {
    toast("Create failed: " + err.message, "error");
  }
};

/* Check / simulate buttons */
els.btnCheck.onclick = async () => {
  if (!state.selectedId) {
    toast("Select a monitor first", "warn");
    return;
  }
  selectMonitor(state.selectedId);
};

els.btnSim.onclick = async () => {
  const payload = state.selectedId
    ? { monitor_id: state.selectedId }
    : { target: "https://example.com" };
  try {
    const res = await api.simulateMonitor(payload);
    const sim = res.simulation || res;
    renderDiff(sim);
    await loadAlerts();
    renderStats();
    toast(sim.changed ? "Simulated change detected!" : "Simulation complete", "info");
  } catch (err) {
    toast("Simulation failed: " + err.message, "error");
  }
};

els.btnClearDiff.onclick = () => {
  diffViewer.render("");
  els.diffTitle.textContent = "Diff";
};

function escapeHtml(s) {
  if (s == null) return "";
  const div = document.createElement("div");
  div.textContent = s;
  return div.innerHTML;
}

init();
