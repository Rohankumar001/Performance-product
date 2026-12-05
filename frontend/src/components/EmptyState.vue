<script setup>
import { Inbox } from 'lucide-vue-next'

defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  loading: { type: Boolean, default: false },
})
</script>

<template>
  <div class="empty-state">
    <div v-if="loading" class="empty-state-icon is-loading">
      <span class="proc-spinner"></span>
    </div>
    <div v-else class="empty-state-icon">
      <slot name="icon">
        <Inbox :size="20" />
      </slot>
    </div>
    <h3 class="empty-state-title">{{ title }}</h3>
    <p v-if="description" class="empty-state-desc">{{ description }}</p>
    <div v-if="$slots.action" class="empty-state-actions">
      <slot name="action" />
    </div>
  </div>
</template>
