<script setup>
defineProps({
  severity: {
    type: String,
    default: 'Medium',
  },
})
</script>

<template>
  <span
    class="badge"
    :class="{
      'badge-red': severity === 'Critical',
      'badge-amber': severity === 'High',
      'badge-gray': severity === 'Medium' || severity === 'Low',
    }"
  >
    {{ severity }}
  </span>
</template>

