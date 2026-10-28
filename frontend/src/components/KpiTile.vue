<script setup>
defineProps({
  title: String,
  value: [String, Number],
  subtitle: String,
  status: {
    type: String,
    default: 'normal', // normal | warn | danger
  },
})
</script>

<template>
  <div class="kpi-tile">
    <div class="kpi-title">{{ title }}</div>
    <div class="kpi-value">{{ value }}</div>
    <div v-if="subtitle" class="kpi-sub" :class="status">
      {{ subtitle }}
    </div>
  </div>
</template>

