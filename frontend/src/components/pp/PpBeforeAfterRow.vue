<script setup>
import PpEvidenceBadge from './PpEvidenceBadge.vue'

defineProps({
  title: { type: String, required: true },
  subtitle: { type: String, default: '' },
  beforeSec: { type: [Number, String], required: true },
  afterSec: { type: [Number, String], required: true },
  speedup: { type: String, required: true },
  maxSec: { type: Number, default: 5.0 }
})
</script>

<template>
  <div class="pp-ba-row">
    <div class="ba-info">
      <span class="ba-title">{{ title }}</span>
      <span v-if="subtitle" class="ba-subtitle">{{ subtitle }}</span>
    </div>

    <!-- Paired Bars Container -->
    <div class="ba-bars-col">
      <!-- Before Bar (Red) -->
      <div class="bar-track">
        <div
          class="bar-fill fill-before"
          :style="{ width: `${Math.min(100, (parseFloat(beforeSec) / maxSec) * 100)}%` }"
        />
        <span class="bar-text font-mono">{{ beforeSec }} s</span>
      </div>

      <!-- After Bar (Green) -->
      <div class="bar-track">
        <div
          class="bar-fill fill-after"
          :style="{ width: `${Math.min(100, (parseFloat(afterSec) / maxSec) * 100)}%` }"
        />
        <span class="bar-text font-mono text-green">{{ afterSec }} s</span>
      </div>
    </div>

    <!-- Multiplier on Right -->
    <div class="ba-speedup-col">
      <span class="speedup-val">{{ speedup }}</span>
      <PpEvidenceBadge badge="VERIFIED" />
    </div>
  </div>
</template>

<style scoped>
.pp-ba-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 16px;
  padding: 12px 0;
  border-bottom: 1px solid var(--pp-divider, #EEF0F3);
}

.pp-ba-row:last-child {
  border-bottom: none;
}

.ba-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
  width: 200px;
  flex-shrink: 0;
}

.ba-title {
  font-size: 13px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
}

.ba-subtitle {
  font-size: 11px;
  color: var(--pp-muted, #667085);
}

.ba-bars-col {
  flex: 1;
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-width: 440px;
}

.bar-track {
  display: flex;
  align-items: center;
  gap: 8px;
  height: 12px;
}

.bar-fill {
  height: 100%;
  border-radius: 4px;
  transition: width 0.3s ease;
}

.fill-before {
  background: #F97066;
}

.fill-after {
  background: #12B76A;
}

.bar-text {
  font-size: 11px;
  font-weight: 600;
  color: var(--pp-ink-2, #344054);
  white-space: nowrap;
}

.bar-text.text-green {
  color: #027A48;
}

.ba-speedup-col {
  display: flex;
  align-items: center;
  gap: 8px;
  width: 90px;
  justify-content: flex-end;
  flex-shrink: 0;
}

.speedup-val {
  font-size: 20px;
  font-weight: 800;
  color: var(--pp-ink, #0F172A);
  letter-spacing: -0.02em;
}
</style>

