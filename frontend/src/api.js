const API_BASE = import.meta.env.VITE_API_BASE_URL || "";

async function request(path, options = {}) {
  const token = localStorage.getItem("moodwave_token");
  const headers = new Headers(options.headers || {});
  if (token && !headers.has("Authorization")) {
    headers.set("Authorization", `Bearer ${token}`);
  }

  const response = await fetch(`${API_BASE}${path}`, {
    ...options,
    headers,
  });

  if (response.status === 204) {
    return null;
  }

  const data = await response.json().catch(() => ({}));
  if (!response.ok) {
    throw new Error(data.detail || `Request failed (${response.status})`);
  }
  return data;
}

export function getHealth() {
  return request("/health");
}

export function registerUser({ username, password, email }) {
  return request("/api/auth/register", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password, email: email || null }),
  });
}

export function loginUser({ username, password }) {
  return request("/api/auth/login", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ username, password }),
  });
}

export function getProfile() {
  return request("/api/user/profile");
}

export function saveHistoryEntry(entry) {
  return request("/api/user/history", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify(entry),
  });
}

export function deleteHistoryEntry(id) {
  return request(`/api/user/history/${id}`, {
    method: "DELETE",
  });
}

export function clearUserHistory() {
  return request("/api/user/history", {
    method: "DELETE",
  });
}

export function getMusicForEmotion(emotion) {
  return request(`/api/music/${encodeURIComponent(emotion)}`);
}

export function analyzeAndSuggest(fileBlob, filename = "capture.jpg", saveHistory = true) {
  const formData = new FormData();
  formData.append("file", fileBlob, filename);
  return request(`/api/emotion/suggest?save_history=${saveHistory ? "true" : "false"}`, {
    method: "POST",
    body: formData,
  });
}
