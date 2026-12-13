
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
const resending = ref(false);
const error = ref("");
const success = ref("");
const awaitingVerification = ref(false);

watch(() => props.mode, () => {
  error.value = "";
  success.value = "";
  awaitingVerification.value = false;
});

async function handleSubmit() {
  loading.value = true;
  error.value = "";
  success.value = "";

  try {
    if (props.mode === "register") {
      const result = await api.register(
        email.value,
        password.value
      );

      awaitingVerification.value = true;
      success.value =
        result.message ||
        "Registrasi berhasil. Silakan periksa email untuk verifikasi.";

      password.value = "";
    } else {
      await props.onLogin(email.value, password.value);
      emit("close");
    }
  } catch (err) {
    error.value = err.message;

    if (
      props.mode === "register" &&
      err.message.toLowerCase().includes("kirim ulang")
    ) {
      awaitingVerification.value = true;
      password.value = "";
    }
  } finally {
    loading.value = false;
  }
}

async function handleResend() {
  if (!email.value.trim()) {
    error.value = "Masukkan alamat email terlebih dahulu.";
    return;
  }

  resending.value = true;
  error.value = "";
  success.value = "";

  try {
    const result = await api.resendVerification(email.value);

    success.value =
      result.message ||
      "Permintaan pengiriman ulang berhasil diproses.";
  } catch (err) {
    error.value = err.message;
  } finally {
    resending.value = false;
  }
}

function switchMode() {
  error.value = "";
  success.value = "";
  awaitingVerification.value = false;
  password.value = "";

  emit(
    "mode-change",
    props.mode === "login" ? "register" : "login"
  );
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
        {{
          awaitingVerification
            ? "Periksa emailmu."
            : mode === "login"
              ? "Selamat datang."
              : "Buat akunmu."
        }}
      </h2>

      <p class="auth-description">
        {{
          awaitingVerification
            ? "Kami sudah memproses pendaftaranmu. Verifikasi alamat email sebelum masuk ke akun."
            : mode === "login"
              ? "Masuk untuk menemukan dupe fashion favoritmu."
              : "Daftar gratis dan mulai temukan gaya lokal favoritmu."
        }}
      </p>

      <div
        v-if="awaitingVerification"
        class="verification-pending"
      >
        <p>
          <strong>Email tujuan:</strong>
        </p>

        <p class="verification-email">
          {{ email }}
        </p>

        <p>
          Buka inbox email kamu dan klik tombol
          <strong>Verifikasi Email</strong>
          yang kami kirimkan.
        </p>

        <p>
          Periksa juga folder Spam atau Promosi
          apabila email belum ditemukan.
        </p>

        <button
          class="primary-button auth-submit"
          type="button"
          :disabled="resending"
          @click="handleResend"
        >
          {{
            resending
              ? "Mengirim ulang..."
              : "Kirim Ulang Email Verifikasi"
          }}
        </button>

        <button
          class="verification-back-button"
          type="button"
          @click="switchMode"
        >
          Kembali ke Login
        </button>
      </div>

      <form
        v-else
        @submit.prevent="handleSubmit"
      >
        <label class="auth-field">
          Email
          <input
            v-model="email"
            type="email"
            placeholder="nama@gmail.com"
            autocomplete="email"
            maxlength="255"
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
            :autocomplete="mode === 'login' ? 'current-password' : 'new-password'"
            required
          />
        </label>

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

      <p v-if="error" class="auth-error" role="alert">
        {{ error }}
      </p>

      <p v-if="success" class="auth-success" role="status">
        {{ success }}
      </p>

      <p
        v-if="!awaitingVerification"
        class="auth-switch"
      >
        {{ mode === "login" ? "Belum punya akun?" : "Sudah punya akun?" }}

        <button
          type="button"
          @click="switchMode"
        >
          {{ mode === "login" ? "Daftar sekarang" : "Masuk" }}
        </button>
      </p>

      <p
        v-if="mode === 'register' && !awaitingVerification"
        class="auth-free-note"
      >
        Pendaftaran dimulai dengan paket Free.
        Semua alamat email valid dapat digunakan.
      </p>
    </section>
  </div>
</template>
