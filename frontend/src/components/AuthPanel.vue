<script setup>
import { ref, watch } from "vue";
import { api } from "../api";

const props = defineProps({
  mode: {
    type: String,
    default: "login",
  },
  onLogin: {
    type: Function,
    required: true,
  },
});

const emit = defineEmits(["mode-change", "close"]);

const email = ref("");
const password = ref("");
const loading = ref(false);
const error = ref("");
const success = ref("");

watch(() => props.mode, () => {
  error.value = "";
  success.value = "";
});

async function handleSubmit() {
  loading.value = true;
  error.value = "";
  success.value = "";

  try {
    if (props.mode === "register") {
      await api.register(email.value, password.value);
      success.value =
        "Registrasi berhasil! Silakan masuk menggunakan akunmu.";
      emit("mode-change", "login");
      password.value = "";
    } else {
      await props.onLogin(email.value, password.value);
      emit("close");
    }
  } catch (err) {
    error.value = err.message;
  } finally {
    loading.value = false;
  }
}

function switchMode() {
  error.value = "";
  success.value = "";
  emit("mode-change", props.mode === "login" ? "register" : "login");
}
</script>

<template>
  <div class="auth-overlay">
    <section class="auth-card">
      <button
        class="auth-close"
        aria-label="Tutup"
        @click="emit('close')"
      >
        ×
      </button>

      <p class="overline">DUPE FINDER ACCOUNT</p>

      <h2>
        {{ mode === "login" ? "Selamat datang." : "Buat akunmu." }}
      </h2>

      <p class="auth-description">
        {{
          mode === "login"
            ? "Masuk untuk menemukan dupe fashion favoritmu."
            : "Daftar gratis dan mulai temukan gaya lokal favoritmu."
        }}
      </p>

      <form @submit.prevent="handleSubmit">
        <label class="auth-field">
          Email
          <input
            v-model="email"
            type="email"
            placeholder="nama@email.com"
            autocomplete="email"
            required
          />
        </label>

        <label class="auth-field">
          Password
          <input
            v-model="password"
            type="password"
            placeholder="Minimal 8 karakter"
            minlength="8"
            maxlength="128"
            :autocomplete="
              mode === 'login'
                ? 'current-password'
                : 'new-password'
            "
            required
          />
        </label>

        <p v-if="error" class="auth-error">
          {{ error }}
        </p>

        <p v-if="success" class="auth-success">
          {{ success }}
        </p>

        <button
          class="primary-button auth-submit"
          type="submit"
          :disabled="loading"
        >
          {{
            loading
              ? "Memproses..."
              : mode === "login"
                ? "Masuk"
                : "Daftar Gratis"
          }}
        </button>
      </form>

      <p class="auth-switch">
        {{ mode === "login" ? "Belum punya akun?" : "Sudah punya akun?" }}

        <button type="button" @click="switchMode">
          {{ mode === "login" ? "Daftar sekarang" : "Masuk" }}
        </button>
      </p>

      <p v-if="mode === 'register'" class="auth-free-note">
        Pendaftaran dimulai dengan paket Free.
      </p>
    </section>
  </div>
</template>
