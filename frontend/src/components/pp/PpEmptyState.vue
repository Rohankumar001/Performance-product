<script setup>
defineProps({
  title: { type: String, required: true },
  description: { type: String, default: '' },
  actionLabel: { type: String, default: '' }
})

const emit = defineEmits(['action'])
</script>

<template>
  <div class="pp-empty-state">
    <div class="empty-icon-slot">
      <slot name="icon" />
    </div>
    <h3 class="empty-title">{{ title }}</h3>
    <p v-if="description" class="empty-desc">{{ description }}</p>
    <div v-if="$slots.action || actionLabel" class="empty-action">
      <slot name="action">
        <button type="button" class="btn-empty-action" @click="emit('action')">
          {{ actionLabel }}
        </button>
      </slot>
    </div>
  </div>
</template>

<style scoped>
.pp-empty-state {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  text-align: center;
  padding: 36px 24px;
}

.empty-icon-slot {
  color: var(--pp-muted, #667085);
  margin-bottom: 12px;
}

.empty-title {
  font-size: 14px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
  margin: 0 0 6px 0;
}

.empty-desc {
  font-size: 12.5px;
  color: var(--pp-muted, #667085);
  max-width: 440px;
  margin: 0 0 16px 0;
  line-height: 1.45;
}

.empty-action {
  display: flex;
  align-items: center;
}

.btn-empty-action {
  background: var(--pp-brand, #4F46E5);
  color: #FFFFFF;
  border: 1px solid var(--pp-brand, #4F46E5);
  border-radius: var(--pp-radius-md, 8px);
  padding: 7px 16px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-empty-action:hover {
  background: var(--pp-brand-hover, #4338CA);
}
</style>

