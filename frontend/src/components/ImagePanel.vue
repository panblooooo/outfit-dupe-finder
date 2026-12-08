<script setup>
defineProps({
  src: {
    type: String,
    default: "",
  },
  className: {
    type: String,
    default: "",
  },
  label: {
    type: String,
    default: "Outfit",
  },
});
</script>

<template>
  <div :class="['image-panel', className]">
    <img
      v-if="src"
      :src="src"
      :alt="label"
      loading="lazy"
    />

    <div v-else class="image-placeholder">
      <span>DF</span>
      <small>STYLE, MADE LOCAL</small>
    </div>
  </div>
</template>
