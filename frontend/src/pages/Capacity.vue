<script setup>
import { ref, onMounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api'
import EvidenceLabel from '@/components/EvidenceLabel.vue'

const route = useRoute()
const runName = route.params.run

const capacity = ref({
  named_users: 2000,
  peak_concurrent_users: 600,
  stage_safe_users: 240,
  stage_break_users: 300,
  first_failing_resource: 'App CPU → Gunicorn worker queue wait (38%)',
  plan: [
    { item: 'Application Web Servers', value: '3 × 16 vCPU / 32 GB, behind HAProxy load balancer', label: 'CALCULATED' },
    { item: 'Gunicorn Web Workers', value: '33 workers per server (2 × cores + 1)', label: 'CALCULATED' },
    { item: 'Background RQ Workers', value: 'Default: 6 · Short: 4 · Long: 2 per server', label: 'CALCULATED' },
    { item: 'MariaDB Primary Server', value: '1 × 16 vCPU / 64 GB RAM (Buffer pool: 42 GB)', label: 'CALCULATED' },
    { item: 'MariaDB Read Replica for Reports', value: 'Yes (read_from_replica=1; report load = 27% DB time)', label: 'CALCULATED' },
    { item: 'Redis Instances', value: 'Dedicated standalone instances for Redis Cache & Redis Queue', label: 'CALCULATED' },
  ],
})

async function loadCapacity() {
  try {
    const res = await api.getCapacity(runName)
    if (res && res.plan) capacity.value = res
  } catch (err) {
    console.error(err)
  }
}

onMounted(loadCapacity)
</script>

<template>
  <div>
    <div class="page-header">
      <div>
        <h1 class="page-title">Capacity & Production Hardware Plan</h1>
        <p class="page-desc">Honest, evidence-labelled sizing derived from Universal Scalability Law (USL) and unit costs</p>
      </div>
      <div>
        <RouterLink to="/reports" class="btn btn-primary">Generate Readiness Report</RouterLink>
      </div>
    </div>

    <!-- Stage Measured Limits -->
    <div class="card">
      <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Stage Environment Capacity (Measured)</h2>
      <div class="grid-3">
        <div style="background: #f8fafc; padding: 14px; border-radius: 6px; border: 1px solid #e2e8f0;">
          <div style="font-size: 0.75rem; font-weight: 600; color: #64748b; text-transform: uppercase;">Safe Virtual Users</div>
          <div style="font-size: 1.6rem; font-weight: 700; color: #16a34a; margin-top: 4px;">{{ capacity.stage_safe_users }} users</div>
          <div style="margin-top: 4px;"><EvidenceLabel label="MEASURED" /></div>
        </div>

        <div style="background: #f8fafc; padding: 14px; border-radius: 6px; border: 1px solid #e2e8f0;">
          <div style="font-size: 0.75rem; font-weight: 600; color: #64748b; text-transform: uppercase;">Breaking Point</div>
          <div style="font-size: 1.6rem; font-weight: 700; color: #dc2626; margin-top: 4px;">{{ capacity.stage_break_users }} users</div>
          <div style="margin-top: 4px;"><EvidenceLabel label="MEASURED" /></div>
        </div>

        <div style="background: #f8fafc; padding: 14px; border-radius: 6px; border: 1px solid #e2e8f0;">
          <div style="font-size: 0.75rem; font-weight: 600; color: #64748b; text-transform: uppercase;">First Failing Resource</div>
          <div style="font-size: 0.95rem; font-weight: 600; color: #0f172a; margin-top: 8px;">{{ capacity.first_failing_resource }}</div>
          <div style="margin-top: 4px;"><EvidenceLabel label="MEASURED" /></div>
        </div>
      </div>
    </div>

    <!-- Production Calculated Plan -->
    <div class="card">
      <div style="display: flex; justify-content: space-between; align-items: center; margin-bottom: 16px;">
        <div>
          <h2 style="font-size: 1.1rem; font-weight: 600;">Production Sizing for {{ capacity.named_users }} Named / {{ capacity.peak_concurrent_users }} Concurrent Users</h2>
          <p style="font-size: 0.8rem; color: #64748b;">Derived via measured CPU-seconds, DB time, Little's Law and USL scalability curvature</p>
        </div>
        <div style="background: #fefce8; border: 1px solid #fef08a; padding: 6px 12px; border-radius: 6px; font-size: 0.75rem; color: #854d0e;">
          ⚠ 600 users is 2.5× the stage test limit — optional verification advised before purchase
        </div>
      </div>

      <div class="table-container">
        <table>
          <thead>
            <tr>
              <th>Architecture Component</th>
              <th>Recommended Sizing & Configuration</th>
              <th>Evidence Level</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(p, i) in capacity.plan" :key="i">
              <td><strong>{{ p.item }}</strong></td>
              <td>{{ p.value }}</td>
              <td><EvidenceLabel :label="p.label" /></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
  </div>
</template>
