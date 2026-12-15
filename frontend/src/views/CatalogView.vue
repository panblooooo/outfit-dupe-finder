<script setup>
import { ref, computed, watch, onBeforeUnmount } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import ImagePanel from "../components/ImagePanel.vue";

const router = useRouter();

const CATEGORIES = [
  "Semua",
  "Atasan",
  "Bawahan",
  "Dress",
  "Outer",
];

const query = ref("");
const category = ref("Semua");
const products = ref([]);
const loading = ref(true);
const error = ref("");
const aiInterpretation = ref(null);
const aiSearching = ref(false);

const formatPrice = (value) =>
  new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value || 0);

const productName = (product) =>
  product?.nama_produk || "Produk fashion";

const brandName = (product) =>
  product?.brand || product?.brand_lokal || "Brand lokal";

const visibleProducts = computed(() =>
  category.value === "Semua"
    ? products.value
    : products.value.filter(
        (product) =>
          (product.kategori || "").toLowerCase() ===
          category.value.toLowerCase()
      )
);

let timer = null;
let controller = null;

async function loadProducts(searchQuery) {
  if (controller) controller.abort();

  controller = new AbortController();
  const currentController = controller;

  loading.value = true;
  error.value = "";

  try {
    const result = await api.products({
      q: searchQuery,
      perPage: 48,
      signal: currentController.signal,
    });

    if (!currentController.signal.aborted) {
      products.value = result.data || [];
    }
  } catch (err) {
    if (!currentController.signal.aborted) {
      error.value = err.message;
      products.value = [];
    }
  } finally {
    if (!currentController.signal.aborted) {
      loading.value = false;
    }
  }
}

watch(
  query,
  (newQuery) => {
    clearTimeout(timer);
    if (controller) controller.abort();
    aiInterpretation.value = null;
    aiSearching.value = false;
    loading.value = true;

    timer = setTimeout(() => {
      loadProducts(newQuery);
    }, 250);
  },
  { immediate: true }
);

function selectProduct(product) {
  router.push(\`/product/\${product.id}\`);
}

function resetAiSearch() {
  category.value = "Semua";
  aiInterpretation.value = null;
  query.value = "";
}

async function runAiSearch() {
  const searchQuery = query.value.trim();
  if (searchQuery.length < 2 || aiSearching.value) return;

  clearTimeout(timer);
  if (controller) controller.abort();

  controller = new AbortController();
  const currentController = controller;
  loading.value = true;
  aiSearching.value = true;
  error.value = "";
  aiInterpretation.value = null;
  category.value = "Semua";

  try {
    const result = await api.smartSearch(searchQuery, {
      signal: currentController.signal,
    });

    if (!currentController.signal.aborted) {
      products.value = result.data || [];
      aiInterpretation.value = result.meta?.interpretation || null;
    }
  } catch (err) {
    if (!currentController.signal.aborted) {
      error.value = err.message;
      products.value = [];
    }
  } finally {
    if (!currentController.signal.aborted) {
      loading.value = false;
      aiSearching.value = false;
    }
  }
}

onBeforeUnmount(() => {
  clearTimeout(timer);
  if (controller) controller.abort();
});
</script>

<template>
  <main class="catalog-page">
    <section class="hero">
      <p class="overline">THE SMARTER WAY TO STYLE</p>

      <h1>
        Gaya High-End,
        <br />
        <em>Harga Lokal.</em>
      </h1>

      <p class="hero-copy">
        Pilih outfit impianmu, kami carikan dupe-nya.
      </p>

      <div class="search-controls">
        <label class="search-box">
          <span class="search-icon">⌕</span>
          <input
            v-model="query"
            placeholder="Contoh: work jacket navy cotton boxy..."
            aria-label="Cari produk"
            @keydown.enter.prevent="runAiSearch"
          />
          <kbd>Enter</kbd>
        </label>
        <button
          class="ai-search-button"
          type="button"
          :disabled="query.trim().length < 2 || aiSearching"
          @click="runAiSearch"
        >
          {{ aiSearching ? "Memahami..." : "✦ AI Search" }}
        </button>
      </div>
    </section>

    <section class="catalog-content">
      <div class="section-heading">
        <div>
          <p class="overline">CURATED FOR YOU</p>
          <h2>{{ aiInterpretation ? "Hasil AI Smart Search" : "Temukan gayamu" }}</h2>
        </div>

        <span class="result-count">
          {{ visibleProducts.length }} produk
        </span>
      </div>

      <div v-if="aiInterpretation" class="ai-search-summary">
        <span class="ai-search-label">AI SMART SEARCH</span>
        <p>{{ aiInterpretation.summary }}</p>
        <div class="ai-search-tags">
          <span v-if="aiInterpretation.category">{{ aiInterpretation.category }}</span>
          <span v-if="aiInterpretation.product_type">{{ aiInterpretation.product_type }}</span>
          <span v-for="(value, key) in aiInterpretation.attributes" :key="key">
            {{ key }}: {{ value }}
          </span>
        </div>
      </div>

      <div class="category-row">
        <button
          v-for="item in CATEGORIES"
          :key="item"
          :class="[
            'category-chip',
            { active: category === item },
          ]"
          @click="category = item"
        >
          {{ item }}
        </button>
      </div>

      <div v-if="loading" class="state-message">
        Sedang memuat katalog...
      </div>

      <div v-else-if="error" class="state-message error">
        <strong>Belum bisa memuat produk.</strong>
        <span>{{ error }}</span>
        <small>
          Pastikan backend FastAPI berjalan.
        </small>
      </div>

      <div
        v-else-if="visibleProducts.length"
        class="product-grid grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4 md:gap-5"
      >
        <button
          v-for="product in visibleProducts"
          :key="product.id"
          class="product-card"
          :aria-label="'Lihat ' + productName(product)"
          @click="selectProduct(product)"
        >
          <div class="card-image-wrap">
            <ImagePanel
              :src="product.image_url"
              :label="productName(product)"
            />

            <span class="dupe-tag">FIND YOUR DUPE</span>
            <span class="card-arrow">↗</span>
          </div>

          <div class="product-info">
            <span class="eyebrow">
              {{ brandName(product) }}
            </span>

            <strong>{{ productName(product) }}</strong>

            <span class="product-price">
              {{ formatPrice(product.harga) }}
            </span>
          </div>
        </button>
      </div>

      <div v-else-if="aiInterpretation" class="state-message ai-empty-state">
        <strong>
          {{ category === "Semua"
            ? "Belum ada produk yang cocok."
            : "Tidak ada produk pada kategori " + category + "." }}
        </strong>
        <span>
          {{ aiInterpretation.summary }}
        </span>
        <small>
          Coba kurangi satu atribut, gunakan istilah lain, atau kembali ke katalog untuk melihat semua produk.
        </small>
        <button type="button" @click="resetAiSearch">
          Kembali ke katalog
        </button>
      </div>

      <div v-else class="state-message">
        Produk belum ditemukan. Coba kata kunci lain.
      </div>
    </section>
  </main>
</template>

<style scoped>
.search-controls {
  width: min(790px, calc(100% - 36px));
  margin: 0 auto;
  display: flex;
  align-items: center;
  gap: 10px;
}
.search-controls .search-box {
  width: auto;
  flex: 1;
  min-width: 0;
  margin: 0;
}
.ai-search-button {
  min-height: 54px;
  padding: 0 18px;
  border: 1px solid var(--accent);
  border-radius: 10px;
  background: var(--accent);
  color: #fff;
  font-size: 12px;
  font-weight: 700;
  white-space: nowrap;
  transition: opacity .2s ease, transform .2s ease;
}
.ai-search-button:hover:not(:disabled) { transform: translateY(-1px); }
.ai-search-button:disabled { opacity: .55; cursor: not-allowed; }
.ai-search-summary {
  margin: 22px 0 0;
  padding: 16px 18px;
  border: 1px solid var(--line);
  border-radius: 11px;
  background: #fffefa;
}
.ai-search-label {
  color: var(--accent);
  font-size: 9px;
  font-weight: 800;
  letter-spacing: 1.5px;
}
.ai-search-summary p {
  margin: 7px 0 10px;
  color: var(--ink);
  font-size: 12px;
  line-height: 1.6;
}
.ai-search-tags { display: flex; flex-wrap: wrap; gap: 7px; }
.ai-search-tags span {
  padding: 5px 9px;
  border: 1px solid var(--line);
  border-radius: 99px;
  color: var(--muted);
  background: #fff;
  font-size: 10px;
}
.ai-empty-state button {
  margin-top: 12px;
  padding: 9px 14px;
  border: 1px solid var(--accent);
  border-radius: 8px;
  color: var(--accent);
  background: #fff;
  font-size: 11px;
  font-weight: 700;
}
.ai-empty-state button:hover {
  color: #fff;
  background: var(--accent);
}
@media (max-width: 560px) {
  .search-controls { flex-direction: column; align-items: stretch; }
  .search-controls .search-box { width: 100%; min-height: 52px; }
  .ai-search-button { width: 100%; min-height: 46px; }
}
</style>
