<script setup>
import { computed } from 'vue'
import { GLOSSARY } from '@/store'

const props = defineProps({
  k: {
    type: String,
    required: true
  }
})

const item = computed(() => GLOSSARY[props.k] || { t: props.k, d: '' })
</script>

<template>
  <span
    class="tip"
    tabindex="0"
    role="button"
    :aria-label="`What is ${item.t}?`"
    :data-tip="`${item.t}: ${item.d}`"
  >?</span>
</template>
