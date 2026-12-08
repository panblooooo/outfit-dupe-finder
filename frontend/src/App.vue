
<script setup>
import { ref, onMounted, provide } from "vue";
import { useRouter, RouterView } from "vue-router";

import { api } from "./api";
import Header from "./components/Header.vue";
import AuthPanel from "./components/AuthPanel.vue";

const router = useRouter();

const user = ref(null);
const health = ref("checking");
const authOpen = ref(false);
const authMode = ref("login");

provide("currentUser", user);

function openAuth(mode = "login") {
  authMode.value = mode;
  authOpen.value = true;
}

function closeAuth() {
  authOpen.value = false;
}

function openPremium() {
  router.push("/premium");
}

provide("openPremium", openPremium);

async function handleLogin(email, password) {
  await api.login(email, password);
  user.value = await api.me();
}

async function handleLogout() {
  try {
    await api.logout();
  } catch {
    api.clearToken();
  } finally {
    user.value = null;
    router.push("/");
  }
}

function handleCompare(product, budget) {
  if (!user.value) {
    openAuth("login");
    return;
  }

  router.push({
    path: "/comparison",
    query: {
      productId: product.id,
      budget,
    },
  });
}

function openWishlist() {
  if (!user.value) {
    openAuth("login");
    return;
  }

  if (user.value.plan !== "premium") {
    openPremium();
    return;
  }

  router.push("/wishlist");
}

function openHistory() {
  if (!user.value) {
    openAuth("login");
    return;
  }

  if (user.value.plan !== "premium") {
    openPremium();
    return;
  }

  router.push("/history");
}

onMounted(async () => {
  try {
    await api.health();
    health.value = "online";
  } catch {
    health.value = "offline";
  }

  if (api.isAuthenticated()) {
    try {
      user.value = await api.me();
    } catch {
      api.clearToken();
      user.value = null;
    }
  }
});
</script>

<template>
  <div class="app">
    <Header
      :user="user"
      @home="router.push('/')"
      @open-auth="openAuth"
      @logout="handleLogout"
      @open-premium="openPremium"
      @open-wishlist="openWishlist"
      @open-history="openHistory"
    />

    <div class="api-status">
      <span
        class="status-dot"
        :class="{
          online: health === 'online',
          offline: health === 'offline',
        }"
      ></span>
      <span>
        {{
          health === "checking"
            ? "Menghubungkan ke server..."
            : health === "online"
              ? "Server terhubung"
              : "Server tidak terhubung"
        }}
      </span>
    </div>

    <main>
      <RouterView v-slot="{ Component }">
        <component
          :is="Component"
          @compare="handleCompare"
        />
      </RouterView>
    </main>

    <footer class="site-footer">
      <div>
        <strong>DUPE FINDER</strong>
        <p>Gaya lebih cerdas, dukung brand lokal.</p>
      </div>
      <span>© 2026 Outfit Dupe Finder</span>
    </footer>

    <AuthPanel
      v-if="authOpen"
      :mode="authMode"
      :on-login="handleLogin"
      @mode-change="authMode = $event"
      @close="closeAuth"
    />
  </div>
</template>
