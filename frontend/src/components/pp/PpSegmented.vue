<script setup>
defineProps({
  modelValue: { type: String, required: true },
  options: {
    type: Array,
    required: true
    // Array of: { label, value, icon } or strings
  },
  size: { type: String, default: 'md' } // 'sm' | 'md'
})

const emit = defineEmits(['update:modelValue'])

function select(val) {
  emit('update:modelValue', val)
}
</script>

<template>
  <div :class="['pp-segmented-group', `size-${size}`]">
    <button
      v-for="opt in options"
      :key="typeof opt === 'string' ? opt : opt.value"
      type="button"
      :class="[
        'pp-segmented-btn',
        { active: modelValue === (typeof opt === 'string' ? opt : opt.value) }
      ]"
      @click="select(typeof opt === 'string' ? opt : opt.value)"
    >
      <component
        :is="opt.icon"
        v-if="typeof opt === 'object' && opt.icon"
        :size="size === 'sm' ? 13 : 14"
        class="btn-icon"
      />
      <span>{{ typeof opt === 'string' ? opt : opt.label }}</span>
    </button>
  </div>
</template>

<style scoped>
.pp-segmented-group {
  display: inline-flex;
  align-items: center;
  background: #F2F4F7;
  padding: 3px;
  border-radius: var(--pp-radius-md, 8px);
  gap: 2px;
}

.pp-segmented-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 12px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
  background: transparent;
  border: none;
  border-radius: var(--pp-radius-sm, 6px);
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
}

.size-sm .pp-segmented-btn {
  padding: 4px 9px;
  font-size: 11.5px;
}

.pp-segmented-btn:hover:not(.active) {
  color: var(--pp-ink, #0F172A);
}

.pp-segmented-btn.active {
  background: var(--pp-surface, #FFFFFF);
  color: var(--pp-ink, #0F172A);
  box-shadow: 0 1px 3px rgba(16, 24, 40, 0.08);
}
</style>

