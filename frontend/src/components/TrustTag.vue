<script setup>
import { computed } from 'vue'

const props = defineProps({
  type: {
    type: String,
    required: true,
    validator: v => ['Measured', 'Calculated', 'Verified'].includes(v)
  }
})

const meta = computed(() => {
  if (props.type === 'Measured') return { cls: 'tag-m', title: 'Recorded during the test.' }
  if (props.type === 'Calculated') return { cls: 'tag-c', title: 'Worked out from measured numbers.' }
  return { cls: 'tag-v', title: 'Checked directly on your site.' }
})
</script>

<template>
  <span :class="['tag', meta.cls]" :title="`${type}: ${meta.title}`">
    {{ type }}
  </span>
</template>
