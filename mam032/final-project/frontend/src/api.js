// Single place that knows where the API lives.
//
// The bundled app (nginx) talks to /api on the same origin, so there is no CORS
// and no hard-coded localhost port. For `npm run dev`, vite.config.js proxies
// /api to http://localhost:8000.
const ENV = (import.meta && import.meta.env) || {};
const API_BASE = (ENV.VITE_API_BASE || "/api").replace(/\/+$/, "");

const TOKEN_KEY = "fmc_token";

export const tokenStore = {
  get: () => localStorage.getItem(TOKEN_KEY),
  set: (token) => localStorage.setItem(TOKEN_KEY, token),
  clear: () => localStorage.removeItem(TOKEN_KEY),
};

async function request(path, { method = "GET", body, auth = true } = {}) {
  const headers = {};
  if (body !== undefined) headers["Content-Type"] = "application/json";

  const token = tokenStore.get();
  if (auth && token) headers.Authorization = `Bearer ${token}`;

  let res;
  try {
    res = await fetch(`${API_BASE}${path}`, {
      method,
      headers,
      body: body === undefined ? undefined : JSON.stringify(body),
    });
  } catch {
    throw new Error("Cannot reach the server. Is the backend running?");
  }

  const text = await res.text();
  let data = null;
  if (text) {
    try {
      data = JSON.parse(text);
    } catch {
      data = text;
    }
  }

  if (res.status === 401 && auth) {
    tokenStore.clear();
    window.dispatchEvent(new Event("fmc:logout"));
  }

  if (!res.ok) {
    let message = `Request failed (${res.status})`;
    if (data && data.detail) {
      message =
        typeof data.detail === "string"
          ? data.detail
          : Array.isArray(data.detail)
          ? data.detail.map((d) => d.msg || d).join(", ")
          : JSON.stringify(data.detail);
    }
    throw new Error(message);
  }

  return data;
}

const query = (params) => {
  const search = new URLSearchParams();
  Object.entries(params || {}).forEach(([key, value]) => {
    if (value !== undefined && value !== null && value !== "") {
      search.set(key, value);
    }
  });
  const text = search.toString();
  return text ? `?${text}` : "";
};

export const api = {
  base: API_BASE,

  // auth
  register: (payload) =>
    request("/auth/register", { method: "POST", body: payload, auth: false }),
  login: (payload) =>
    request("/auth/login", { method: "POST", body: payload, auth: false }),
  me: () => request("/auth/me"),

  // tickets
  listTickets: (params) => request(`/tickets${query(params)}`),
  searchTickets: (q, mode = "semantic") =>
    request(`/tickets/search${query({ q, mode })}`),
  createTicket: (payload) => request("/tickets", { method: "POST", body: payload }),
  getTicket: (id) => request(`/tickets/${id}`),
  updateStatus: (id, payload) =>
    request(`/tickets/${id}/status`, { method: "PATCH", body: payload }),
  findDuplicates: ({ text, campus, apartment, buildingNo }) =>
    request(
      `/tickets/search-duplicates${query({
        text,
        campus,
        apartment,
        building_no: buildingNo,
      })}`
    ),

  // notifications
  notifications: () => request("/notifications"),
  unreadCount: () => request("/notifications/unread-count"),
  markRead: (id) => request(`/notifications/${id}/read`, { method: "POST" }),
  markAllRead: () => request("/notifications/read-all", { method: "POST" }),

  // admin
  stats: () => request("/admin/stats"),
  users: () => request("/admin/users"),
  setRole: (id, role) =>
    request(`/admin/users/${id}/role`, { method: "PATCH", body: { role } }),
};
