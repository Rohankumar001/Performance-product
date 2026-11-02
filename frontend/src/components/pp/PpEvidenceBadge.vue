<script setup>
defineProps({
  badge: {
    type: String,
    default: 'MEASURED', // 'MEASURED' | 'CALC' | 'VERIFIED'
  }
})
</script>

<template>
  <span :class="['pp-evidence-badge', `badge-${badge.toLowerCase()}`]">
    {{ badge }}
  </span>
</template>

<style scoped>
.pp-evidence-badge {
  display: inline-flex;
  align-items: center;
  font-size: 9.5px;
  font-weight: 700;
  padding: 1.5px 6px;
  border-radius: 4px;
  text-transform: uppercase;
  letter-spacing: 0.06em;
  line-height: 1.2;
}

.badge-measured {
  background: var(--pp-evidence-measured-bg, #EFF8FF);
  color: var(--pp-evidence-measured-text, #175CD3);
  border: 1px solid var(--pp-evidence-measured-border, #B2DDFF);
}

.badge-calc {
  background: var(--pp-evidence-calc-bg, #F9F5FF);
  color: var(--pp-evidence-calc-text, #6941C6);
  border: 1px solid var(--pp-evidence-calc-border, #E9D7FE);
}

.badge-verified {
  background: var(--pp-evidence-verified-bg, #ECFDF3);
  color: var(--pp-evidence-verified-text, #027A48);
  border: 1px solid var(--pp-evidence-verified-border, #A6F4C5);
}
</style>

