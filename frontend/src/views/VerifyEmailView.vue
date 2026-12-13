
<script setup>
import { ref, onMounted } from "vue";
import { useRoute, useRouter } from "vue-router";
import { api } from "../api";

const route = useRoute();
const router = useRouter();

const loading = ref(true);
const success = ref(false);
const message = ref("");

onMounted(async () => {
  const token = route.query.token;

  if (typeof token !== "string" || !token.trim()) {
    message.value = "Tautan verifikasi tidak memiliki token.";
    loading.value = false;
    return;
  }

  try {
    const result = await api.verifyEmail(token);

    success.value = true;
    message.value =
      result.message || "Email berhasil diverifikasi. Silakan login.";
  } catch (error) {
    message.value =
      error.message || "Verifikasi email gagal. Silakan coba lagi.";
  } finally {
    loading.value = false;
  }
});
</script>

<template>
  <main class="verify-page">
    <section class="verify-card">
      <p class="overline">DUPE FINDER ACCOUNT</p>

      <div v-if="loading" class="verify-icon">
        <span class="verify-spinner"></span>
      </div>

      <div v-else-if="success" class="verify-icon verify-success">
        ✓
      </div>

      <div v-else class="verify-icon verify-error">
        !
      </div>

      <h1>
        {{
          loading
            ? "Memverifikasi email..."
            : success
              ? "Email Terverifikasi!"
              : "Verifikasi Gagal"
        }}
      </h1>

      <p class="verify-message" aria-live="polite">
        {{
          loading
            ? "Kami sedang memeriksa tautan verifikasi akunmu."
            : message
        }}
      </p>

      <button
        v-if="!loading && success"
        type="button"
        class="verify-button"
        @click="router.push('/')"
      >
        Kembali ke Beranda
      </button>

      <button
        v-else-if="!loading && !success"
        type="button"
        class="verify-button"
        @click="router.push('/')"
      >
        Kembali ke Beranda
      </button>

      <p class="verify-footer">
        Outfit Dupe Finder — Gaya lebih cerdas, dukung brand lokal.
      </p>
    </section>
  </main>
</template>

<style scoped>
.verify-page {
  min-height: 65vh;
  display: flex;
  align-items: center;
  justify-content: center;
  padding: 40px 20px;
  background: var(--bg, #fffbea);
}

.verify-card {
  width: 100%;
  max-width: 480px;
  padding: 42px 32px;
  border: 1px solid var(--line, #e7e1d2);
  border-radius: 18px;
  background: var(--card, #ffffff);
  text-align: center;
  box-shadow: 0 12px 35px rgba(31, 52, 128, 0.08);
}

.verify-icon {
  width: 64px;
  height: 64px;
  display: flex;
  align-items: center;
  justify-content: center;
  margin: 28px auto 20px;
  border-radius: 50%;
  background: #eef0f8;
  color: #1f3480;
  font-size: 30px;
  font-weight: 700;
}

.verify-success {
  background: #e8f5ec;
  color: #25804a;
}

.verify-error {
  background: #fff0ed;
  color: #c8372d;
}

.verify-card h1 {
  margin: 0 0 12px;
  color: var(--accent, #1f3480);
  font-family: inherit;
  font-size: 27px;
}

.verify-message {
  margin: 0 auto 28px;
  color: var(--muted, #777);
  font-size: 14px;
  line-height: 1.7;
}

.verify-button {
  width: 100%;
  padding: 13px 20px;
  border: 0;
  border-radius: 9px;
  background: var(--accent, #1f3480);
  color: white;
  font-weight: 600;
  cursor: pointer;
}

.verify-button:hover {
  opacity: 0.9;
}

.verify-footer {
  margin: 26px 0 0;
  color: var(--muted, #888);
  font-size: 11px;
}

.verify-spinner {
  width: 28px;
  height: 28px;
  border: 3px solid #dce1f0;
  border-top-color: #1f3480;
  border-radius: 50%;
  animation: verify-spin 0.8s linear infinite;
}

@keyframes verify-spin {
  to {
    transform: rotate(360deg);
  }
}

@media (max-width: 480px) {
  .verify-card {
    padding: 34px 22px;
  }

  .verify-card h1 {
    font-size: 23px;
  }
}
</style>
