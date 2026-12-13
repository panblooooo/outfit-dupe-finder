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
    loading.value = true;

    timer = setTimeout(() => {
      loadProducts(newQuery);
    }, 250);
  },
  { immediate: true }
);

function selectProduct(product) {
  router.push(`/product/${product.id}`);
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

      <label class="search-box">
        <span class="search-icon">⌕</span>
        <input
          v-model="query"
          placeholder="Cari blazer, dress, brand..."
          aria-label="Cari produk"
        />
        <kbd>⌘ K</kbd>
      </label>
    </section>

    <section class="catalog-content">
      <div class="section-heading">
        <div>
          <p class="overline">CURATED FOR YOU</p>
          <h2>Temukan gayamu</h2>
        </div>

        <span class="result-count">
          {{ visibleProducts.length }} produk
        </span>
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
          :aria-label="`Lihat ${productName(product)}`"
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

      <div v-else class="state-message">
        Produk belum ditemukan. Coba kata kunci lain.
      </div>
    </section>
  </main>
</template>
