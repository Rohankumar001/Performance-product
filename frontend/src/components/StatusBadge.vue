<script setup>
import { computed } from 'vue'

const props = defineProps({
  tone: {
    type: String,
    default: 'neutral', // 'success' | 'warning' | 'danger' | 'info' | 'neutral'
  },
  label: {
    type: String,
    default: '',
  },
  dot: {
    type: Boolean,
    default: true,
  },
  pulse: {
    type: Boolean,
    default: false,
  },
})

const badgeClass = computed(() => {
  switch (props.tone) {
    case 'success':
      return 'badge-green'
    case 'warning':
      return 'badge-amber'
    case 'danger':
      return 'badge-red'
    case 'info':
      return 'badge-blue'
    default:
      return 'badge-gray'
  }
})
</script>

<template>
  <span class="badge" :class="[badgeClass, { 'is-pulsing': pulse }]">
    <span v-if="dot" class="bdot"></span>
    <slot>{{ label }}</slot>
  </span>
</template>
