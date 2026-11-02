<script setup>
import PpSeverityTag from './PpSeverityTag.vue'

defineProps({
  severity: { type: String, default: 'CRITICAL' }, // 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'INFO'
  findingId: { type: String, required: true },
  timestamp: { type: String, default: '' },
  title: { type: String, required: true },
  whatItMeans: { type: String, default: '' },
  where: { type: String, default: '' }
})

const emit = defineEmits(['see-evidence', 'suggested-fix'])
</script>

<template>
  <div :class="['pp-finding-card', `border-${severity.toLowerCase()}`]">
    <div class="finding-top-row">
      <PpSeverityTag :severity="severity" />
      <span class="finding-meta font-mono">{{ findingId }} <template v-if="timestamp">· {{ timestamp }}</template></span>
    </div>

    <h4 class="finding-title">{{ title }}</h4>

    <p v-if="whatItMeans" class="finding-detail">
      <strong>What it means:</strong> {{ whatItMeans }}
    </p>

    <div v-if="where" class="finding-where font-mono">
      <strong>Where:</strong> {{ where }}
    </div>

    <div v-if="$slots.actions || severity === 'CRITICAL'" class="finding-actions">
      <slot name="actions">
        <button type="button" class="btn-action-outline" @click="emit('see-evidence')">
          See evidence
        </button>
        <button type="button" class="btn-action-outline primary" @click="emit('suggested-fix')">
          Suggested fix
        </button>
      </slot>
    </div>
  </div>
</template>

<style scoped>
.pp-finding-card {
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #E4E7EC);
  border-left-width: 4px;
  border-radius: var(--pp-radius-md, 8px);
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.03);
  transition: all 0.15s ease;
}

.pp-finding-card:hover {
  box-shadow: 0 2px 6px rgba(16, 24, 40, 0.06);
}

.border-critical {
  border-left-color: #F04438;
}

.border-high {
  border-left-color: #F79009;
}

.border-medium {
  border-left-color: #2E90FA;
}

.border-info {
  border-left-color: #026AA2;
}

.finding-top-row {
  display: flex;
  align-items: center;
  gap: 8px;
}

.finding-meta {
  font-size: 11px;
  color: var(--pp-muted, #667085);
}

.finding-title {
  font-size: 13px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
  margin: 0;
  line-height: 1.3;
}

.finding-detail {
  font-size: 12px;
  color: var(--pp-ink-2, #344054);
  margin: 0;
  line-height: 1.45;
}

.finding-where {
  font-size: 11px;
  color: var(--pp-muted, #667085);
  background: #F8FAFC;
  padding: 4px 8px;
  border-radius: 4px;
  border: 1px solid #EEF0F3;
  word-break: break-all;
}

.finding-actions {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-top: 4px;
}

.btn-action-outline {
  background: #FFFFFF;
  border: 1px solid #D0D5DD;
  color: #344054;
  font-size: 11.5px;
  font-weight: 600;
  padding: 4px 10px;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}

.btn-action-outline:hover {
  background: #F8FAFC;
  border-color: #98A2B3;
}

.btn-action-outline.primary {
  color: var(--pp-brand, #4F46E5);
  border-color: #C7D2FE;
  background: #F5F7FF;
}

.btn-action-outline.primary:hover {
  background: #EEF2FF;
}
</style>

