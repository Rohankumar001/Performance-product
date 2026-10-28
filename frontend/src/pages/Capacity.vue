<script setup>
import { ref } from 'vue'

const capacity = ref({
  named_users: 2000,
  peak_concurrent_users: 600,
  stage_safe_users: 450,
  stage_break_users: 780,
  first_failing_resource: 'MariaDB CPU fails first',
  plan: [
    { item: 'Application Web Servers', value: '3 × 16 vCPU / 32 GB, behind HAProxy load balancer', label: 'CALCULATED' },
    { item: 'Gunicorn Web Workers', value: '33 workers per server (2 × cores + 1)', label: 'CALCULATED' },
    { item: 'Background RQ Workers', value: 'Default: 6 · Short: 4 · Long: 2 per server', label: 'CALCULATED' },
    { item: 'MariaDB Primary Server', value: '1 × 16 vCPU / 64 GB RAM (Buffer pool: 42 GB)', label: 'CALCULATED' },
    { item: 'MariaDB Read Replica for Reports', value: 'Yes (read_from_replica=1; report load = 27% DB time)', label: 'CALCULATED' },
    { item: 'Redis Instances', value: 'Dedicated standalone instances for Redis Cache & Redis Queue', label: 'CALCULATED' },
  ],
})
</script>

<template>
  <div class="capacity-page">
    <div class="evidence-bar" style="justify-content: space-between;">
      <div style="display: flex; gap: 16px;">
        <div class="evidence-tag">
          <span class="tag-measured">MEASURED</span>
          <span class="tag-subtext">stage load run</span>
        </div>
        <div class="evidence-tag">
          <span class="tag-calculated">CALCULATED</span>
          <span class="tag-subtext">USL & resource model</span>
        </div>
      </div>
      <RouterLink to="/reports" class="btn-blue">View Readiness Report</RouterLink>
    </div>

    <!-- Measured vs Scaled Grid -->
    <div class="grid-3">
      <div class="ui-card">
        <div class="card-subtitle" style="text-transform: uppercase; font-weight: 700; color: #16a34a;">Safe Stage Capacity</div>
        <div style="font-size: 26px; font-weight: 700; color: #0f172a; margin: 4px 0;">{{ capacity.stage_safe_users }} <span style="font-size: 14px; font-weight: 500; color: #64748b;">users</span></div>
        <div class="card-subtitle">Zero errors · p95 &lt; 2.0 s <span class="tag-measured" style="margin-left: 4px;">MEASURED</span></div>
      </div>

      <div class="ui-card">
        <div class="card-subtitle" style="text-transform: uppercase; font-weight: 700; color: #dc2626;">Break Point</div>
        <div style="font-size: 26px; font-weight: 700; color: #0f172a; margin: 4px 0;">{{ capacity.stage_break_users }} <span style="font-size: 14px; font-weight: 500; color: #64748b;">users</span></div>
        <div class="card-subtitle">{{ capacity.first_failing_resource }} <span class="tag-measured" style="margin-left: 4px;">MEASURED</span></div>
      </div>

      <div class="ui-card">
        <div class="card-subtitle" style="text-transform: uppercase; font-weight: 700; color: #2563eb;">Production Sizing Target</div>
        <div style="font-size: 26px; font-weight: 700; color: #0f172a; margin: 4px 0;">{{ capacity.named_users.toLocaleString() }} <span style="font-size: 14px; font-weight: 500; color: #64748b;">named</span></div>
        <div class="card-subtitle">Sized for {{ capacity.peak_concurrent_users }} peak concurrent <span class="tag-calculated" style="margin-left: 4px;">CALCULATED</span></div>
      </div>
    </div>

    <!-- Hardware Plan Table -->
    <div class="ui-card">
      <div class="card-title-row">
        <div class="card-title">Production Hardware Plan (Evidence-Backed)</div>
        <div class="card-subtitle">Calculated using Universal Scalability Law (USL) & measured unit costs</div>
      </div>

      <table class="plan-table">
        <thead>
          <tr>
            <th style="width: 32%;">INFRASTRUCTURE COMPONENT</th>
            <th style="width: 54%;">RECOMMENDED SPECIFICATION</th>
            <th style="width: 14%; text-align: right;">EVIDENCE</th>
          </tr>
        </thead>
        <tbody>
          <tr v-for="p in capacity.plan" :key="p.item">
            <td style="font-weight: 600; color: #1e293b;">{{ p.item }}</td>
            <td style="color: #475569;">{{ p.value }}</td>
            <td style="text-align: right;"><span class="tag-calculated">{{ p.label }}</span></td>
          </tr>
        </tbody>
      </table>
    </div>
  </div>
</template>

<style scoped>
.capacity-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.plan-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

.plan-table th {
  padding: 8px 6px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.plan-table td {
  padding: 10px 6px;
  border-bottom: 1px solid #f8fafc;
}
</style>
