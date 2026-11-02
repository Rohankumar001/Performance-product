<script setup>
import PpStatusPill from './PpStatusPill.vue'
import PpEvidenceBadge from './PpEvidenceBadge.vue'
import PpCapacityBar from './PpCapacityBar.vue'

defineProps({
  verdictStatus: { type: String, default: 'warn' }, // 'ok' | 'warn' | 'bad'
  verdictLabel: { type: String, default: 'READY WITH 2 CONDITIONS' },
  headline: { type: String, default: 'Safe for 450 concurrent users' },
  subHeadline: { type: String, default: 'after 2 conditions are closed' },
  description: { type: String, default: 'Expected peak at go-live is 320 users, so there is 40% headroom. Above ~520 users, Sales Invoice submit slows past the 1.5 s limit.' },
  peak: { type: Number, default: 320 },
  safe: { type: Number, default: 450 },
  breakPoint: { type: Number, default: 520 },
  max: { type: Number, default: 600 }
})
</script>

<template>
  <div class="pp-verdict-banner">
    <div class="verdict-left">
      <div class="verdict-badge-row">
        <PpStatusPill :status="verdictStatus" :label="verdictLabel" />
        <PpEvidenceBadge badge="VERIFIED" />
      </div>

      <h1 class="verdict-headline">{{ headline }}</h1>
      <p v-if="subHeadline" class="verdict-subheadline">{{ subHeadline }}</p>
      <p v-if="description" class="verdict-desc">{{ description }}</p>
    </div>

    <div class="verdict-right">
      <PpCapacityBar
        :peak="peak"
        :safe="safe"
        :break-point="breakPoint"
        :max="max"
      />
    </div>
  </div>
</template>

<style scoped>
.pp-verdict-banner {
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-lg, 12px);
  padding: 24px 28px;
  box-shadow: 0 1px 3px rgba(16, 24, 40, 0.04);
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 24px;
}

@media (max-width: 1024px) {
  .pp-verdict-banner {
    flex-direction: column;
    align-items: flex-start;
  }
}

.verdict-left {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-width: 620px;
}

.verdict-badge-row {
  display: flex;
  align-items: center;
  gap: 8px;
  margin-bottom: 2px;
}

.verdict-headline {
  font-size: 28px;
  font-weight: 800;
  color: #027A48;
  letter-spacing: -0.02em;
  margin: 0;
  line-height: 1.15;
}

.verdict-subheadline {
  font-size: 15px;
  font-weight: 600;
  color: var(--pp-ink, #0F172A);
  margin: 0;
}

.verdict-desc {
  font-size: 12.5px;
  color: var(--pp-muted, #667085);
  margin-top: 4px;
  line-height: 1.5;
}

.verdict-right {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
  flex-shrink: 0;
}
</style>

