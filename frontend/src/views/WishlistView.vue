<script setup>
import { ref, onMounted } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";
import ImagePanel from "../components/ImagePanel.vue";

const router = useRouter();

const items = ref([]);
const loading = ref(true);
const error = ref("");
const notice = ref("");
const busyId = ref(null);

function formatPrice(value) {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

function formatDate(value) {
  if (!value) return "";

  return new Date(value).toLocaleDateString("id-ID", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
}

async function loadWishlist() {
  loading.value = true;
  error.value = "";

  try {
    const response = await api.wishlist();
    items.value = response.data || [];
  } catch (err) {
    error.value = err.message || "Wishlist belum dapat dimuat.";
  } finally {
    loading.value = false;
  }
}

async function handleRemove(dupeProductId) {
  busyId.value = dupeProductId;
  error.value = "";
  notice.value = "";

  try {
    await api.removeWishlist(dupeProductId);

    items.value = items.value.filter(
      (item) => item.dupe_product_id !== dupeProductId
    );

    notice.value = "Produk berhasil dihapus dari Wishlist.";
  } catch (err) {
    error.value = err.message || "Produk gagal dihapus dari Wishlist.";
  } finally {
    busyId.value = null;
  }
}

onMounted(loadWishlist);
</script>

<template>
  <main class="wishlist-page">
    <button class="back-link" @click="router.push('/')">
      ← Kembali ke katalog
    </button>

    <section class="wishlist-heading">
      <p class="overline">YOUR SAVED LOCAL FINDS</p>
      <h1>Wishlist</h1>
      <p>Kumpulan alternatif fashion yang kamu simpan.</p>

      <span v-if="!loading && !error" class="wishlist-count">
        {{ items.length }} produk tersimpan
      </span>
    </section>

    <p v-if="notice" class="wishlist-notice" role="status">
      {{ notice }}
    </p>

    <div v-if="loading" class="state-message">
      Memuat Wishlist...
    </div>

    <div v-else-if="error" class="wishlist-page-error" role="alert">
      <p>{{ error }}</p>
      <button class="wishlist-retry-button" @click="loadWishlist">
        Coba lagi
      </button>
    </div>

    <div v-else-if="items.length > 0"
  class="wishlist-grid grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-4"
>
      <article
        v-for="item in items"
        :key="item.id"
        class="wishlist-card"
      >
        <div class="wishlist-card-image">
          <ImagePanel
            :src="item.image_url"
            :label="item.nama_produk"
          />
        </div>

        <div class="wishlist-card-info">
          <span class="eyebrow">{{ item.brand_lokal }}</span>
          <h2>{{ item.nama_produk }}</h2>

          <strong class="wishlist-price">
            {{ formatPrice(item.harga) }}
          </strong>

          <p class="wishlist-date">
            Disimpan {{ formatDate(item.created_at) }}
          </p>

          <div class="wishlist-card-actions">
            <a
              v-if="item.product_url"
              class="buy-button"
              :href="item.product_url"
              target="_blank"
              rel="noopener noreferrer"
            >
              Lihat Produk <span>↗</span>
            </a>

            <span v-else class="wishlist-no-link">
              Tautan produk belum tersedia
            </span>

            <button
              type="button"
              class="wishlist-remove-button"
              :disabled="busyId === item.dupe_product_id"
              @click="handleRemove(item.dupe_product_id)"
            >
              {{
                busyId === item.dupe_product_id
                  ? "Menghapus..."
                  : "♥ Hapus dari Wishlist"
              }}
            </button>
          </div>
        </div>
      </article>
    </div>

    <div v-else class="wishlist-empty">
      <span class="wishlist-empty-heart">♡</span>
      <h2>Wishlist kamu masih kosong.</h2>
      <p>
        Simpan dupe favorit dari halaman hasil rekomendasi. Produk yang
        kamu pilih akan muncul di sini.
      </p>
      <button
        class="primary-button wishlist-empty-button"
        @click="router.push('/')"
      >
        Jelajahi katalog <span>→</span>
      </button>
    </div>
  </main>
</template>
