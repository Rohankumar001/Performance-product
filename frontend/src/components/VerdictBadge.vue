<script setup>
import { computed } from 'vue'

const props = defineProps({
  verdict: {
    type: String,
    default: 'Go',
  },
})

const indicatorClass = computed(() => {
  const v = (props.verdict || '').toLowerCase()
  if (v.includes('go') && !v.includes('no') && !v.includes('condition')) return 'green'
  if (v.includes('pass') || v.includes('safe') || v.includes('connected') || v.includes('ready') || v.includes('completed')) return 'green'
  if (v.includes('condition') || v.includes('warn') || v.includes('amber')) return 'orange'
  if (v.includes('no-go') || v.includes('fail') || v.includes('breached') || v.includes('danger') || v.includes('error') || v.includes('red')) return 'red'
  if (v.includes('running') || v.includes('active') || v.includes('blue')) return 'blue'
  return 'gray'
})
</script>

<template>
  <span class="indicator-pill" :class="indicatorClass">
    <span class="indicator-dot"></span>
    <span class="indicator-label">{{ verdict }}</span>
  </span>
</template>
