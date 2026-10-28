<script setup>
defineProps({
  label: {
    type: String,
    required: true,
  },
})
</script>

<template>
  <span
    class="badge"
    :class="{
      'badge-green': label === 'MEASURED' || label === 'VERIFIED',
      'badge-amber': label === 'CALCULATED',
      'badge-gray': label === 'Client input',
    }"
  >
    {{ label }}
  </span>
</template>

