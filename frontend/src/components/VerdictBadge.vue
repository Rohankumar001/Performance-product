<script setup>
import { computed } from 'vue'

const props = defineProps({
  verdict: {
    type: String,
    default: 'Go',
  },
})

const badgeClass = computed(() => {
  const v = (props.verdict || '').toLowerCase()
  if (['go', 'green', 'completed', 'passed', 'healthy', 'connected'].includes(v)) return 'badge-green'
  if (['running', 'active', 'initializing'].includes(v)) return 'badge-blue'
  if (['go with conditions', 'amber', 'stopped', 'degraded', 'warning'].includes(v)) return 'badge-amber'
  if (['no-go', 'red', 'failed', 'error', 'breaking_point_reached'].includes(v)) return 'badge-red'
  return 'badge-gray'
})
</script>

<template>
  <span class="badge" :class="badgeClass">
    <span class="bdot"></span>
    {{ verdict }}
  </span>
</template>

