
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000"
).replace(/\/$/, "");

const TOKEN_KEY = "odf_access_token";

// =========================
// TOKEN
// =========================

function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}

function saveToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token);
}

function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY);
}

// =========================
// REQUEST API
// =========================

async function request(
  path,
  {
    method = "GET",
    body,
    signal,
    authenticated = true
  } = {}
) {
  const headers = {
    Accept: "application/json"
  };

  if (body !== undefined) {
    headers["Content-Type"] = "application/json";
  }

  const token = getToken();

  if (authenticated && token) {
    headers.Authorization = `Bearer ${token}`;
  }

  const response = await fetch(`${API_BASE}${path}`, {
    method,
    headers,
    body: body !== undefined
      ? JSON.stringify(body)
      : undefined,
    signal
  });

  const result = await response.json().catch(() => ({}));

  if (!response.ok) {
    throw new Error(
      result.detail ||
      "Terjadi kesalahan saat menghubungi server."
    );
  }

  return result;
}

// =========================
// API
// =========================

export const api = {

  // =========================
  // AUTENTIKASI
  // =========================

  register: (email, password) =>
    request("/auth/register", {
      method: "POST",
      authenticated: false,
      body: { email, password }
    }),

  login: async (email, password) => {
    const result = await request("/auth/login", {
      method: "POST",
      authenticated: false,
      body: { email, password }
    });

    if (!result.access_token) {
      throw new Error("Token login tidak ditemukan.");
    }

    saveToken(result.access_token);
    return result;
  },

  verifyEmail: (token) =>
    request("/auth/verify-email", {
      method: "POST",
      authenticated: false,
      body: { token }
    }),

  resendVerification: (email) =>
    request("/auth/resend-verification", {
      method: "POST",
      authenticated: false,
      body: { email }
    }),

  me: () =>
    request("/auth/me"),

  logout: async () => {
    try {
      return await request("/auth/logout", {
        method: "POST"
      });
    } finally {
      clearToken();
    }
  },

  isAuthenticated: () =>
    Boolean(getToken()),

  clearToken,

  // =========================
  // PRODUK
  // =========================

  products: ({
    q = "",
    page = 1,
    perPage = 48,
    signal
  } = {}) =>
    request(
      `/products?page=${page}&per_page=${perPage}&q=${encodeURIComponent(q)}`,
      { signal }
    ),

  product: (id) =>
    request(`/products/${id}`),

  // AI SMART SEARCH
  smartSearch: (query, { signal } = {}) =>
    request("/products/ai-search", {
      method: "POST",
      authenticated: false,
      body: { query },
      signal,
    }),

  // =========================
  // REKOMENDASI DUPE
  // =========================

  dupes: (
    id,
    maxPrice,
    limit = 5,
    filters = {}
  ) => {
    const safeFilters =
      filters && typeof filters === "object"
        ? filters
        : {};

    const params = new URLSearchParams();

    params.set("max_price", String(maxPrice));
    params.set("limit", String(limit));

    params.set(
      "min_score",
      String(safeFilters.min_score ?? 0.5)
    );

    params.set(
      "sort_by",
      safeFilters.sort_by || "similarity_desc"
    );

    for (const key of [
      "warna",
      "bahan",
      "fit",
      "style"
    ]) {
      const value = safeFilters[key];

      if (
        typeof value === "string" &&
        value.trim()
      ) {
        params.set(key, value.trim());
      }
    }

    return request(
      `/products/${encodeURIComponent(id)}/dupes?${params.toString()}`
    );
  },

  // =========================
  // WISHLIST PREMIUM
  // =========================

  wishlist: () =>
    request("/wishlist"),

  addWishlist: (dupeProductId) =>
    request(`/wishlist/${encodeURIComponent(dupeProductId)}`, {
      method: "POST"
    }),

  removeWishlist: (dupeProductId) =>
    request(`/wishlist/${encodeURIComponent(dupeProductId)}`, {
      method: "DELETE"
    }),

  // =========================
  // RIWAYAT PENCARIAN PREMIUM
  // =========================

  history: () =>
    request("/history"),

  removeHistory: (historyId) =>
    request(`/history/${encodeURIComponent(historyId)}`, {
      method: "DELETE"
    }),

  clearHistory: () =>
    request("/history", {
      method: "DELETE"
    }),

  // =========================
  // PEMBAYARAN PREMIUM
  // =========================

  createPayment: () =>
    request("/payments/create", {
      method: "POST"
    }),
  
  // =========================
  // STATUS API
  // =========================

  health: () =>
    request("/health", {
      authenticated: false
    })
};
