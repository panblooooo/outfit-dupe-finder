<script setup>
import { inject } from "vue";
import { useRouter } from "vue-router";

const router = useRouter();
const currentUser = inject("currentUser");

const user = currentUser;
const isPremium = () => user.value?.plan === "premium";
</script>

<template>
  <main class="premium-page">
    <button class="back-link" @click="router.push('/')">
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

        <button class="plan-button" disabled>
          Paket Gratis
        </button>
      </article>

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

        <button class="plan-button premium-plan-button" disabled>
          {{ isPremium() ? "Paket Premium Aktif" : "Pembayaran Segera Hadir" }}
        </button>

        <p v-if="isPremium() && user.premium_until" class="premium-expiry">
          Berlaku sampai:
          {{ new Date(user.premium_until).toLocaleDateString("id-ID") }}
        </p>
      </article>
    </section>

    <p class="premium-disclaimer">
      Fitur Wishlist dan Riwayat Pencarian sudah tersedia untuk pengguna Premium.
      Filter lanjutan masih dalam tahap pengembangan. Pembayaran Premium belum tersedia.
    </p>
  </main>
</template>
