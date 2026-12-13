<script setup>
import { ref, computed, watch, inject, unref } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "../api";
import ImagePanel from "../components/ImagePanel.vue";

const route = useRoute();
const router = useRouter();

const injectedUser = inject("currentUser", ref(null));
const currentUser = computed(() => unref(injectedUser));
const openPremiumAction = inject("openPremium", null);

const product = ref(null);
const result = ref(null);
const resultMeta = ref({});
const loading = ref(true);
const error = ref("");

const wishlistIds = ref([]);
const wishlistBusyId = ref(null);
const wishlistNotice = ref("");
const wishlistError = ref("");

const defaultFilters = () => ({
  min_score: 0.5,
  sort_by: "similarity_desc",
  warna: "",
  bahan: "",
  fit: "",
  style: "",
});

const draftFilters = ref(defaultFilters());
const appliedFilters = ref(defaultFilters());

const productId = computed(() => route.query.productId);
const budget = computed(() => Number(route.query.budget) || 350000);
const isPremium = computed(
  () => currentUser.value?.plan === "premium"
);

const filterFields = [
  { key: "warna", label: "Warna", placeholder: "Semua warna" },
  { key: "bahan", label: "Bahan", placeholder: "Semua bahan" },
  { key: "fit", label: "Potongan", placeholder: "Semua potongan" },
  { key: "style", label: "Style", placeholder: "Semua style" },
];

const formatPrice = (value) =>
  new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value || 0);

const productName = (item) =>
  item?.nama_produk || "Produk fashion";

async function loadComparison() {
  if (!productId.value) {
    error.value = "Produk acuan tidak ditemukan.";
    loading.value = false;
    return;
  }

  loading.value = true;
  error.value = "";

  try {
    const [productData, dupeData] = await Promise.all([
      api.product(productId.value),
      api.dupes(
        productId.value,
        budget.value,
        5,
        appliedFilters.value
      ),
    ]);

    product.value = productData;
    result.value = dupeData.data;
    resultMeta.value = dupeData.meta || {};
  } catch (err) {
    error.value = err.message || "Gagal memuat rekomendasi dupe.";
    result.value = null;
  } finally {
    loading.value = false;
  }
}

watch(
  [productId, budget, appliedFilters],
  loadComparison,
  { immediate: true, deep: true }
);

watch(
  isPremium,
  async (premium) => {
    wishlistIds.value = [];
    wishlistNotice.value = "";
    wishlistError.value = "";

    if (!premium) return;

    try {
      const response = await api.wishlist();
      wishlistIds.value = (response.data || []).map(
        (item) => item.dupe_product_id
      );
    } catch (err) {
      wishlistError.value = err.message;
    }
  },
  { immediate: true }
);

function applyFilters() {
  appliedFilters.value = { ...draftFilters.value };
}

function resetFilters() {
  draftFilters.value = defaultFilters();
  appliedFilters.value = defaultFilters();
}

function goBack() {
  if (productId.value) {
    router.push(`/product/${productId.value}`);
  } else {
    router.push("/");
  }
}

function goPremium() {
  if (typeof openPremiumAction === "function") {
    openPremiumAction();
  } else {
    router.push("/premium");
  }
}

async function handleWishlist(id) {
  if (!isPremium.value) {
    goPremium();
    return;
  }

  wishlistBusyId.value = id;
  wishlistNotice.value = "";
  wishlistError.value = "";

  try {
    if (wishlistIds.value.includes(id)) {
      await api.removeWishlist(id);
      wishlistIds.value = wishlistIds.value.filter(
        (itemId) => itemId !== id
      );
      wishlistNotice.value = "Produk dihapus dari Wishlist.";
    } else {
      await api.addWishlist(id);
      wishlistIds.value = [...wishlistIds.value, id];
      wishlistNotice.value = "Produk berhasil disimpan ke Wishlist.";
    }
  } catch (err) {
    wishlistError.value = err.message;
  } finally {
    wishlistBusyId.value = null;
  }
}
</script>

<template>
  <main class="comparison-page">
    <button class="back-link" @click="goBack">
      ← Kembali ke detail
    </button>

    <div class="comparison-title">
      <p class="overline">THE LOOK, REIMAGINED</p>
      <h1>Looks like it. Costs less.</h1>
      <p>
        Alternatif lokal yang punya vibe serupa,
        tanpa harga high-end.
      </p>
    </div>

    <div v-if="product" class="comparison-layout">
      <section class="reference-column">
        <h2>Produk Acuan</h2>

        <article class="reference-card">
          <ImagePanel
            :src="product.image_url"
            :label="productName(product)"
          />

          <div>
            <span class="eyebrow">{{ product.brand }}</span>
            <h3>{{ productName(product) }}</h3>
            <strong>{{ formatPrice(product.harga) }}</strong>
          </div>
        </article>
      </section>

      <section class="dupe-column">
        <div class="dupe-heading">
          <div>
            <p class="overline">YOUR LOCAL FINDS</p>
            <h2>Dupe pilihan</h2>
          </div>

          <span class="budget-pill">
            Di bawah {{ formatPrice(budget) }}
          </span>
        </div>

        <section v-if="isPremium" class="advanced-filter-panel">
          <div class="advanced-filter-heading">
            <div>
              <p class="overline">PREMIUM TOOLS</p>
              <h3>Filter Lanjutan</h3>
            </div>
            <span class="advanced-filter-label">PREMIUM</span>
          </div>

          <div class="advanced-filter-grid">
            <label class="advanced-filter-field advanced-score-field">
              <span>Minimum kemiripan</span>
              <div class="advanced-score-control">
                <input
                  v-model.number="draftFilters.min_score"
                  type="range"
                  min="0.5"
                  max="1"
                  step="0.05"
                />
                <strong>
                  {{ Math.round(draftFilters.min_score * 100) }}%
                </strong>
              </div>
            </label>

            <label class="advanced-filter-field">
              <span>Urutkan hasil</span>
              <select v-model="draftFilters.sort_by">
                <option value="similarity_desc">Kemiripan tertinggi</option>
                <option value="price_asc">Harga termurah</option>
                <option value="price_desc">Harga termahal</option>
              </select>
            </label>

            <label
              v-for="field in filterFields"
              :key="field.key"
              class="advanced-filter-field"
            >
              <span>{{ field.label }}</span>
              <select v-model="draftFilters[field.key]">
                <option value="">{{ field.placeholder }}</option>
                <option
                  v-for="value in resultMeta.available_filters?.[field.key] || []"
                  :key="value"
                  :value="value"
                >
                  {{ value }}
                </option>
              </select>
            </label>
          </div>

          <div class="advanced-filter-actions">
            <button
              type="button"
              class="advanced-apply-button"
              :disabled="loading"
              @click="applyFilters"
            >
              Terapkan Filter
            </button>

            <button
              type="button"
              class="advanced-reset-button"
              :disabled="loading"
              @click="resetFilters"
            >
              Reset
            </button>
          </div>
        </section>

        <section v-else class="advanced-filter-locked">
          <div>
            <p class="overline">PREMIUM FEATURE</p>
            <h3>Butuh hasil yang lebih spesifik?</h3>
            <p>
              Atur minimum kemiripan, urutan harga, warna,
              bahan, potongan, dan style dengan Filter Lanjutan.
            </p>
          </div>
          <button type="button" @click="goPremium">
            Lihat Paket Premium
          </button>
        </section>

        <p v-if="wishlistNotice" class="wishlist-notice" role="status">
          {{ wishlistNotice }}
        </p>

        <p v-if="wishlistError" class="wishlist-error" role="alert">
          {{ wishlistError }}
        </p>

        <div v-if="loading" class="state-message">
          Mencari alternatif terbaik...
        </div>

        <div v-else-if="error" class="state-message error">
          {{ error }}
        </div>

        <div
          v-else-if="result?.results?.length"
           class="dupe-grid grid !grid-cols-1 sm:!grid-cols-2 !gap-4"
        >
          <article
            v-for="item in result.results"
            :key="item.id"
            class="dupe-card"
          >
            <div class="dupe-image">
              <ImagePanel
                :src="item.image_url"
                :label="item.nama_produk"
              />

              <span class="match-tag">
                {{ item.similarity?.percent ?? 0 }}% match
              </span>
            </div>

            <div class="dupe-info">
              <span class="eyebrow">{{ item.brand_lokal }}</span>
              <h3>{{ item.nama_produk }}</h3>
              <strong>{{ formatPrice(item.harga) }}</strong>

              <p class="saving-copy">
                Hemat {{ formatPrice(item.price_diff?.nominal) }}
              </p>

              <button
                type="button"
                class="wishlist-button"
                :disabled="wishlistBusyId === item.id"
                @click="handleWishlist(item.id)"
              >
                {{
                  wishlistBusyId === item.id
                    ? "Memproses..."
                    : !isPremium
                      ? "♡ Wishlist Premium"
                      : wishlistIds.includes(item.id)
                        ? "♥ Hapus dari Wishlist"
                        : "♡ Simpan ke Wishlist"
                }}
              </button>

              <a
                v-if="item.product_url"
                class="buy-button"
                :href="item.product_url"
                target="_blank"
                rel="noopener noreferrer"
              >
                Lihat Produk <span>↗</span>
              </a>

              <span v-else class="saving-copy">
                Tautan produk belum tersedia
              </span>
            </div>
          </article>
        </div>

        <div v-else class="empty-dupes">
          <span>✳</span>
          <h3>Belum ada dupe yang cocok</h3>
          <p>
            Coba naikkan batas harga atau pilih
            produk acuan lainnya.
          </p>
        </div>
      </section>
    </div>

    <div v-else-if="loading" class="state-message">
      Memuat produk acuan...
    </div>
  </main>
</template>
