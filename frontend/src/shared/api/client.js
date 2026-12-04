const API_ROOT = import.meta.env.VITE_API_URL || "http://localhost:8000/api";

async function request(path, { token, ...options } = {}) {
  const headers = new Headers(options.headers || {});
  if (token) headers.set("Authorization", `Bearer ${token}`);
  if (options.body && !(options.body instanceof FormData)) headers.set("Content-Type", "application/json");
  const response = await fetch(`${API_ROOT}${path}`, { ...options, headers });
  const payload = response.status === 204 ? null : await response.json().catch(() => null);
  if (!response.ok) {
    const detail = payload?.detail || Object.values(payload || {}).flat().join(" ") || `Request failed (${response.status})`;
    throw new Error(detail);
  }
  return payload;
}

export const api = {
  request,
  login: (credentials) => request("/auth/token/", { method: "POST", body: JSON.stringify(credentials) }),
  register: (details) => request("/auth/register/", { method: "POST", body: JSON.stringify(details) }),
  me: (token) => request("/auth/me/", { token }),
  complaints: (token) => request("/complaints/", { token }),
  summary: (token) => request("/analytics/summary/", { token }),
  recommendations: (token) => request("/analytics/recommendations/", { token }),
  createComplaint: (token, complaint) => {
    const body = new FormData();
    Object.entries(complaint).forEach(([key, value]) => {
      if (value !== null && value !== undefined && value !== "") body.append(key, value);
    });
    return request("/complaints/", { token, method: "POST", body });
  },
  updateProgress: (token, id, update) => {
    const hasFile = update.repair_photo instanceof File;
    if (hasFile) {
      const body = new FormData();
      Object.entries(update).forEach(([key, value]) => {
        if (key !== "repair_photo_preview" && value !== null && value !== undefined && value !== "") body.append(key, value);
      });
      return request(`/complaints/${id}/progress/`, { token, method: "PATCH", body });
    }
    return request(`/complaints/${id}/progress/`, { token, method: "PATCH", body: JSON.stringify(update) });
  },
};