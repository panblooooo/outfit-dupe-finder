
const API_BASE = (
  import.meta.env.VITE_API_BASE_URL ||
  "http://127.0.0.1:8000"
).replace(/\/$/, "");

const TOKEN_KEY = "odf_access_token";


function getToken() {
  return sessionStorage.getItem(TOKEN_KEY);
}


function saveToken(token) {
  sessionStorage.setItem(TOKEN_KEY, token);
}


function clearToken() {
  sessionStorage.removeItem(TOKEN_KEY);
}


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

  isAuthenticated: () => Boolean(getToken()),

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

  // =========================
  // REKOMENDASI DUPE
  // =========================

  dupes: (id, maxPrice, limit = 5) =>
    request(
      `/products/${id}/dupes?max_price=${maxPrice}&limit=${limit}`
    ),

    // =========================
  // WISHLIST PREMIUM
  // =========================

  wishlist: () =>
    request("/wishlist"),

  addWishlist: (dupeProductId) =>
    request(`/wishlist/${dupeProductId}`, {
      method: "POST"
    }),

  removeWishlist: (dupeProductId) =>
    request(`/wishlist/${dupeProductId}`, {
      method: "DELETE"
    }),
  
  
    // =========================
  // RIWAYAT PENCARIAN PREMIUM
  // =========================

  history: () =>
    request("/history"),

  removeHistory: (historyId) =>
    request(`/history/${historyId}`, {
      method: "DELETE"
    }),

  clearHistory: () =>
    request("/history", {
      method: "DELETE"
    }),


  // =========================
  // STATUS API
  // =========================

  health: () =>
    request("/health", {
      authenticated: false
    })
};
