<script setup>
import { computed } from 'vue'

const props = defineProps({
  status: {
    type: String,
    default: 'ok', // 'ok' | 'warn' | 'bad' | 'gray' | 'brand'
  },
  type: {
    type: String,
    default: '',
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
  }
})

const resolvedStatus = computed(() => props.type || props.status || 'ok')
</script>

<template>
  <span :class="['pp-status-pill', `status-${resolvedStatus}`]">
    <span v-if="dot" :class="['status-dot', { pulse }]" />
    <span class="status-label">
      <slot>{{ label }}</slot>
    </span>
  </span>
</template>

<style scoped>
.pp-status-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 3px 9px;
  border-radius: var(--pp-radius-full, 9999px);
  font-size: 12px;
  font-weight: 600;
  line-height: 1.2;
  white-space: nowrap;
}

.status-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  flex-shrink: 0;
}

/* OK / Green */
.status-ok {
  background: var(--pp-success-bg, #ECFDF3);
  color: var(--pp-success-text, #027A48);
  border: 1px solid var(--pp-success-border, #A6F4C5);
}
.status-ok .status-dot {
  background: var(--pp-success, #12B76A);
}

/* Warning / Amber */
.status-warn {
  background: var(--pp-warning-bg, #FFFAEB);
  color: var(--pp-warning-text, #B54708);
  border: 1px solid var(--pp-warning-border, #FEDF89);
}
.status-warn .status-dot {
  background: var(--pp-warning, #F79009);
}

/* Bad / Red */
.status-bad {
  background: var(--pp-danger-bg, #FEF3F2);
  color: var(--pp-danger-text, #B42318);
  border: 1px solid var(--pp-danger-border, #FECDCA);
}
.status-bad .status-dot {
  background: var(--pp-danger, #F04438);
}

/* Gray */
.status-gray {
  background: #F2F4F7;
  color: var(--pp-ink-2, #344054);
  border: 1px solid var(--pp-border, #E4E7EC);
}
.status-gray .status-dot {
  background: var(--pp-faint, #98A2B3);
}

/* Brand / Purple */
.status-brand {
  background: var(--pp-brand-soft, #EEF2FF);
  color: var(--pp-brand, #4F46E5);
  border: 1px solid var(--pp-brand-border, #C7D2FE);
}
.status-brand .status-dot {
  background: var(--pp-brand, #4F46E5);
}

.pulse {
  animation: pulse-dot 1.4s infinite;
}

@keyframes pulse-dot {
  0% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(1.2); }
  100% { opacity: 1; transform: scale(1); }
}
</style>

