<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api'
import KpiTile from '@/components/KpiTile.vue'
import VerdictBadge from '@/components/VerdictBadge.vue'

const route = useRoute()
const runName = route.params.name

const runData = ref({
  name: runName,
  title: 'Active Load Test Run',
  status: 'Initializing',
  stage: 1,
  total_stages: 1,
  users: 0,
  elapsed: '00:00',
  p95_write: '0.00 s',
  rps: 0,
  error_pct: '0.0 %',
  worker_wait_pct: '0.0 %',
  lock_waits: 0,
  app_cpu: 0,
  db_cpu: 0,
  workers_util: 0,
  queue_backlog: 0,
  steps: [],
})

let timer = null

async function pollLiveStats() {
  try {
    const stats = await api.getLiveStats(runName)
    if (stats) {
      Object.assign(runData.value, stats)
    }
  } catch (e) {
    // console.log(e)
  }
}

async function handleStop() {
  if (confirm('Are you sure you want to stop this load test run immediately?')) {
    await api.stopRun(runName)
    alert('Run stopped.')
  }
}

onMounted(() => {
  pollLiveStats()
  timer = setInterval(pollLiveStats, 5000)
})

onUnmounted(() => {
  if (timer) clearInterval(timer)
})
</script>

<template>
  <div>
    <!-- Run Live Header -->
    <div class="page-header">
      <div>
        <div style="display: flex; align-items: center; gap: 8px;">
          <h1 class="page-title">{{ runData.name }}</h1>
          <span style="display: inline-flex; align-items: center; gap: 4px; background: #fee2e2; color: #dc2626; font-size: 0.75rem; font-weight: 700; padding: 2px 8px; border-radius: 9999px;">
            ● LIVE
          </span>
        </div>
        <p class="page-desc">Stage {{ runData.stage }} of {{ runData.total_stages }} · {{ runData.users }} Virtual Users · Elapsed: {{ runData.elapsed }}</p>
      </div>
      <div style="display: flex; gap: 8px;">
        <button class="btn btn-danger" @click="handleStop">Stop Run</button>
        <RouterLink to="/reports" class="btn btn-secondary">View Report</RouterLink>
      </div>
    </div>

    <!-- Live KPI Row -->
    <div class="grid-4" style="grid-template-columns: repeat(5, 1fr); margin-bottom: 24px;">
      <KpiTile title="p95 Write Latency" :value="runData.p95_write" subtitle="Target: ≤ 2.0 s" :status="parseFloat(runData.p95_write) > 2 ? 'warn' : 'normal'" />
      <KpiTile title="Throughput" :value="`${runData.rps} req/s`" subtitle="Sustained rate" />
      <KpiTile title="Error Rate" :value="runData.error_pct" subtitle="Target: ≤ 1.0 %" :status="parseFloat(runData.error_pct) > 1 ? 'danger' : 'normal'" />
      <KpiTile title="Worker Wait %" :value="runData.worker_wait_pct" subtitle="Time queued in nginx" :status="parseFloat(runData.worker_wait_pct) > 30 ? 'warn' : 'normal'" />
      <KpiTile title="Lock Waits" :value="runData.lock_waits" subtitle="InnoDB row contention" :status="runData.lock_waits > 20 ? 'warn' : 'normal'" />
    </div>

    <!-- Live Resource Saturation & Steps Table -->
    <div class="grid-3" style="grid-template-columns: 2fr 1fr; margin-bottom: 24px;">
      <div class="card">
        <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Active Step Concurrency & SLA Breakdown</h2>
        <div class="table-container">
          <table>
            <thead>
              <tr>
                <th>Role & Action</th>
                <th>Users</th>
                <th>p50</th>
                <th>p95</th>
                <th>Errors</th>
                <th>SLA (p95)</th>
              </tr>
            </thead>
            <tbody>
              <tr v-for="(s, i) in runData.steps" :key="i">
                <td><strong>{{ s.role }}</strong> · {{ s.step }}</td>
                <td>{{ s.users }}</td>
                <td>{{ s.p50 }}</td>
                <td><strong>{{ s.p95 }}</strong></td>
                <td>{{ s.errors }}</td>
                <td>
                  <span :style="{ color: s.sla_passed ? '#16a34a' : '#dc2626', fontWeight: 600 }">
                    {{ s.sla_passed ? '✔ Pass' : '✖ Breached' }}
                  </span>
                </td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <!-- Resource Saturation -->
      <div class="card">
        <h2 style="font-size: 1.1rem; font-weight: 600; margin-bottom: 16px;">Resource Saturation</h2>
        <div style="margin-bottom: 12px;">
          <div style="display: flex; justify-content: space-between; font-size: 0.8rem; font-weight: 600; margin-bottom: 4px;">
            <span>App Server CPU</span>
            <span>{{ runData.app_cpu }} %</span>
          </div>
          <div style="background: #e2e8f0; border-radius: 4px; height: 8px; overflow: hidden;">
            <div :style="{ width: runData.app_cpu + '%', background: runData.app_cpu > 80 ? '#ef4444' : '#10b981', height: '100%' }"></div>
          </div>
        </div>

        <div style="margin-bottom: 12px;">
          <div style="display: flex; justify-content: space-between; font-size: 0.8rem; font-weight: 600; margin-bottom: 4px;">
            <span>Database CPU</span>
            <span>{{ runData.db_cpu }} %</span>
          </div>
          <div style="background: #e2e8f0; border-radius: 4px; height: 8px; overflow: hidden;">
            <div :style="{ width: runData.db_cpu + '%', background: '#3b82f6', height: '100%' }"></div>
          </div>
        </div>

        <div style="margin-bottom: 12px;">
          <div style="display: flex; justify-content: space-between; font-size: 0.8rem; font-weight: 600; margin-bottom: 4px;">
            <span>Gunicorn Workers Saturation</span>
            <span>{{ runData.workers_util }} %</span>
          </div>
          <div style="background: #e2e8f0; border-radius: 4px; height: 8px; overflow: hidden;">
            <div :style="{ width: runData.workers_util + '%', background: '#f59e0b', height: '100%' }"></div>
          </div>
        </div>

        <div>
          <div style="display: flex; justify-content: space-between; font-size: 0.8rem; font-weight: 600; margin-bottom: 4px;">
            <span>Background Queue Backlog</span>
            <span>{{ runData.queue_backlog }} %</span>
          </div>
          <div style="background: #e2e8f0; border-radius: 4px; height: 8px; overflow: hidden;">
            <div :style="{ width: runData.queue_backlog + '%', background: '#64748b', height: '100%' }"></div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

