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
  <div class="kpi">
    <div class="k-label">{{ title }}</div>
    <div class="k-val">{{ value }}</div>
    <div
      v-if="subtitle"
      class="k-sub"
      :style="{
        color: status === 'danger' ? 'var(--red)' : (status === 'warn' ? 'var(--amber)' : 'var(--text-3)')
      }"
    >
      {{ subtitle }}
    </div>
  </div>
</template>

