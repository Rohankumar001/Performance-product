<script setup>
defineProps({
  label: { type: String, default: '' },
  required: { type: Boolean, default: false },
  hint: { type: String, default: '' },
  statusBadge: { type: String, default: '' }, // e.g. "✓ reachable"
  statusType: { type: String, default: 'success' } // 'success' | 'warn' | 'error'
})
</script>

<template>
  <div class="pp-field">
    <div v-if="label || statusBadge" class="field-header">
      <label class="field-label">
        {{ label }}
        <span v-if="required" class="required-star">*</span>
      </label>
      <span v-if="statusBadge" :class="['field-status-badge', `status-${statusType}`]">
        {{ statusBadge }}
      </span>
    </div>

    <div class="field-control">
      <slot />
    </div>

    <p v-if="hint" class="field-hint">{{ hint }}</p>
  </div>
</template>

<style scoped>
.pp-field {
  display: flex;
  flex-direction: column;
  gap: 6px;
  width: 100%;
}

.field-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.field-label {
  font-size: 12px;
  font-weight: 600;
  color: var(--pp-ink-2, #344054);
}

.required-star {
  color: var(--pp-danger, #F04438);
  margin-left: 2px;
}

.field-status-badge {
  font-size: 11px;
  font-weight: 600;
}

.field-status-badge.status-success {
  color: var(--pp-success-text, #027A48);
}

.field-status-badge.status-warn {
  color: var(--pp-warning-text, #B54708);
}

.field-status-badge.status-error {
  color: var(--pp-danger-text, #B42318);
}

.field-control {
  position: relative;
  display: flex;
  align-items: center;
}

.field-control :deep(input),
.field-control :deep(select),
.field-control :deep(textarea) {
  width: 100%;
  height: 38px;
  padding: 8px 12px;
  font-size: 13.5px;
  color: var(--pp-ink, #0F172A);
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #D0D5DD);
  border-radius: var(--pp-radius-md, 8px);
  outline: none;
  font-family: inherit;
  transition: all 0.15s ease;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.03);
}

.field-control :deep(input:focus),
.field-control :deep(select:focus),
.field-control :deep(textarea:focus) {
  border-color: var(--pp-brand, #4F46E5);
  box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.12);
}

.field-control :deep(textarea) {
  height: auto;
  min-height: 80px;
}

.field-hint {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  margin: 0;
  line-height: 1.4;
}
</style>

