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
const clearing = ref(false);
const confirmClear = ref(false);

function formatPrice(value) {
  return new Intl.NumberFormat("id-ID", {
    style: "currency",
    currency: "IDR",
    maximumFractionDigits: 0,
  }).format(value || 0);
}

function formatDateTime(value) {
  if (!value) return "Waktu tidak tersedia";

  const date = new Date(value);
  if (Number.isNaN(date.getTime())) return "Waktu tidak tersedia";

  return date.toLocaleString("id-ID", {
    day: "numeric",
    month: "long",
    year: "numeric",
    hour: "2-digit",
    minute: "2-digit",
  });
}

async function loadHistory() {
  loading.value = true;
  error.value = "";

  try {
    const response = await api.history();
    items.value = response.data || [];
  } catch (err) {
    error.value = err.message || "Riwayat pencarian belum dapat dimuat.";
  } finally {
    loading.value = false;
  }
}

async function handleRemove(historyId) {
  busyId.value = historyId;
  error.value = "";
  notice.value = "";

  try {
    await api.removeHistory(historyId);
    items.value = items.value.filter((item) => item.id !== historyId);
    notice.value = "Riwayat pencarian berhasil dihapus.";
  } catch (err) {
    error.value = err.message || "Riwayat gagal dihapus.";
  } finally {
    busyId.value = null;
  }
}

async function handleClearAll() {
  clearing.value = true;
  error.value = "";
  notice.value = "";

  try {
    const response = await api.clearHistory();
    const deletedCount = response.deleted_count ?? items.value.length;

    items.value = [];
    confirmClear.value = false;
    notice.value = `${deletedCount} riwayat berhasil dihapus.`;
  } catch (err) {
    error.value = err.message || "Seluruh riwayat gagal dihapus.";
  } finally {
    clearing.value = false;
  }
}

onMounted(loadHistory);
</script>

<template>
  <main class="history-page">
    <button class="back-link" @click="router.push('/')">
      ← Kembali ke katalog
    </button>

    <section class="history-heading">
      <div>
        <p class="overline">YOUR SEARCH ACTIVITY</p>
        <h1>Riwayat Pencarian</h1>
        <p>
          Temukan kembali produk dan pencarian dupe yang pernah kamu lakukan.
        </p>
      </div>

      <div
        v-if="!loading && !error && items.length > 0"
        class="history-heading-actions"
      >
        <span class="history-count">
          {{ items.length }} pencarian tersimpan
        </span>

        <button
          type="button"
          class="history-clear-button"
          @click="confirmClear = !confirmClear"
          :disabled="clearing"
        >
          Hapus semua
        </button>
      </div>
    </section>

    <div
      v-if="confirmClear && items.length > 0"
      class="history-confirm-clear"
      role="alertdialog"
      aria-label="Konfirmasi hapus semua riwayat"
    >
      <p>
        Hapus seluruh riwayat pencarian? Tindakan ini tidak dapat dibatalkan.
      </p>

      <div>
        <button
          type="button"
          class="history-cancel-button"
          @click="confirmClear = false"
          :disabled="clearing"
        >
          Batal
        </button>

        <button
          type="button"
          class="history-confirm-button"
          @click="handleClearAll"
          :disabled="clearing"
        >
          {{ clearing ? "Menghapus..." : "Ya, hapus semua" }}
        </button>
      </div>
    </div>

    <p v-if="notice" class="history-notice" role="status">
      {{ notice }}
    </p>

    <div v-if="error" class="history-error" role="alert">
      <p>{{ error }}</p>
      <button type="button" @click="loadHistory">
        Coba lagi
      </button>
    </div>

    <div v-if="loading" class="state-message">
      Memuat riwayat pencarian...
    </div>

    <div v-else-if="error"></div>

    <div
  v-else-if="items.length > 0"
  class="history-list flex flex-col gap-4"
>
      <article
        v-for="item in items"
        :key="item.id"
        class="history-card"
      >
        <div class="history-card-image">
          <ImagePanel
            :src="item.image_url"
            :label="item.nama_produk"
          />
        </div>

        <div class="history-card-content">
          <div class="history-card-topline">
            <span class="eyebrow">{{ item.brand }}</span>
            <span class="history-category">
              {{ item.kategori || "Fashion" }}
            </span>
          </div>

          <h2>{{ item.nama_produk }}</h2>

          <strong class="history-product-price">
            {{ formatPrice(item.harga) }}
          </strong>

          <p class="history-date">
            Dicari pada {{ formatDateTime(item.created_at) }}
          </p>

          <div class="history-details">
            <div>
              <span>Budget maksimal</span>
              <strong>{{ formatPrice(item.max_price) }}</strong>
            </div>

            <div>
              <span>Dupe ditemukan</span>
              <strong>{{ item.result_count }} produk</strong>
            </div>
          </div>

          <button
            type="button"
            class="history-remove-button"
            @click="handleRemove(item.id)"
            :disabled="busyId === item.id"
          >
            {{
              busyId === item.id
                ? "Menghapus..."
                : "Hapus riwayat ini"
            }}
          </button>
        </div>
      </article>
    </div>

    <section v-else class="history-empty">
      <span aria-hidden="true">◷</span>
      <h2>Belum ada riwayat pencarian.</h2>
      <p>
        Setiap pencarian dupe yang berhasil akan tersimpan di sini secara otomatis.
      </p>
      <button
        class="primary-button history-empty-button"
        @click="router.push('/')"
      >
        Mulai mencari dupe <span>→</span>
      </button>
    </section>
  </main>
</template>
