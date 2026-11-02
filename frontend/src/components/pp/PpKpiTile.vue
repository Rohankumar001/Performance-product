<script setup>
import PpEvidenceBadge from './PpEvidenceBadge.vue'

defineProps({
  label: { type: String, required: true },
  value: { type: [String, Number], required: true },
  unit: { type: String, default: '' },
  denominator: { type: String, default: '' },
  subtext: { type: String, default: '' },
  evidence: { type: String, default: 'MEASURED' },
  breached: { type: Boolean, default: false }
})
</script>

<template>
  <div :class="['pp-kpi-tile', { breached }]">
    <div class="kpi-header">
      <span class="kpi-label">{{ label }}</span>
      <PpEvidenceBadge v-if="evidence" :badge="evidence" />
    </div>

    <div class="kpi-value-row">
      <span class="kpi-number">{{ value }}</span>
      <span v-if="unit" class="kpi-unit">{{ unit }}</span>
      <span v-if="denominator" class="kpi-denom">{{ denominator }}</span>
    </div>

    <div v-if="subtext" class="kpi-subtext" :class="{ 'sub-breached': breached }">
      {{ subtext }}
    </div>
  </div>
</template>

<style scoped>
.pp-kpi-tile {
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-lg, 12px);
  padding: 14px 16px;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  display: flex;
  flex-direction: column;
  gap: 4px;
  transition: all 0.15s ease;
}

.pp-kpi-tile.breached {
  border-color: #FDA29B;
  background: #FFFBFA;
}

.kpi-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}

.kpi-label {
  font-size: 12px;
  font-weight: 500;
  color: var(--pp-muted, #667085);
}

.kpi-value-row {
  display: flex;
  align-items: baseline;
  gap: 4px;
  margin-top: 2px;
}

.kpi-number {
  font-size: 26px;
  font-weight: 700;
  color: var(--pp-ink, #0F172A);
  letter-spacing: -0.02em;
  font-feature-settings: "tnum";
  line-height: 1.1;
}

.pp-kpi-tile.breached .kpi-number {
  color: #D92D20;
}

.kpi-unit {
  font-size: 13px;
  font-weight: 600;
  color: var(--pp-muted, #667085);
}

.kpi-denom {
  font-size: 15px;
  font-weight: 500;
  color: var(--pp-faint, #98A2B3);
}

.kpi-subtext {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  margin-top: 2px;
}

.kpi-subtext.sub-breached {
  color: #B42318;
  font-weight: 500;
}
</style>

