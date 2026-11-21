<script setup>
import { computed } from 'vue'
import { GUIDE } from '@/store'
import { ChevronRight } from 'lucide-vue-next'

const props = defineProps({
  step: {
    type: Number,
    required: true
  }
})

const g = computed(() => GUIDE[props.step] || { what: '', why: '', need: '' })
</script>

<template>
  <details class="guide" open>
    <summary>
      <ChevronRight :size="14" class="chev" />
      About this step
      <span class="hint">Click to hide</span>
    </summary>
    <div class="g-cols">
      <div class="g-col">
        <div class="k">What happens here</div>
        <p>{{ g.what }}</p>
      </div>
      <div class="g-col">
        <div class="k">Why it matters</div>
        <p>{{ g.why }}</p>
      </div>
      <div class="g-col">
        <div class="k">What you need</div>
        <p>{{ g.need }}</p>
      </div>
    </div>
  </details>
</template>
