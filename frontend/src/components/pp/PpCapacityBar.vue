<script setup>
import { computed } from 'vue'

const props = defineProps({
  peak: { type: Number, default: 320 },
  safe: { type: Number, default: 450 },
  breakPoint: { type: Number, default: 520 },
  max: { type: Number, default: 600 }
})

const safePct = computed(() => Math.min(100, Math.round((props.safe / props.max) * 100)))
const breakPct = computed(() => Math.min(100, Math.round((props.breakPoint / props.max) * 100)))
const peakPct = computed(() => Math.min(100, Math.round((props.peak / props.max) * 100)))
</script>

<template>
  <div class="pp-capacity-container">
    <div class="capacity-header-row">
      <span class="capacity-header-title">Capacity (concurrent users)</span>
    </div>

    <!-- Segmented Color Track -->
    <div class="capacity-track">
      <!-- Safe Green Segment -->
      <div
        class="track-seg seg-safe"
        :style="{ width: `${safePct}%` }"
        title="Safe capacity zone"
      />
      <!-- Amber Zone -->
      <div
        class="track-seg seg-warn"
        :style="{ width: `${Math.max(0, breakPct - safePct)}%` }"
        title="Warning degradation zone"
      />
      <!-- Red Break Zone -->
      <div
        class="track-seg seg-break"
        :style="{ width: `${Math.max(0, 100 - breakPct)}%` }"
        title="Break point / failure zone"
      />

      <!-- Peak User Marker Needle -->
      <div class="peak-needle" :style="{ left: `${peakPct}%` }">
        <div class="needle-line" />
      </div>
    </div>

    <!-- Markers / Labels below the bar -->
    <div class="capacity-markers-row">
      <span class="marker-zero">0</span>

      <span class="marker-peak" :style="{ left: `${peakPct}%` }">
        Peak {{ peak }}
      </span>

      <span class="marker-safe" :style="{ left: `${safePct}%` }">
        {{ safe }} safe
      </span>

      <span class="marker-break" :style="{ left: `${breakPct}%` }">
        {{ breakPoint }} breaks - max {{ max }}
      </span>
    </div>
  </div>
</template>

<style scoped>
.pp-capacity-container {
  display: flex;
  flex-direction: column;
  gap: 8px;
  width: 100%;
  max-width: 380px;
}

.capacity-header-row {
  display: flex;
  justify-content: flex-end;
}

.capacity-header-title {
  font-size: 11.5px;
  color: var(--pp-muted, #667085);
  font-weight: 500;
}

.capacity-track {
  height: 12px;
  border-radius: 9999px;
  display: flex;
  overflow: visible;
  position: relative;
  background: #E4E7EC;
}

.track-seg {
  height: 100%;
  transition: width 0.3s ease;
}

.seg-safe {
  background: #12B76A;
  border-top-left-radius: 9999px;
  border-bottom-left-radius: 9999px;
}

.seg-warn {
  background: #F79009;
}

.seg-break {
  background: #F04438;
  border-top-right-radius: 9999px;
  border-bottom-right-radius: 9999px;
}

.peak-needle {
  position: absolute;
  top: -4px;
  bottom: -4px;
  width: 2px;
  background: #0F172A;
  transform: translateX(-50%);
  z-index: 2;
}

.needle-line {
  width: 100%;
  height: 100%;
}

.capacity-markers-row {
  position: relative;
  height: 20px;
  font-size: 10.5px;
  color: var(--pp-muted, #667085);
  font-family: var(--pp-font-mono);
}

.marker-zero {
  position: absolute;
  left: 0;
}

.marker-peak {
  position: absolute;
  transform: translateX(-50%);
  color: var(--pp-ink, #0F172A);
  font-weight: 700;
  white-space: nowrap;
}

.marker-safe {
  position: absolute;
  transform: translateX(-50%);
  color: #027A48;
  font-weight: 700;
  white-space: nowrap;
}

.marker-break {
  position: absolute;
  transform: translateX(-50%);
  color: #B42318;
  font-weight: 700;
  white-space: nowrap;
}
</style>

