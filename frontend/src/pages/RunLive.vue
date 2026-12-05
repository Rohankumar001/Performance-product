<script setup>
import { ref, onMounted, onUnmounted } from 'vue'
import { useRoute } from 'vue-router'
import { api } from '@/api'
import { addToast } from '@/store'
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
    addToast('warn', 'Run stopped', runName)
    await pollLiveStats()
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
  <div class="page-shell">
    <div class="page">
      <div class="page-head">
        <div>
          <div style="display: flex; align-items: center; gap: 10px;">
            <h1 class="mono">{{ runData.name }}</h1>
            <VerdictBadge :verdict="runData.status || 'Running'" />
          </div>
          <p class="meta-line">
            <span>{{ runData.title }}</span>
            <span class="mid">·</span>
            <span>Stage {{ runData.stage }} of {{ runData.total_stages }}</span>
            <span class="mid">·</span>
            <span>{{ runData.users }} users</span>
            <span class="mid">·</span>
            <span>Elapsed {{ runData.elapsed }}</span>
          </p>
        </div>
        <div class="head-actions">
          <RouterLink to="/runs" class="btn btn-secondary">All runs</RouterLink>
          <button v-if="runData.status === 'Running'" type="button" class="btn btn-danger" @click="handleStop">Stop run</button>
          <RouterLink to="/reports" class="btn btn-primary">View report</RouterLink>
        </div>
      </div>

      <!-- KPI Row -->
      <div class="kpis">
        <KpiTile title="p95 write latency" :value="runData.p95_write" subtitle="Target: ≤ 2.0 s" :status="parseFloat(runData.p95_write) > 2 ? 'warn' : 'normal'" />
        <KpiTile title="Throughput" :value="`${runData.rps} req/s`" subtitle="Sustained rate" />
        <KpiTile title="Error rate" :value="runData.error_pct" subtitle="Target: ≤ 1.0 %" :status="parseFloat(runData.error_pct) > 1 ? 'danger' : 'normal'" />
        <KpiTile title="InnoDB lock waits" :value="runData.lock_waits" subtitle="Row contention events" :status="runData.lock_waits > 20 ? 'warn' : 'normal'" />
      </div>

      <!-- Steps & Resource Saturation -->
      <div class="grid-main-side">
        <section class="card">
          <div class="card-head">
            <h2>Sampler breakdown</h2>
            <p>Latency percentiles and error counts per request step.</p>
          </div>
          <div v-if="runData.steps && runData.steps.length" style="overflow-x: auto;">
            <table class="table">
              <thead>
                <tr>
                  <th>Role &amp; step</th>
                  <th class="r">Users</th>
                  <th class="r">p50</th>
                  <th class="r">p95</th>
                  <th class="r">Errors</th>
                  <th class="r">SLA</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(s, i) in runData.steps" :key="i">
                  <td><strong>{{ s.role }}</strong> · {{ s.step }}</td>
                  <td class="num r">{{ s.users }}</td>
                  <td class="num r">{{ s.p50 }}</td>
                  <td class="num r"><strong>{{ s.p95 }}</strong></td>
                  <td class="num r">{{ s.errors }}</td>
                  <td class="r">
                    <span class="badge" :class="s.sla_passed ? 'badge-green' : 'badge-red'">
                      {{ s.sla_passed ? 'Pass' : 'Breached' }}
                    </span>
                  </td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="card-body" style="text-align: center; padding: 36px 20px;">
            <p class="muted">No step breakdown recorded for this run.</p>
          </div>
        </section>

        <section class="card">
          <div class="card-head">
            <h2>Resource saturation</h2>
          </div>
          <div class="card-body stack" style="gap: 14px;">
            <div>
              <div style="display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 6px;">
                <span>App server CPU</span>
                <span class="num muted">{{ runData.app_cpu }}%</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill" :class="runData.app_cpu > 80 ? 'red' : 'green'" :style="{ width: Math.min(100, runData.app_cpu) + '%' }"></div>
              </div>
            </div>

            <div>
              <div style="display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 6px;">
                <span>Database CPU</span>
                <span class="num muted">{{ runData.db_cpu }}%</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill" :style="{ width: Math.min(100, runData.db_cpu) + '%' }"></div>
              </div>
            </div>

            <div>
              <div style="display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 6px;">
                <span>Gunicorn worker wait</span>
                <span class="num muted">{{ runData.worker_wait_pct }}</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill amber" :style="{ width: Math.min(100, parseFloat(runData.worker_wait_pct) || 0) + '%' }"></div>
              </div>
            </div>

            <div>
              <div style="display: flex; justify-content: space-between; font-size: 13px; margin-bottom: 6px;">
                <span>Queue backlog</span>
                <span class="num muted">{{ runData.queue_backlog }}%</span>
              </div>
              <div class="progress-track">
                <div class="progress-fill" :style="{ width: Math.min(100, runData.queue_backlog) + '%' }"></div>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>
  </div>
</template>

