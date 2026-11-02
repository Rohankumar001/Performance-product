<script setup>
defineProps({
  title: { type: String, default: '' },
  subtitle: { type: String, default: '' },
  noPadding: { type: Boolean, default: false }
})
</script>

<template>
  <div class="pp-card">
    <div v-if="title || $slots.header || $slots.actions" class="pp-card-header">
      <div class="pp-card-title-group">
        <h3 v-if="title" class="pp-card-title">{{ title }}</h3>
        <p v-if="subtitle" class="pp-card-subtitle">{{ subtitle }}</p>
        <slot name="header" />
      </div>
      <div v-if="$slots.actions" class="pp-card-actions">
        <slot name="actions" />
      </div>
    </div>
    <div :class="['pp-card-body', { 'no-padding': noPadding }]">
      <slot />
    </div>
    <div v-if="$slots.footer" class="pp-card-footer">
      <slot name="footer" />
    </div>
  </div>
</template>

<style scoped>
.pp-card {
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-lg, 12px);
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  display: flex;
  flex-direction: column;
  overflow: hidden;
  transition: border-color 0.15s ease;
}

.pp-card-header {
  padding: 14px 18px;
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
}

.pp-card-title-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.pp-card-title {
  font-size: 14px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
  margin: 0;
  line-height: 1.3;
}

.pp-card-subtitle {
  font-size: 12px;
  color: var(--pp-muted, #667085);
  margin: 0;
}

.pp-card-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

.pp-card-body {
  padding: 16px 18px;
  flex: 1;
}

.pp-card-body.no-padding {
  padding: 0;
}

.pp-card-footer {
  padding: 12px 18px;
  border-top: 1px solid var(--pp-divider, #EEF0F3);
  background: #FAFAFC;
  display: flex;
  align-items: center;
  justify-content: space-between;
}
</style>

