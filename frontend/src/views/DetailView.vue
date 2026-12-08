<script setup>
import { ref, computed, watch } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "../api";
import ImagePanel from "../components/ImagePanel.vue";

const route = useRoute();
const router = useRouter();

const emit = defineEmits(["compare"]);

const product = ref(null);
const budget = ref(350000);
const loading = ref(true);
const error = ref("");

const formatPrice = (value) =>
  new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value || 0);

const productName = (item) =>
  item?.nama_produk || "Produk fashion";

const min = computed(() =>
  product.value?.budget_range?.min || 100000
);

const max = computed(() =>
  Math.min(
    500000,
    product.value?.budget_range?.max || 500000
  )
);

const attributeEntries = computed(() => {
  if (!product.value) return [];

  const attrs = product.value.attributes || {};

  const labels = {
    warna: "Warna",
    bahan: "Bahan",
    fit: "Potongan",
    style: "Style",
    kategori: "Kategori",
  };

  return Object.entries({
    ...attrs,
    kategori: product.value.kategori,
  })
    .filter(([, value]) =>
      value !== null &&
      value !== undefined &&
      value !== ""
    )
    .map(([key, value]) => [
      labels[key.toLowerCase()] || key,
      Array.isArray(value) ? value.join(", ") : value,
    ]);
});

watch(
  () => route.params.id,
  async (id, _oldId, onCleanup) => {
    let active = true;

    onCleanup(() => {
      active = false;
    });

    loading.value = true;
    error.value = "";
    product.value = null;

    try {
      const data = await api.product(id);

      if (!active) return;

      product.value = data;

      const budgetMax = Math.min(
        500000,
        data.budget_range?.max || 500000
      );

      budget.value = Math.min(350000, budgetMax);
    } catch (err) {
      if (active) {
        error.value = err.message || "Gagal memuat produk.";
      }
    } finally {
      if (active) loading.value = false;
    }
  },
  { immediate: true }
);

function goBack() {
  router.push("/");
}

function findDupes() {
  if (!product.value) return;

  emit("compare", product.value, budget.value);
}
</script>

<template>
  <div
    v-if="loading"
    class="state-message page-state"
  >
    Memuat detail produk...
  </div>

  <div
    v-else-if="error || !product"
    class="state-message page-state error"
  >
    {{ error || "Produk tidak ditemukan." }}

    <button
      class="text-button"
      @click="goBack"
    >
      Kembali ke katalog
    </button>
  </div>

  <main
    v-else
    class="detail-page"
  >
    <button
      class="back-link"
      @click="goBack"
    >
      ← Kembali ke katalog
    </button>

    <div class="detail-layout">
      <ImagePanel
        :src="product.image_url"
        class-name="detail-image"
        :label="productName(product)"
      />

      <section class="detail-copy">
        <p class="overline">THE ORIGINAL PIECE</p>

        <h1>{{ productName(product) }}</h1>

        <p class="detail-brand">
          {{ product.brand || product.brand_lokal || "" }}
        </p>

        <p class="detail-price">
          {{ formatPrice(product.harga) }}
        </p>

        <div class="attribute-grid">
          <div
            v-for="([label, value]) in attributeEntries"
            :key="label"
            class="attribute-box"
          >
            <span>{{ label }}</span>
            <strong>{{ value }}</strong>
          </div>
        </div>

        <div class="budget-panel">
          <div class="budget-heading">
            <span>Batas harga maksimal dupe</span>
            <strong>{{ formatPrice(budget) }}</strong>
          </div>

          <input
            v-model.number="budget"
            class="budget-slider"
            type="range"
            :min="min"
            :max="Math.max(min + 1, max)"
            step="10000"
          />

          <div class="range-labels">
            <span>{{ formatPrice(min) }}</span>
            <span>{{ formatPrice(max) }}</span>
          </div>
        </div>

        <button
          class="primary-button"
          @click="findDupes"
        >
          Temukan dupe untukku <span>→</span>
        </button>
      </section>
    </div>
  </main>
</template>
