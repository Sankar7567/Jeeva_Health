export function getApiBase() {
  return localStorage.getItem("jc_api_base") || `http://${window.location.hostname}:8000/api/v1`;
}

export function getToken() {
  return localStorage.getItem("jc_token");
}

export function setToken(token) {
  if (token) localStorage.setItem("jc_token", token);
  else localStorage.removeItem("jc_token");
}

export async function apiFetch(path, options = {}) {
  const headers = { ...(options.headers || {}) };
  const token = getToken();
  if (token) headers["Authorization"] = `Bearer ${token}`;
  if (options.body && !(options.body instanceof FormData) && !headers["Content-Type"]) {
    headers["Content-Type"] = "application/json";
  }

  const res = await fetch(`${getApiBase()}${path}`, { ...options, headers });
  if (res.status === 401) {
    setToken(null);
  }
  const contentType = res.headers.get("content-type") || "";
  if (contentType.includes("application/pdf")) {
    if (!res.ok) throw new Error(`HTTP ${res.status}`);
    return await res.blob();
  }
  const data = contentType.includes("application/json") ? await res.json() : await res.text();
  if (!res.ok) {
    const msg = typeof data === "object" && data?.detail ? JSON.stringify(data.detail) : String(data);
    throw new Error(msg || `HTTP ${res.status}`);
  }
  return data;
}
