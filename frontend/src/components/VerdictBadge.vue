<script setup>
defineProps({
  verdict: {
    type: String,
    default: 'Go',
  },
})
</script>

<template>
  <span
    class="badge"
    :class="{
      'badge-green': verdict === 'Go' || verdict === 'Green',
      'badge-amber': verdict === 'Go with conditions' || verdict === 'Amber',
      'badge-red': verdict === 'No-Go' || verdict === 'Red',
    }"
  >
    {{ verdict }}
  </span>
</template>

