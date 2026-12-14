
<script setup>
import { inject, ref } from "vue";
import { useRouter } from "vue-router";
import { api } from "../api";

const router = useRouter();
const currentUser = inject("currentUser");

const user = currentUser;

const isPremium = () => user.value?.plan === "premium";

const isPaying = ref(false);
const paymentError = ref("");

async function startPayment() {
  paymentError.value = "";

  if (!user.value) {
    paymentError.value =
      "Silakan login terlebih dahulu untuk berlangganan Premium.";
    return;
  }

  if (isPremium()) {
    return;
  }

  isPaying.value = true;

  try {
    const result = await api.createPayment();

    if (!result.redirect_url) {
      throw new Error("URL pembayaran tidak ditemukan.");
    }

    window.location.href = result.redirect_url;
  } catch (error) {
    paymentError.value =
      error.message || "Gagal membuat transaksi pembayaran.";

    isPaying.value = false;
  }
}

const formatDate = (value) => {
  if (!value) return "";

  return new Date(value).toLocaleDateString("id-ID", {
    day: "numeric",
    month: "long",
    year: "numeric",
  });
};
</script>

<template>
  <main class="premium-page">
    <button
      type="button"
      class="back-link"
      @click="router.push('/')"
    >
      ← Kembali ke katalog
    </button>

    <section class="premium-hero">
      <p class="overline">DUPE FINDER MEMBERSHIP</p>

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

    <section class="plan-grid">

      <!-- PAKET FREE -->
      <article class="plan-card">
        <p class="overline">BASIC ACCESS</p>

        <h2>Free</h2>

        <div class="plan-price">
          Rp0 <span>/ selamanya</span>
        </div>

        <div class="plan-divider"></div>

        <ul>
          <li>✓ Akses katalog produk</li>
          <li>✓ Pencarian produk</li>
          <li>✓ Maksimal 2 rekomendasi dupe</li>
        </ul>

        <button
          type="button"
          class="plan-button"
          disabled
        >
          Paket Gratis
        </button>
      </article>

      <!-- PAKET PREMIUM -->
      <article class="plan-card premium-featured">
        <span class="premium-label">RECOMMENDED</span>

        <p class="overline">UNLOCK EVERYTHING</p>

        <h2>Premium</h2>

        <div class="plan-price">
          Rp10.000 <span>/ bulan</span>
        </div>

        <div class="plan-divider"></div>

        <ul>
          <li>✓ Semua fitur Free</li>
          <li>✓ Maksimal 5 rekomendasi dupe</li>
          <li>✓ Wishlist tanpa batas</li>
          <li>✓ Riwayat pencarian lengkap</li>
          <li>✓ Filter pencarian lanjutan</li>
        </ul>

        <button
          type="button"
          class="plan-button premium-plan-button"
          :disabled="isPaying || isPremium()"
          @click="startPayment"
        >
          {{
            isPremium()
              ? "Paket Premium Aktif"
              : isPaying
                ? "Menghubungkan ke Midtrans..."
                : "Berlangganan Sekarang"
          }}
        </button>

        <p
          v-if="paymentError"
          class="payment-error"
          role="alert"
        >
          {{ paymentError }}
        </p>

        <p
          v-if="isPremium() && user?.premium_until"
          class="premium-expiry"
        >
          Berlaku sampai:
          {{ formatDate(user.premium_until) }}
        </p>
      </article>

    </section>

    <p class="premium-disclaimer">
      Pembayaran Premium menggunakan Midtrans Sandbox.
      Paket Premium berlaku selama 30 hari setelah pembayaran
      berhasil diverifikasi oleh sistem.
    </p>
  </main>
</template>
