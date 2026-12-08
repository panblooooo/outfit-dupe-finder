import React, {
  useCallback,
  useEffect,
  useMemo,
  useRef,
  useState
} from "react";

import { api } from "./api";
import "./wishlist-page.css";
import "./history-page.css";
import "./advanced-filters.css";


const CATEGORIES = [
  "Semua",
  "Atasan",
  "Bawahan",
  "Dress",
  "Outer"
];

const formatPrice = (value) =>
  new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0
  }).format(value || 0);

const productName = (p) =>
  p?.nama_produk || "Produk fashion";

const brandName = (p) =>
  p?.brand || p?.brand_lokal || "Brand lokal";

const attributes = (obj = {}) => [
  ["Kategori", obj.kategori || obj.category || "Fashion"],
  [
    "Bahan",
    (obj.bahan || []).join?.(", ") || obj.bahan || "—"
  ],
  [
    "Warna",
    (obj.warna || []).join?.(", ") || obj.warna || "—"
  ],
  [
    "Potongan",
    (obj.fit || []).join?.(", ") || obj.fit || "—"
  ]
];


function Logo({ onHome }) {
  return (
    <a
      className="logo"
      href="#"
      onClick={(e) => {
        e.preventDefault();
        onHome();
      }}
    >
      Dupe finder<span>.</span>
    </a>
  );
}


function ImagePanel({
  src,
  className = "",
  label = "Outfit"
}) {
  return (
    <div className={`image-panel ${className}`}>
      {src ? (
        <img src={src} alt={label} loading="lazy" />
      ) : (
        <div className="image-placeholder">
          <span>DF</span>
          <small>STYLE, MADE LOCAL</small>
        </div>
      )}
    </div>
  );
}


function Header({ onHome, user, onOpenAuth, onLogout, onOpenPremium, onOpenWishlist, onOpenHistory }) {
  return (
    <header className="site-header">
      <Logo onHome={onHome} />

      <div className="header-actions">
        <button
          className="header-button header-primary"
          onClick={onOpenPremium}
        >
          Paket Premium
        </button>

        {user ? (
          <>
            <button
              className="header-button"
              onClick={onOpenWishlist}
            >
              {user.plan === "premium" ? "Wishlist" : "Wishlist Premium"}
            </button>

            <button
              className="header-button"
              onClick={onOpenHistory}
            >
              {user.plan === "premium" ? "Riwayat" : "Riwayat Premium"}
            </button>

            <span className="account-badge">
              {user.email}
              <strong>
                {user.plan === "premium" ? "PREMIUM" : "FREE"}
              </strong>
            </span>

            <button
              className="header-button"
              onClick={onLogout}
            >
              Keluar
            </button>
          </>
        ) : (
          <>
            <button
              className="header-button"
              onClick={() => onOpenAuth("login")}
            >
              Masuk
            </button>

            <button
              className="header-button header-primary"
              onClick={() => onOpenAuth("register")}
            >
              Daftar
            </button>
          </>
        )}
      </div>
    </header>
  );
}


function AuthPanel({
  mode,
  onModeChange,
  onClose,
  onLogin
}) {
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [loading, setLoading] = useState(false);
  const [error, setError] = useState("");
  const [success, setSuccess] = useState("");

  const handleSubmit = async (event) => {
    event.preventDefault();

    setLoading(true);
    setError("");
    setSuccess("");

    try {
      if (mode === "register") {
        await api.register(email, password);

        setSuccess(
          "Registrasi berhasil! Silakan masuk menggunakan akunmu."
        );

        onModeChange("login");
        setPassword("");
      } else {
        await onLogin(email, password);
        onClose();
      }
    } catch (err) {
      setError(err.message);
    } finally {
      setLoading(false);
    }
  };

  return (
    <div className="auth-overlay">
      <section className="auth-card">
        <button
          className="auth-close"
          onClick={onClose}
          aria-label="Tutup"
        >
          ×
        </button>

        <p className="overline">DUPE FINDER ACCOUNT</p>

        <h2>
          {mode === "login" ? "Selamat datang." : "Buat akunmu."}
        </h2>

        <p className="auth-description">
          {mode === "login"
            ? "Masuk untuk menemukan dupe fashion favoritmu."
            : "Daftar gratis dan mulai temukan gaya lokal favoritmu."}
        </p>

        <form onSubmit={handleSubmit}>
          <label className="auth-field">
            Email
            <input
              type="email"
              value={email}
              onChange={(e) => setEmail(e.target.value)}
              placeholder="nama@email.com"
              autoComplete="email"
              required
            />
          </label>

          <label className="auth-field">
            Password
            <input
              type="password"
              value={password}
              onChange={(e) => setPassword(e.target.value)}
              placeholder="Minimal 8 karakter"
              minLength={8}
              maxLength={128}
              autoComplete={
                mode === "login"
                  ? "current-password"
                  : "new-password"
              }
              required
            />
          </label>

          {error && (
            <p className="auth-error">{error}</p>
          )}

          {success && (
            <p className="auth-success">{success}</p>
          )}

          <button
            className="primary-button auth-submit"
            type="submit"
            disabled={loading}
          >
            {loading
              ? "Memproses..."
              : mode === "login"
              ? "Masuk"
              : "Daftar Gratis"}
          </button>
        </form>

        <p className="auth-switch">
          {mode === "login"
            ? "Belum punya akun?"
            : "Sudah punya akun?"}

          <button
            type="button"
            onClick={() => {
              setError("");
              setSuccess("");
              onModeChange(
                mode === "login" ? "register" : "login"
              );
            }}
          >
            {mode === "login" ? "Daftar sekarang" : "Masuk"}
          </button>
        </p>

        {mode === "register" && (
          <p className="auth-free-note">
            Pendaftaran dimulai dengan paket Free.
          </p>
        )}
      </section>
    </div>
  );
}


function PremiumPage({ user, onBack }) {
  const isPremium = user?.plan === "premium";

  return (
    <main className="premium-page">
      <button className="back-link" onClick={onBack}>
        ← Kembali ke katalog
      </button>

      <section className="premium-hero">
        <p className="overline">DUPE FINDER MEMBERSHIP</p>

        <h1>
          Upgrade your style.
          <br />
          <em>Unlock more possibilities.</em>
        </h1>

        <p>
          Temukan lebih banyak alternatif fashion
          dengan pengalaman Dupe Finder Premium.
        </p>
      </section>

      <section className="plan-grid">
        <article className="plan-card">
          <p className="overline">BASIC ACCESS</p>
          <h2>Free</h2>

          <div className="plan-price">
            Rp0 <span>/ selamanya</span>
          </div>

          <div className="plan-divider" />

          <ul>
            <li>✓ Akses katalog produk</li>
            <li>✓ Pencarian produk</li>
            <li>✓ Maksimal 2 rekomendasi dupe</li>
          </ul>

          <button className="plan-button" disabled>
            Paket Gratis
          </button>
        </article>

        <article className="plan-card premium-featured">
          <span className="premium-label">
            RECOMMENDED
          </span>

          <p className="overline">UNLOCK EVERYTHING</p>
          <h2>Premium</h2>

          <div className="plan-price">
            Rp10.000 <span>/ bulan</span>
          </div>

          <div className="plan-divider" />

          <ul>
            <li>✓ Semua fitur Free</li>
            <li>✓ Maksimal 5 rekomendasi dupe</li>
            <li>✓ Wishlist tanpa batas</li>
            <li>✓ Riwayat pencarian lengkap</li>
            <li>✓ Filter pencarian lanjutan</li>
          </ul>

          <button
            className="plan-button premium-plan-button"
            disabled
          >
            {isPremium
              ? "Paket Premium Aktif"
              : "Pembayaran Segera Hadir"}
          </button>

          {isPremium && user.premium_until && (
            <p className="premium-expiry">
              Berlaku sampai: {" "}
              {new Date(user.premium_until).toLocaleDateString("id-ID")}
            </p>
          )}
        </article>
      </section>

      <p className="premium-disclaimer">
        Fitur Wishlist dan Riwayat Pencarian sudah tersedia untuk pengguna Premium.
        Filter lanjutan masih dalam tahap pengembangan. Pembayaran Premium belum tersedia.
      </p>
    </main>
  );
}


function ProductCard({ product, onSelect }) {
  return (
    <button
      className="product-card"
      onClick={() => onSelect(product)}
      aria-label={`Lihat ${productName(product)}`}
    >
      <div className="card-image-wrap">
        <ImagePanel
          src={product.image_url}
          label={productName(product)}
        />
        <span className="dupe-tag">FIND YOUR DUPE</span>
        <span className="card-arrow">↗</span>
      </div>

      <div className="product-info">
        <span className="eyebrow">
          {brandName(product)}
        </span>
        <strong>{productName(product)}</strong>
        <span className="product-price">
          {formatPrice(product.harga)}
        </span>
      </div>
    </button>
  );
}


function Catalog({ onSelect }) {
  const [query, setQuery] = useState("");
  const [category, setCategory] = useState("Semua");
  const [products, setProducts] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const loadProducts = useCallback(async (q, signal) => {
    setLoading(true);
    setError("");

    try {
      const result = await api.products({
        q,
        perPage: 48,
        signal
      });

      if (!signal.aborted) {
        setProducts(result.data || []);
      }
    } catch (err) {
      if (!signal.aborted) {
        setError(err.message);
        setProducts([]);
      }
    } finally {
      if (!signal.aborted) {
        setLoading(false);
      }
    }
  }, []);

  useEffect(() => {
    const controller = new AbortController();

    setLoading(true);

    const timer = setTimeout(
      () => loadProducts(query, controller.signal),
      250
    );

    return () => {
      clearTimeout(timer);
      controller.abort();
    };
  }, [query, loadProducts]);

  const visibleProducts = useMemo(
    () =>
      category === "Semua"
        ? products
        : products.filter(
            (p) =>
              (p.kategori || "").toLowerCase() ===
              category.toLowerCase()
          ),
    [products, category]
  );

  return (
    <main className="catalog-page">
      <section className="hero">
        <p className="overline">THE SMARTER WAY TO STYLE</p>

        <h1>
          Gaya High-End,
          <br />
          <em>Harga Lokal.</em>
        </h1>

        <p className="hero-copy">
          Pilih outfit impianmu, kami carikan dupe-nya.
        </p>

        <label className="search-box">
          <span className="search-icon">⌕</span>
          <input
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            placeholder="Cari blazer, dress, brand..."
          />
          <kbd>⌘ K</kbd>
        </label>
      </section>

      <section className="catalog-content">
        <div className="section-heading">
          <div>
            <p className="overline">CURATED FOR YOU</p>
            <h2>Temukan gayamu</h2>
          </div>

          <span className="result-count">
            {visibleProducts.length} produk
          </span>
        </div>

        <div className="category-row">
          {CATEGORIES.map((item) => (
            <button
              key={item}
              onClick={() => setCategory(item)}
              className={
                category === item
                  ? "category-chip active"
                  : "category-chip"
              }
            >
              {item}
            </button>
          ))}
        </div>

        {loading ? (
          <div className="state-message">
            Sedang memuat katalog...
          </div>
        ) : error ? (
          <div className="state-message error">
            <strong>Belum bisa memuat produk.</strong>
            <span>{error}</span>
            <small>
              Pastikan backend FastAPI berjalan
              di alamat API yang dikonfigurasi.
            </small>
          </div>
        ) : visibleProducts.length ? (
          <div className="product-grid">
            {visibleProducts.map((p) => (
              <ProductCard
                key={p.id}
                product={p}
                onSelect={onSelect}
              />
            ))}
          </div>
        ) : (
          <div className="state-message">
            Produk belum ditemukan. Coba kata kunci lain.
          </div>
        )}
      </section>
    </main>
  );
}


function Detail({ productId, onBack, onCompare }) {
  const [product, setProduct] = useState(null);
  const [budget, setBudget] = useState(350000);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  useEffect(() => {
    let active = true;

    setLoading(true);
    setError("");

    api.product(productId)
      .then((data) => {
        if (!active) return;

        setProduct(data);

        const max = Math.min(
          500000,
          data.budget_range?.max || 500000
        );

        setBudget(Math.min(350000, max));
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) setLoading(false);
      });

    return () => {
      active = false;
    };
  }, [productId]);

  if (loading) {
    return (
      <div className="state-message page-state">
        Memuat detail produk...
      </div>
    );
  }

  if (error || !product) {
    return (
      <div className="state-message page-state error">
        {error || "Produk tidak ditemukan."}
        <button className="text-button" onClick={onBack}>
          Kembali ke katalog
        </button>
      </div>
    );
  }

  const min = product.budget_range?.min || 100000;
  const max = Math.min(
    500000,
    product.budget_range?.max || 500000
  );

  const attrs = product.attributes || {};

  return (
    <main className="detail-page">
      <button className="back-link" onClick={onBack}>
        ← Kembali ke katalog
      </button>

      <div className="detail-layout">
        <ImagePanel
          src={product.image_url}
          className="detail-image"
          label={productName(product)}
        />

        <section className="detail-copy">
          <p className="overline">THE ORIGINAL PIECE</p>

          <h1>{productName(product)}</h1>

          <p className="detail-brand">{product.brand}</p>

          <p className="detail-price">
            {formatPrice(product.harga)}
          </p>

          <div className="attribute-grid">
            {attributes({
              ...attrs,
              kategori: product.kategori
            }).map(([label, value]) => (
              <div className="attribute-box" key={label}>
                <span>{label}</span>
                <strong>{value}</strong>
              </div>
            ))}
          </div>

          <div className="budget-panel">
            <div className="budget-heading">
              <span>Batas harga maksimal dupe</span>
              <strong>{formatPrice(budget)}</strong>
            </div>

            <input
              className="budget-slider"
              type="range"
              min={min}
              max={Math.max(min + 1, max)}
              step="10000"
              value={Math.min(budget, max)}
              onChange={(e) =>
                setBudget(Number(e.target.value))
              }
            />

            <div className="range-labels">
              <span>{formatPrice(min)}</span>
              <span>{formatPrice(max)}</span>
            </div>
          </div>

          <button
            className="primary-button"
            onClick={() => onCompare(product, budget)}
          >
            Temukan dupe untukku <span>→</span>
          </button>
        </section>
      </div>
    </main>
  );
}


function Comparison({
  product,
  budget,
  onBack,
  user,
  onOpenPremium
}) {
  const [result, setResult] = useState(null);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");

  const [wishlistIds, setWishlistIds] = useState([]);
  const [wishlistBusyId, setWishlistBusyId] = useState(null);
  const [wishlistNotice, setWishlistNotice] = useState("");
  const [wishlistError, setWishlistError] = useState("");
  const [resultMeta, setResultMeta] = useState({});

  const defaultFilters = {
    min_score: 0.5,
    sort_by: "similarity_desc",
    warna: "",
    bahan: "",
    fit: "",
    style: ""
  };

  const [draftFilters, setDraftFilters] = useState(defaultFilters);
  const [appliedFilters, setAppliedFilters] = useState(defaultFilters);

  // Cache promise untuk mencegah request dupe terkirim dua kali
  // saat React.StrictMode menjalankan ulang effect di development.
  const dupeRequestRef = useRef({ key: null, promise: null });

  useEffect(() => {
    let active = true;

    setLoading(true);
    setError("");

    const requestKey = `${product.id}:${budget}:${JSON.stringify(appliedFilters)}`;

    if (dupeRequestRef.current.key !== requestKey || !dupeRequestRef.current.promise) {
      dupeRequestRef.current = {
        key: requestKey,
        promise: api.dupes(product.id, budget, 5, appliedFilters)
      };
    }

    // Effect kedua dari StrictMode memakai request yang sama, bukan
    // mengirim request baru dan membuat riwayat duplikat.
    const currentPromise = dupeRequestRef.current.promise;

    currentPromise
      .then((data) => {
        if (active) {
          setResult(data.data);
          setResultMeta(data.meta || {});
        }
      })
      .catch((err) => {
        if (active) setError(err.message);
      })
      .finally(() => {
        if (active) {
          setLoading(false);
          // Hapus cache setelah request selesai agar pencarian baru
          // dengan kombinasi filter yang sama tetap tercatat sebagai pencarian baru.
          if (dupeRequestRef.current.promise === currentPromise) {
            dupeRequestRef.current = { key: null, promise: null };
          }
        }
      });

    return () => {
      active = false;
    };
  }, [product.id, budget, appliedFilters]);

  // Ambil daftar Wishlist saat halaman rekomendasi dibuka oleh akun Premium.
  useEffect(() => {
    let active = true;

    setWishlistIds([]);
    setWishlistNotice("");
    setWishlistError("");

    if (user?.plan !== "premium") {
      return () => {
        active = false;
      };
    }

    api.wishlist()
      .then((response) => {
        if (active) {
          setWishlistIds(
            (response.data || []).map(
              (item) => item.dupe_product_id
            )
          );
        }
      })
      .catch((err) => {
        if (active) setWishlistError(err.message);
      });

    return () => {
      active = false;
    };
  }, [user?.plan]);

  const handleApplyFilters = () => {
    setAppliedFilters({ ...draftFilters });
  };

  const handleResetFilters = () => {
    const reset = {
      min_score: 0.5,
      sort_by: "similarity_desc",
      warna: "",
      bahan: "",
      fit: "",
      style: ""
    };

    setDraftFilters(reset);
    setAppliedFilters(reset);
  };

  const handleWishlist = async (dupeProductId) => {
    if (user?.plan !== "premium") {
      onOpenPremium();
      return;
    }

    setWishlistBusyId(dupeProductId);
    setWishlistNotice("");
    setWishlistError("");

    try {
      if (wishlistIds.includes(dupeProductId)) {
        await api.removeWishlist(dupeProductId);

        setWishlistIds((ids) =>
          ids.filter((id) => id !== dupeProductId)
        );

        setWishlistNotice("Produk dihapus dari Wishlist.");
      } else {
        await api.addWishlist(dupeProductId);

        setWishlistIds((ids) => [...ids, dupeProductId]);

        setWishlistNotice("Produk berhasil disimpan ke Wishlist.");
      }
    } catch (err) {
      setWishlistError(err.message);
    } finally {
      setWishlistBusyId(null);
    }
  };

  return (
    <main className="comparison-page">
      <button className="back-link" onClick={onBack}>
        ← Kembali ke detail
      </button>

      <div className="comparison-title">
        <p className="overline">THE LOOK, REIMAGINED</p>
        <h1>Looks like it. Costs less.</h1>
        <p>
          Alternatif lokal yang punya vibe serupa,
          tanpa harga high-end.
        </p>
      </div>

      <div className="comparison-layout">
        <section className="reference-column">
          <h2>Produk Acuan</h2>

          <article className="reference-card">
            <ImagePanel
              src={product.image_url}
              label={productName(product)}
            />

            <div>
              <span className="eyebrow">{product.brand}</span>
              <h3>{productName(product)}</h3>
              <strong>{formatPrice(product.harga)}</strong>
            </div>
          </article>
        </section>

        <section className="dupe-column">
          <div className="dupe-heading">
            <div>
              <p className="overline">YOUR LOCAL FINDS</p>
              <h2>Dupe pilihan</h2>
            </div>

            <span className="budget-pill">
              Di bawah {formatPrice(budget)}
            </span>
          </div>

          {user?.plan === "premium" ? (
            <section className="advanced-filter-panel">
              <div className="advanced-filter-heading">
                <div>
                  <p className="overline">PREMIUM TOOLS</p>
                  <h3>Filter Lanjutan</h3>
                </div>
                <span className="advanced-filter-label">PREMIUM</span>
              </div>

              <div className="advanced-filter-grid">
                <label className="advanced-filter-field advanced-score-field">
                  <span>Minimum kemiripan</span>
                  <div className="advanced-score-control">
                    <input
                      type="range"
                      min="0.5"
                      max="1"
                      step="0.05"
                      value={draftFilters.min_score}
                      onChange={(event) =>
                        setDraftFilters((current) => ({
                          ...current,
                          min_score: Number(event.target.value)
                        }))
                      }
                    />
                    <strong>{Math.round(draftFilters.min_score * 100)}%</strong>
                  </div>
                </label>

                <label className="advanced-filter-field">
                  <span>Urutkan hasil</span>
                  <select
                    value={draftFilters.sort_by}
                    onChange={(event) =>
                      setDraftFilters((current) => ({
                        ...current,
                        sort_by: event.target.value
                      }))
                    }
                  >
                    <option value="similarity_desc">Kemiripan tertinggi</option>
                    <option value="price_asc">Harga termurah</option>
                    <option value="price_desc">Harga termahal</option>
                  </select>
                </label>

                {[
                  ["warna", "Warna", "Semua warna"],
                  ["bahan", "Bahan", "Semua bahan"],
                  ["fit", "Potongan", "Semua potongan"],
                  ["style", "Style", "Semua style"]
                ].map(([key, label, placeholder]) => (
                  <label className="advanced-filter-field" key={key}>
                    <span>{label}</span>
                    <select
                      value={draftFilters[key]}
                      onChange={(event) =>
                        setDraftFilters((current) => ({
                          ...current,
                          [key]: event.target.value
                        }))
                      }
                    >
                      <option value="">{placeholder}</option>
                      {(resultMeta.available_filters?.[key] || []).map((value) => (
                        <option value={value} key={value}>{value}</option>
                      ))}
                    </select>
                  </label>
                ))}
              </div>

              <div className="advanced-filter-actions">
                <button
                  type="button"
                  className="advanced-apply-button"
                  onClick={handleApplyFilters}
                  disabled={loading}
                >
                  Terapkan Filter
                </button>
                <button
                  type="button"
                  className="advanced-reset-button"
                  onClick={handleResetFilters}
                  disabled={loading}
                >
                  Reset
                </button>
              </div>
            </section>
          ) : (
            <section className="advanced-filter-locked">
              <div>
                <p className="overline">PREMIUM FEATURE</p>
                <h3>Butuh hasil yang lebih spesifik?</h3>
                <p>Atur minimum kemiripan, urutan harga, warna, bahan, potongan, dan style dengan Filter Lanjutan.</p>
              </div>
              <button type="button" onClick={onOpenPremium}>
                Lihat Paket Premium
              </button>
            </section>
          )}

          {wishlistNotice && (
            <p className="wishlist-notice" role="status">
              {wishlistNotice}
            </p>
          )}

          {wishlistError && (
            <p className="wishlist-error" role="alert">
              {wishlistError}
            </p>
          )}

          {loading ? (
            <div className="state-message">
              Mencari alternatif terbaik...
            </div>
          ) : error ? (
            <div className="state-message error">
              {error}
            </div>
          ) : result?.results?.length ? (
            <div className="dupe-grid">
              {result.results.map((item) => (
                <article className="dupe-card" key={item.id}>
                  <div className="dupe-image">
                    <ImagePanel
                      src={item.image_url}
                      label={item.nama_produk}
                    />

                    <span className="match-tag">
                      {item.similarity?.percent ?? 0}% match
                    </span>
                  </div>

                  <div className="dupe-info">
                    <span className="eyebrow">
                      {item.brand_lokal}
                    </span>

                    <h3>{item.nama_produk}</h3>

                    <strong>
                      {formatPrice(item.harga)}
                    </strong>

                    <p className="saving-copy">
                      Hemat {formatPrice(item.price_diff?.nominal)}
                    </p>

                    <button
                      type="button"
                      className="wishlist-button"
                      disabled={wishlistBusyId === item.id}
                      onClick={() => handleWishlist(item.id)}
                    >
                      {wishlistBusyId === item.id
                        ? "Memproses..."
                        : user?.plan !== "premium"
                        ? "♡ Wishlist Premium"
                        : wishlistIds.includes(item.id)
                        ? "♥ Hapus dari Wishlist"
                        : "♡ Simpan ke Wishlist"}
                    </button>

                    {item.product_url ? (
                      <a
                        className="buy-button"
                        href={item.product_url}
                        target="_blank"
                        rel="noopener noreferrer"
                      >
                        Lihat Produk <span>↗</span>
                      </a>
                    ) : (
                      <span className="saving-copy">
                        Tautan produk belum tersedia
                      </span>
                    )}
                  </div>
                </article>
              ))}
            </div>
          ) : (
            <div className="empty-dupes">
              <span>✳</span>
              <h3>Belum ada dupe yang cocok</h3>
              <p>
                Coba naikkan batas harga atau pilih
                produk acuan lainnya.
              </p>
            </div>
          )}
        </section>
      </div>
    </main>
  );
}


function WishlistPage({ onBack }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState(null);

  const loadWishlist = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.wishlist();
      setItems(response.data || []);
    } catch (err) {
      setError(err.message || "Wishlist belum dapat dimuat.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadWishlist();
  }, [loadWishlist]);

  const handleRemove = async (dupeProductId) => {
    setBusyId(dupeProductId);
    setError("");
    setNotice("");

    try {
      await api.removeWishlist(dupeProductId);
      setItems((current) =>
        current.filter((item) => item.dupe_product_id !== dupeProductId)
      );
      setNotice("Produk berhasil dihapus dari Wishlist.");
    } catch (err) {
      setError(err.message || "Produk gagal dihapus dari Wishlist.");
    } finally {
      setBusyId(null);
    }
  };

  return (
    <main className="wishlist-page">
      <button className="back-link" onClick={onBack}>
        ← Kembali ke katalog
      </button>

      <section className="wishlist-heading">
        <p className="overline">YOUR SAVED LOCAL FINDS</p>
        <h1>Wishlist</h1>
        <p>
          Kumpulan alternatif fashion yang kamu simpan.
        </p>
        {!loading && !error && (
          <span className="wishlist-count">
            {items.length} produk tersimpan
          </span>
        )}
      </section>

      {notice && (
        <p className="wishlist-notice" role="status">
          {notice}
        </p>
      )}

      {error && (
        <div className="wishlist-page-error" role="alert">
          <p>{error}</p>
          <button className="wishlist-retry-button" onClick={loadWishlist}>
            Coba lagi
          </button>
        </div>
      )}

      {loading ? (
        <div className="state-message">Memuat Wishlist...</div>
      ) : error ? null : items.length > 0 ? (
        <div className="wishlist-grid">
          {items.map((item) => (
            <article className="wishlist-card" key={item.id}>
              <div className="wishlist-card-image">
                <ImagePanel
                  src={item.image_url}
                  label={item.nama_produk}
                />
              </div>

              <div className="wishlist-card-info">
                <span className="eyebrow">{item.brand_lokal}</span>
                <h2>{item.nama_produk}</h2>
                <strong className="wishlist-price">
                  {formatPrice(item.harga)}
                </strong>

                <p className="wishlist-date">
                  Disimpan {item.created_at
                    ? new Date(item.created_at).toLocaleDateString("id-ID", {
                        day: "numeric",
                        month: "long",
                        year: "numeric"
                      })
                    : ""}
                </p>

                <div className="wishlist-card-actions">
                  {item.product_url ? (
                    <a
                      className="buy-button"
                      href={item.product_url}
                      target="_blank"
                      rel="noopener noreferrer"
                    >
                      Lihat Produk <span>↗</span>
                    </a>
                  ) : (
                    <span className="wishlist-no-link">
                      Tautan produk belum tersedia
                    </span>
                  )}

                  <button
                    type="button"
                    className="wishlist-remove-button"
                    disabled={busyId === item.dupe_product_id}
                    onClick={() => handleRemove(item.dupe_product_id)}
                  >
                    {busyId === item.dupe_product_id
                      ? "Menghapus..."
                      : "♥ Hapus dari Wishlist"}
                  </button>
                </div>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <div className="wishlist-empty">
          <span className="wishlist-empty-heart">♡</span>
          <h2>Wishlist kamu masih kosong.</h2>
          <p>
            Simpan dupe favorit dari halaman hasil rekomendasi. Produk yang
            kamu pilih akan muncul di sini.
          </p>
          <button className="primary-button wishlist-empty-button" onClick={onBack}>
            Jelajahi katalog <span>→</span>
          </button>
        </div>
      )}
    </main>
  );
}


function HistoryPage({ onBack }) {
  const [items, setItems] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState("");
  const [notice, setNotice] = useState("");
  const [busyId, setBusyId] = useState(null);
  const [clearing, setClearing] = useState(false);
  const [confirmClear, setConfirmClear] = useState(false);

  const loadHistory = useCallback(async () => {
    setLoading(true);
    setError("");

    try {
      const response = await api.history();
      setItems(response.data || []);
    } catch (err) {
      setError(err.message || "Riwayat pencarian belum dapat dimuat.");
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => {
    loadHistory();
  }, [loadHistory]);

  const handleRemove = async (historyId) => {
    setBusyId(historyId);
    setError("");
    setNotice("");

    try {
      await api.removeHistory(historyId);
      setItems((current) => current.filter((item) => item.id !== historyId));
      setNotice("Riwayat pencarian berhasil dihapus.");
    } catch (err) {
      setError(err.message || "Riwayat gagal dihapus.");
    } finally {
      setBusyId(null);
    }
  };

  const handleClearAll = async () => {
    setClearing(true);
    setError("");
    setNotice("");

    try {
      const response = await api.clearHistory();
      setItems([]);
      setConfirmClear(false);
      setNotice(
        `${response.deleted_count ?? items.length} riwayat berhasil dihapus.`
      );
    } catch (err) {
      setError(err.message || "Seluruh riwayat gagal dihapus.");
    } finally {
      setClearing(false);
    }
  };

  const formatDateTime = (value) => {
    if (!value) return "Waktu tidak tersedia";

    const date = new Date(value);
    if (Number.isNaN(date.getTime())) return "Waktu tidak tersedia";

    return date.toLocaleString("id-ID", {
      day: "numeric",
      month: "long",
      year: "numeric",
      hour: "2-digit",
      minute: "2-digit"
    });
  };

  return (
    <main className="history-page">
      <button className="back-link" onClick={onBack}>
        ← Kembali ke katalog
      </button>

      <section className="history-heading">
        <div>
          <p className="overline">YOUR SEARCH ACTIVITY</p>
          <h1>Riwayat Pencarian</h1>
          <p>Temukan kembali produk dan pencarian dupe yang pernah kamu lakukan.</p>
        </div>

        {!loading && !error && items.length > 0 && (
          <div className="history-heading-actions">
            <span className="history-count">{items.length} pencarian tersimpan</span>
            <button
              type="button"
              className="history-clear-button"
              onClick={() => setConfirmClear((value) => !value)}
              disabled={clearing}
            >
              Hapus semua
            </button>
          </div>
        )}
      </section>

      {confirmClear && items.length > 0 && (
        <div className="history-confirm-clear" role="alertdialog" aria-label="Konfirmasi hapus semua riwayat">
          <p>Hapus seluruh riwayat pencarian? Tindakan ini tidak dapat dibatalkan.</p>
          <div>
            <button
              type="button"
              className="history-cancel-button"
              onClick={() => setConfirmClear(false)}
              disabled={clearing}
            >
              Batal
            </button>
            <button
              type="button"
              className="history-confirm-button"
              onClick={handleClearAll}
              disabled={clearing}
            >
              {clearing ? "Menghapus..." : "Ya, hapus semua"}
            </button>
          </div>
        </div>
      )}

      {notice && (
        <p className="history-notice" role="status">{notice}</p>
      )}

      {error && (
        <div className="history-error" role="alert">
          <p>{error}</p>
          <button type="button" onClick={loadHistory}>Coba lagi</button>
        </div>
      )}

      {loading ? (
        <div className="state-message">Memuat riwayat pencarian...</div>
      ) : error ? null : items.length > 0 ? (
        <div className="history-list">
          {items.map((item) => (
            <article className="history-card" key={item.id}>
              <div className="history-card-image">
                <ImagePanel
                  src={item.image_url}
                  label={item.nama_produk}
                />
              </div>

              <div className="history-card-content">
                <div className="history-card-topline">
                  <span className="eyebrow">{item.brand}</span>
                  <span className="history-category">{item.kategori || "Fashion"}</span>
                </div>

                <h2>{item.nama_produk}</h2>
                <strong className="history-product-price">{formatPrice(item.harga)}</strong>
                <p className="history-date">Dicari pada {formatDateTime(item.created_at)}</p>

                <div className="history-details">
                  <div>
                    <span>Budget maksimal</span>
                    <strong>{formatPrice(item.max_price)}</strong>
                  </div>
                  <div>
                    <span>Dupe ditemukan</span>
                    <strong>{item.result_count} produk</strong>
                  </div>
                </div>

                <button
                  type="button"
                  className="history-remove-button"
                  onClick={() => handleRemove(item.id)}
                  disabled={busyId === item.id}
                >
                  {busyId === item.id ? "Menghapus..." : "Hapus riwayat ini"}
                </button>
              </div>
            </article>
          ))}
        </div>
      ) : (
        <section className="history-empty">
          <span aria-hidden="true">◷</span>
          <h2>Belum ada riwayat pencarian.</h2>
          <p>Setiap pencarian dupe yang berhasil akan tersimpan di sini secara otomatis.</p>
          <button className="primary-button history-empty-button" onClick={onBack}>
            Mulai mencari dupe <span>→</span>
          </button>
        </section>
      )}
    </main>
  );
}


export default function App() {
  const [selected, setSelected] = useState(null);
  const [comparison, setComparison] = useState(null);
  const [budget, setBudget] = useState(350000);
  const [health, setHealth] = useState("checking");

  const [user, setUser] = useState(null);
  const [authOpen, setAuthOpen] = useState(false);
  const [authMode, setAuthMode] = useState("login");
  const [showPremium, setShowPremium] = useState(false);
  const [showWishlist, setShowWishlist] = useState(false);
  const [showHistory, setShowHistory] = useState(false);

  const goHome = () => {
    setSelected(null);
    setComparison(null);
    setShowPremium(false);
    setShowWishlist(false);
    setShowHistory(false);
  };

  const openPremium = () => {
    setSelected(null);
    setComparison(null);
    setShowWishlist(false);
    setShowHistory(false);
    setShowPremium(true);
  };

  const openWishlist = () => {
    if (!user) {
      openAuth("login");
      return;
    }

    if (user.plan !== "premium") {
      openPremium();
      return;
    }

    setSelected(null);
    setComparison(null);
    setShowPremium(false);
    setShowHistory(false);
    setShowWishlist(true);
  };

  const openHistory = () => {
    if (!user) {
      openAuth("login");
      return;
    }

    if (user.plan !== "premium") {
      openPremium();
      return;
    }

    setSelected(null);
    setComparison(null);
    setShowPremium(false);
    setShowWishlist(false);
    setShowHistory(true);
  };

  const openAuth = (mode) => {
    setAuthMode(mode);
    setAuthOpen(true);
  };

  useEffect(() => {
    api.health()
      .then(() => setHealth("online"))
      .catch(() => setHealth("offline"));
  }, []);

  // Periksa sesi login yang masih tersimpan.
  useEffect(() => {
    if (!api.isAuthenticated()) return;

    api.me()
      .then((data) => setUser(data))
      .catch(() => {
        api.clearToken();
        setUser(null);
      });
  }, []);

  const handleLogin = async (email, password) => {
    await api.login(email, password);

    const profile = await api.me();

    setUser(profile);
  };

  const handleLogout = async () => {
    try {
      await api.logout();
    } catch (err) {
      api.clearToken();
    } finally {
      setUser(null);
      goHome();
    }
  };

  return (
    <div className="app-shell">
      <Header
        onHome={goHome}
        user={user}
        onOpenAuth={openAuth}
        onLogout={handleLogout}
        onOpenPremium={openPremium}
        onOpenWishlist={openWishlist}
        onOpenHistory={openHistory}
      />

      <div className="api-status">
        <span
          className={
            health === "online"
              ? "status-dot online"
              : "status-dot"
          }
        />

        {health === "online"
          ? "API terhubung"
          : health === "offline"
          ? "API offline"
          : "Menghubungkan API"}
      </div>

      {comparison && selected ? (
        <Comparison
          product={selected}
          budget={budget}
          user={user}
          onOpenPremium={openPremium}
          onBack={() => setComparison(null)}
        />
      ) : showWishlist ? (
        <WishlistPage onBack={goHome} />
      ) : showHistory ? (
        <HistoryPage onBack={goHome} />
      ) : showPremium ? (
        <PremiumPage
          user={user}
          onBack={() => setShowPremium(false)}
        />
      ) : selected ? (
        <Detail
          productId={selected.id}
          onBack={goHome}
          onCompare={(p, b) => {
            if (!user) {
              openAuth("login");
              return;
            }

            setSelected(p);
            setBudget(b);
            setComparison(true);
          }}
        />
      ) : (
        <Catalog
          onSelect={(p) => setSelected(p)}
        />
      )}

      {authOpen && (
        <AuthPanel
          mode={authMode}
          onModeChange={setAuthMode}
          onClose={() => setAuthOpen(false)}
          onLogin={handleLogin}
        />
      )}

      <footer className="site-footer">
        <span>DUPE FINDER</span>
        <span>Gaya lebih cerdas, dukung brand lokal.</span>
        <span>© 2026</span>
      </footer>
    </div>
  );
}
