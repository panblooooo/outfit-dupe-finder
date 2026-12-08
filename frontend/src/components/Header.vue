<script setup>
defineProps({
  user: {
    type: Object,
    default: null,
  },
});

const emit = defineEmits([
  "home",
  "open-auth",
  "logout",
  "open-premium",
  "open-wishlist",
  "open-history",
]);
</script>

<template>
  <header class="site-header">
    <a
      class="logo"
      href="#"
      @click.prevent="emit('home')"
    >
      Dupe finder<span>.</span>
    </a>

    <div class="header-actions">
      <button
        class="header-button header-primary"
        @click="emit('open-premium')"
      >
        Paket Premium
      </button>

      <template v-if="user">
        <button
          class="header-button"
          @click="emit('open-wishlist')"
        >
          {{ user.plan === "premium" ? "Wishlist" : "Wishlist Premium" }}
        </button>

        <button
          class="header-button"
          @click="emit('open-history')"
        >
          {{ user.plan === "premium" ? "Riwayat" : "Riwayat Premium" }}
        </button>

        <span class="account-badge">
          {{ user.email }}
          <strong>
            {{ user.plan === "premium" ? "PREMIUM" : "FREE" }}
          </strong>
        </span>

        <button
          class="header-button"
          @click="emit('logout')"
        >
          Keluar
        </button>
      </template>

      <template v-else>
        <button
          class="header-button"
          @click="emit('open-auth', 'login')"
        >
          Masuk
        </button>

        <button
          class="header-button header-primary"
          @click="emit('open-auth', 'register')"
        >
          Daftar
        </button>
      </template>
    </div>
  </header>
</template>
