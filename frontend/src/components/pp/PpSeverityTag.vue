<script setup>
defineProps({
  severity: {
    type: String,
    required: true // 'CRITICAL' | 'HIGH' | 'MEDIUM' | 'LOW' | 'INFO' | 'FAILING' | 'SLOW' | 'OK' | 'Core' | 'Tool'
  }
})
</script>

<template>
  <span :class="['pp-severity-tag', `sev-${severity.toLowerCase()}`]">
    {{ severity }}
  </span>
</template>

<style scoped>
.pp-severity-tag {
  display: inline-flex;
  align-items: center;
  font-size: 10px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: var(--pp-radius-sm, 6px);
  text-transform: uppercase;
  letter-spacing: 0.04em;
  white-space: nowrap;
}

/* Critical & Failing */
.sev-critical, .sev-failing {
  background: #FEF3F2;
  color: #B42318;
  border: 1px solid #FECDCA;
}

/* High & Slow */
.sev-high {
  background: #FFFAEB;
  color: #B54708;
  border: 1px solid #FEDF89;
}
.sev-slow {
  background: #FEF08A;
  color: #854D0E;
  border: 1px solid #FDE047;
}

/* Medium */
.sev-medium {
  background: #EFF8FF;
  color: #175CD3;
  border: 1px solid #B2DDFF;
}

/* OK */
.sev-ok {
  background: #ECFDF3;
  color: #027A48;
  border: 1px solid #A6F4C5;
}

/* Info */
.sev-info {
  background: #F0F9FF;
  color: #026AA2;
  border: 1px solid #B9E6FE;
}

/* Low, Core, Tool, Gray */
.sev-low, .sev-core, .sev-tool, .sev-gray {
  background: #F2F4F7;
  color: #344054;
  border: 1px solid #E4E7EC;
}
</style>

