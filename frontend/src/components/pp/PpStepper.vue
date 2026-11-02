<script setup>
import { Check } from 'lucide-vue-next'

defineProps({
  steps: {
    type: Array,
    required: true
    // Array of: { title, subtitle, status: 'done' | 'current' | 'upcoming', progress: Number }
  }
})
</script>

<template>
  <div class="pp-stepper-container">
    <div class="pp-stepper">
      <div
        v-for="(s, idx) in steps"
        :key="idx"
        class="step-wrapper"
      >
        <div class="step-item" :class="[`step-${s.status}`]">
          <!-- Step Indicator Icon -->
          <div class="step-indicator">
            <Check v-if="s.status === 'done'" :size="13" class="check-icon" />
            <span v-else>{{ idx + 1 }}</span>
          </div>

          <!-- Step Content -->
          <div class="step-content">
            <div class="step-title-row">
              <span class="step-title">{{ s.title }}</span>
              <span v-if="s.status === 'current' && s.progress !== undefined" class="step-progress-pct font-mono">
                · {{ s.progress }}%
              </span>
            </div>

            <!-- Progress bar for in-progress step -->
            <div v-if="s.status === 'current' && s.progress !== undefined" class="step-bar-track">
              <div class="step-bar-fill" :style="{ width: `${s.progress}%` }" />
            </div>

            <div v-if="s.subtitle" class="step-subtitle">
              {{ s.subtitle }}
            </div>
          </div>
        </div>

        <!-- Connecting line to next step -->
        <div
          v-if="idx < steps.length - 1"
          class="step-divider-line"
          :class="{ 'line-done': s.status === 'done' }"
        />
      </div>
    </div>
  </div>
</template>

<style scoped>
.pp-stepper-container {
  background: var(--pp-surface, #FFFFFF);
  border: 1px solid var(--pp-border, #E4E7EC);
  border-radius: var(--pp-radius-lg, 12px);
  padding: 16px 22px;
  box-shadow: 0 1px 2px rgba(16, 24, 40, 0.04);
  margin-bottom: 20px;
}

.pp-stepper {
  display: flex;
  align-items: center;
  justify-content: space-between;
  width: 100%;
}

.step-wrapper {
  display: flex;
  align-items: center;
  flex: 1;
}

.step-wrapper:last-child {
  flex: 0 0 auto;
}

.step-item {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.step-indicator {
  width: 22px;
  height: 22px;
  border-radius: 50%;
  display: flex;
  align-items: center;
  justify-content: center;
  font-size: 11px;
  font-weight: 700;
  flex-shrink: 0;
  margin-top: 1px;
  transition: all 0.2s ease;
}

/* Done: Green */
.step-done .step-indicator {
  background: var(--pp-success, #12B76A);
  color: #FFFFFF;
  border: 2px solid var(--pp-success, #12B76A);
}
.check-icon {
  stroke-width: 3;
}

/* Current: Brand / In progress */
.step-current .step-indicator {
  background: #FFFFFF;
  color: var(--pp-brand, #4F46E5);
  border: 2px solid var(--pp-brand, #4F46E5);
}

/* Upcoming: Gray */
.step-upcoming .step-indicator {
  background: #FFFFFF;
  color: var(--pp-muted, #667085);
  border: 2px solid var(--pp-border, #E4E7EC);
}

/* Connecting Line */
.step-divider-line {
  flex: 1;
  height: 2px;
  background: var(--pp-border, #E4E7EC);
  margin: 0 14px;
}

.step-divider-line.line-done {
  background: var(--pp-success, #12B76A);
}

.step-content {
  display: flex;
  flex-direction: column;
  gap: 2px;
}

.step-title-row {
  display: flex;
  align-items: center;
  gap: 4px;
}

.step-title {
  font-size: 13px;
  font-weight: 650;
  color: var(--pp-ink, #0F172A);
  line-height: 1.2;
}

.step-upcoming .step-title {
  color: var(--pp-muted, #667085);
  font-weight: 500;
}

.step-progress-pct {
  font-size: 12px;
  font-weight: 600;
  color: var(--pp-brand, #4F46E5);
}

.step-subtitle {
  font-size: 11px;
  color: var(--pp-muted, #667085);
  font-family: var(--pp-font-mono, monospace);
}

.step-bar-track {
  width: 100%;
  min-width: 100px;
  max-width: 130px;
  height: 4px;
  background: #EEF2FF;
  border-radius: 9999px;
  overflow: hidden;
  margin: 3px 0 2px 0;
}

.step-bar-fill {
  height: 100%;
  background: var(--pp-brand, #4F46E5);
  border-radius: 9999px;
  transition: width 0.3s ease;
}
</style>
