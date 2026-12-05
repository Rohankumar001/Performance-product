<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'
import { addToast } from '@/store'

const router = useRouter()
const isLoading = ref(true)
const report = ref(null)
const copiedIndexId = ref(null)

const runId = computed(() => report.value?.run_id || 'Latest Run')
const runTimeWindow = computed(() => report.value?.started_on || report.value?.certified_date || 'Live Execution')
const siteUrl = ref('pp.localhost')
const scenarioName = computed(() => report.value?.scenario_name || 'Sales Order Concurrency Flow')
const hasMeasuredRun = computed(() => {
  if (!report.value) return false
  if (typeof report.value.has_measured_run === 'boolean') return report.value.has_measured_run
  return (report.value.total_requests || 0) > 0
})
const testedUsers = computed(() => {
  if (!hasMeasuredRun.value && !report.value?.target_users) return 0
  return report.value?.target_users || 0
})

async function fetchReportData() {
  isLoading.value = true
  try {
    const data = await api.getExecutiveReport()
    report.value = data
    if (data && data.site_url) {
      siteUrl.value = data.site_url.replace(/^https?:\/\//, '')
    }
  } catch (err) {
    console.error('Failed to load report data:', err)
  } finally {
    isLoading.value = false
  }
}

function handleDownloadPDF() {
  const url = api.downloadExecutivePdfUrl()
  window.open(url, '_blank')
}

function runAgain() {
  router.push('/load-test')
}

function copyToClipboard(text, id) {
  navigator.clipboard.writeText(text)
  copiedIndexId.value = id
  addToast('ok', 'Index SQL copied', 'Paste into bench mariadb console when ready.')
  setTimeout(() => {
    copiedIndexId.value = null
  }, 2500)
}

// Measured values
const p95ms = computed(() => report.value?.p95_ms ? Math.round(report.value.p95_ms) : 0)
const p50ms = computed(() => report.value?.p50_ms ? Math.round(report.value.p50_ms) : 0)
const p99ms = computed(() => report.value?.p99_ms ? Math.round(report.value.p99_ms) : 0)
const throughput = computed(() => report.value?.throughput_rps ? report.value.throughput_rps.toFixed(1) : '0.0')
const errorPct = computed(() => report.value?.error_pct !== undefined ? report.value.error_pct.toFixed(2) : '0.00')
const totalRequests = computed(() => (report.value?.total_requests || 0).toLocaleString())
const salesOrdersCreated = computed(() => {
  if (report.value?.aggregate_report) {
    const so = report.value.aggregate_report.find(r => r.label && r.label.toLowerCase().includes('create'))
    if (so) return (so.samples || 0).toLocaleString()
  }
  return (report.value?.total_requests || 0).toLocaleString()
})
const salesOrdersSubmitted = computed(() => {
  if (report.value?.aggregate_report) {
    const so = report.value.aggregate_report.find(r => r.label && r.label.toLowerCase().includes('verify'))
    if (so) return (so.samples || 0).toLocaleString()
  }
  return (report.value?.total_requests || 0).toLocaleString()
})

const errorCount = computed(() => report.value?.error_count ?? 0)
const errorStatusSummary = computed(() => report.value?.error_status_summary || `${errorCount.value} failed requests`)
const lockWaitSec = computed(() => Number(report.value?.lock_wait_sec ?? 0))
const runProfileLabel = computed(() => {
  const cfg = report.value?.run_config || {}
  const profile = cfg.concurrency_profile || 'Measured'
  const ramp = cfg.ramp_up_sec ?? 0
  return `${profile} ramp, ${ramp} s`
})

const timeSeries = computed(() => report.value?.time_series || [])

const activeUsersChart = computed(() => {
  const series = timeSeries.value
  const peak = Math.max(1, testedUsers.value || 1)
  if (!series.length) return null
  const x0 = 40, x1 = 512, yBot = 176, yTop = 39.3
  const maxIdx = Math.max(1, series.length - 1)
  const pts = series.map((pt, i) => {
    const x = series.length === 1 ? x1 : x0 + (i / maxIdx) * (x1 - x0)
    const y = yBot - (Math.min(peak, pt.active_vus || 0) / peak) * (yBot - yTop)
    return [x, y, pt.label || `${pt.t_sec}s`]
  })
  const linePath = `M${pts.map(([x, y]) => `${x.toFixed(1)},${y.toFixed(1)}`).join(' L')}`
  const areaPath = `${linePath} L${pts[pts.length - 1][0].toFixed(1)},${yBot} L${pts[0][0].toFixed(1)},${yBot} Z`
  return {
    linePath,
    areaPath,
    midUsers: Math.round(peak / 2),
    peakUsers: peak,
    xLabels: [
      { x: pts[0][0].toFixed(1), label: pts[0][2] },
      { x: pts[Math.floor(pts.length / 2)][0].toFixed(1), label: pts[Math.floor(pts.length / 2)][2] },
      { x: pts[pts.length - 1][0].toFixed(1), label: pts[pts.length - 1][2] },
    ],
  }
})

const latencyChart = computed(() => {
  const series = timeSeries.value
  if (!series.length) return null
  const maxMs = Math.max(1000, ...series.map(pt => pt.p95_ms || 0))
  const ceilMs = Math.ceil(maxMs / 100) * 100
  const x0 = 40, x1 = 512, yBot = 176, yTop = 12
  const maxIdx = Math.max(1, series.length - 1)
  const xFor = (i) => (series.length === 1 ? x1 : x0 + (i / maxIdx) * (x1 - x0))
  const yFor = (ms) => yBot - (Math.min(ceilMs, ms || 0) / ceilMs) * (yBot - yTop)
  const p95Path = `M${series.map((pt, i) => `${xFor(i).toFixed(1)},${yFor(pt.p95_ms).toFixed(1)}`).join(' L')}`
  const p50Path = `M${series.map((pt, i) => `${xFor(i).toFixed(1)},${yFor(pt.p50_ms).toFixed(1)}`).join(' L')}`
  const targetY = yFor(1000).toFixed(1)
  return {
    p95Path,
    p50Path,
    midMs: Math.round(ceilMs / 2).toLocaleString(),
    ceilMs: ceilMs.toLocaleString(),
    targetY,
    xLabels: [
      { x: xFor(0).toFixed(1), label: series[0].label || `${series[0].t_sec}s` },
      { x: xFor(Math.floor(series.length / 2)).toFixed(1), label: series[Math.floor(series.length / 2)].label || '' },
      { x: xFor(series.length - 1).toFixed(1), label: series[series.length - 1].label || '' },
    ],
  }
})

const p95Ok = computed(() => hasMeasuredRun.value && p95ms.value <= 1000)
const errorOk = computed(() => hasMeasuredRun.value && Number(errorPct.value) <= 1.0)
const lockOk = computed(() => hasMeasuredRun.value && lockWaitSec.value <= 2.0)

const isWarning = computed(() => {
  if (!hasMeasuredRun.value) return true
  return p95ms.value > 500 || Number(errorPct.value) > 0.01
})
const isFailed = computed(() => {
  if (!hasMeasuredRun.value) return false
  return p95ms.value > 1000 || Number(errorPct.value) > 1.0 || lockWaitSec.value > 2.0
})

const verdictType = computed(() => {
  if (!hasMeasuredRun.value) return 'amber'
  if (isFailed.value) return 'red'
  if (isWarning.value) return 'amber'
  return 'green'
})

const verdictHeading = computed(() => {
  if (isLoading.value) return 'Loading go-live report...'
  if (!hasMeasuredRun.value) return 'No load test run recorded yet'
  if (isFailed.value) return 'Failed pass criteria'
  if (isWarning.value) return 'Passed with 1 warning'
  return 'Passed all criteria'
})

const verdictDescription = computed(() => {
  if (isLoading.value) return 'Fetching measured telemetry and audit metrics...'
  if (!hasMeasuredRun.value) return 'Run a load test in Step 3 to measure latency, throughput, and pass criteria before go-live sign-off.'
  if (isFailed.value) return 'One or more pass criteria were breached during the concurrency run. Review errors and latency below.'
  if (isWarning.value) return `Pass criteria evaluated at ${testedUsers.value} concurrent users. One or more thresholds reached caution level.`
  return `All pass criteria were met at ${testedUsers.value} concurrent users with zero critical database lock waits.`
})

const requestRows = computed(() => {
  if (report.value?.aggregate_report && report.value.aggregate_report.length) {
    return report.value.aggregate_report.map(r => ({
      method: r.method || (r.label && r.label.toUpperCase().includes('GET') ? 'GET' : 'POST'),
      name: r.label,
      samples: Number(r.samples).toLocaleString(),
      p50: Math.round(r.median_ms || r.average_ms || 0),
      p95: Math.round(r.p95_ms || 0),
      p99: Math.round(r.p99_ms || 0),
      errors: Math.round((r.samples || 0) * ((r.error_pct || 0) / 100.0)),
      isNearLimit: (r.p95_ms || 0) > 800
    }))
  }
  return []
})

onMounted(() => {
  fetchReportData()
})
</script>

<template>
  <div class="page">
    <!-- Page Header -->
    <div class="page-head">
      <div>
        <h1>Go-live report</h1>
        <p class="meta-line">
          <span>Run #{{ runId }}</span>
          <span class="mid">·</span>
          <span>{{ runTimeWindow }}</span>
          <span class="mid">·</span>
          <span class="mono">{{ siteUrl }}</span>
          <span class="mid">·</span>
          <span>{{ scenarioName }}</span>
          <span class="mid">·</span>
          <span>{{ testedUsers }} users</span>
        </p>
      </div>
      <div class="head-actions">
        <RouterLink to="/runs" class="btn btn-secondary">All runs</RouterLink>
        <button type="button" class="btn btn-secondary" @click="runAgain">
          <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M20 12a8 8 0 1 1-2.34-5.66"/>
            <path d="M20 4v5h-5"/>
          </svg>
          Run again
        </button>
        <button type="button" class="btn btn-primary" @click="handleDownloadPDF">
          <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
            <path d="M12 4v11"/>
            <path d="m7 10 5 5 5-5"/>
            <path d="M5 20h14"/>
          </svg>
          Export PDF
        </button>
      </div>
    </div>

    <!-- Verdict Strip -->
    <section class="verdict" :class="verdictType">
      <div class="v-icon">
        <svg v-if="verdictType === 'green'" class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 6 9 17l-5-5"/>
        </svg>
        <svg v-else-if="verdictType === 'amber'" class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 4 2.5 20h19z"/>
          <path d="M12 10v4"/>
          <path d="M12 17h.01"/>
        </svg>
        <svg v-else class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <circle cx="12" cy="12" r="10"/>
          <path d="m15 9-6 6M9 9l6 6"/>
        </svg>
      </div>
      <div class="v-text">
        <h2>{{ verdictHeading }}</h2>
        <p>{{ verdictDescription }}</p>
      </div>
      <div class="criteria">
        <div>
          <span class="criteria-label">
            <span :class="!hasMeasuredRun ? 'c-warn' : (p95Ok ? 'c-ok' : 'c-fail')">
              <svg v-if="p95Ok" class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6 9 17l-5-5"/>
              </svg>
              <svg v-else class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 4 2.5 20h19z"/>
                <path d="M12 10v4"/>
                <path d="M12 17h.01"/>
              </svg>
            </span>
            p95 response
          </span>
          <span>{{ p95ms }} ms <span class="muted">/ 1,000 ms</span></span>
        </div>
        <div>
          <span class="criteria-label">
            <span :class="!hasMeasuredRun ? 'c-warn' : (errorOk ? 'c-ok' : 'c-fail')">
              <svg v-if="errorOk" class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6 9 17l-5-5"/>
              </svg>
              <svg v-else class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 4 2.5 20h19z"/>
                <path d="M12 10v4"/>
                <path d="M12 17h.01"/>
              </svg>
            </span>
            Error rate
          </span>
          <span>{{ errorPct }}% <span class="muted">/ 1%</span></span>
        </div>
        <div>
          <span class="criteria-label">
            <span :class="!hasMeasuredRun ? 'c-warn' : (lockOk ? 'c-ok' : 'c-fail')">
              <svg v-if="lockOk" class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6 9 17l-5-5"/>
              </svg>
              <svg v-else class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M12 4 2.5 20h19z"/>
                <path d="M12 10v4"/>
                <path d="M12 17h.01"/>
              </svg>
            </span>
            Lock wait
          </span>
          <span>{{ lockWaitSec }} s <span class="muted">/ 2 s</span></span>
        </div>
      </div>
    </section>

    <!-- KPI Row: 4 equal cards -->
    <div class="kpis">
      <div class="kpi">
        <div class="k-label">p95 response time</div>
        <div class="k-val">{{ p95ms }}<span>ms</span></div>
        <div class="k-sub">p50 {{ p50ms }} ms · p99 {{ p99ms }} ms</div>
      </div>

      <div class="kpi">
        <div class="k-label">Throughput</div>
        <div class="k-val">{{ throughput }}<span>req/s</span></div>
        <div class="k-sub">{{ totalRequests }} requests in total</div>
      </div>

      <div class="kpi">
        <div class="k-label">Error rate</div>
        <div class="k-val">{{ errorPct }}<span>%</span></div>
        <div class="k-sub">{{ errorStatusSummary }}</div>
      </div>

      <div class="kpi">
        <div class="k-label">Sales Orders created</div>
        <div class="k-val">{{ salesOrdersCreated }}</div>
        <div class="k-sub">{{ salesOrdersSubmitted }} submitted</div>
      </div>
    </div>

    <!-- Dual Charts Side by Side -->
    <div class="two">
      <!-- Active Users Area Chart -->
      <section class="card">
        <div class="card-head row">
          <h2>Active users</h2>
          <span class="muted small">{{ runProfileLabel }}</span>
        </div>
        <div class="card-body chart-body">
          <svg v-if="activeUsersChart" width="100%" viewBox="0 0 520 200" class="chart">
            <line x1="40" x2="512" y1="176.0" y2="176.0" class="g"/>
            <text x="32" y="180.0" class="ax" text-anchor="end">0</text>
            <line x1="40" x2="512" y1="107.7" y2="107.7" class="g"/>
            <text x="32" y="111.7" class="ax" text-anchor="end">{{ activeUsersChart.midUsers }}</text>
            <line x1="40" x2="512" y1="39.3" y2="39.3" class="g"/>
            <text x="32" y="43.3" class="ax" text-anchor="end">{{ activeUsersChart.peakUsers }}</text>

            <text
              v-for="(xl, idx) in activeUsersChart.xLabels"
              :key="idx"
              :x="xl.x"
              y="194"
              class="ax"
              text-anchor="middle"
            >{{ xl.label }}</text>

            <path :d="activeUsersChart.areaPath" class="area"/>
            <path :d="activeUsersChart.linePath" class="line"/>
          </svg>
          <div v-else style="padding: 48px 16px; text-align: center;" class="muted small">
            Run a load test to record active user time-series telemetry.
          </div>
        </div>
      </section>

      <!-- Response Time Line Chart -->
      <section class="card">
        <div class="card-head row">
          <h2>Response time (ms)</h2>
          <span class="legend">
            <span><i class="lg l1"></i>p95</span>
            <span><i class="lg l2"></i>p50</span>
          </span>
        </div>
        <div class="card-body chart-body">
          <svg v-if="latencyChart" width="100%" viewBox="0 0 520 200" class="chart">
            <line x1="40" x2="512" y1="176.0" y2="176.0" class="g"/>
            <text x="32" y="180.0" class="ax" text-anchor="end">0</text>
            <line x1="40" x2="512" y1="94.0" y2="94.0" class="g"/>
            <text x="32" y="98.0" class="ax" text-anchor="end">{{ latencyChart.midMs }}</text>
            <line x1="40" x2="512" y1="12.0" y2="12.0" class="g"/>
            <text x="32" y="16.0" class="ax" text-anchor="end">{{ latencyChart.ceilMs }}</text>

            <text
              v-for="(xl, idx) in latencyChart.xLabels"
              :key="idx"
              :x="xl.x"
              y="194"
              class="ax"
              text-anchor="middle"
            >{{ xl.label }}</text>

            <line x1="40" x2="512" :y1="latencyChart.targetY" :y2="latencyChart.targetY" class="limit"/>

            <path :d="latencyChart.p95Path" class="line"/>
            <path :d="latencyChart.p50Path" class="line l2"/>

            <text x="512" :y="Number(latencyChart.targetY) + 14" class="ann" text-anchor="end">Target 1,000 ms</text>
          </svg>
          <div v-else style="padding: 48px 16px; text-align: center;" class="muted small">
            Run a load test to record p50/p95 response time curves.
          </div>
        </div>
      </section>
    </div>

    <!-- Results by Request Table -->
    <section class="card">
      <div class="card-head">
        <h2>Results by request</h2>
        <p>Times are in milliseconds.</p>
      </div>
      <table class="table">
        <thead>
          <tr>
            <th>Request</th>
            <th class="r">Samples</th>
            <th class="r">p50</th>
            <th class="r">p95</th>
            <th class="r">p99</th>
            <th class="r">Errors</th>
          </tr>
        </thead>
        <tbody v-if="requestRows.length">
          <tr v-for="row in requestRows" :key="row.name">
            <td>
              <span class="method" :class="row.method === 'POST' ? 'm-post' : 'm-get'">
                {{ row.method }}
              </span>
              {{ row.name }}
            </td>
            <td class="num r">{{ row.samples }}</td>
            <td class="num r">{{ row.p50 }}</td>
            <td class="num r" :class="{ 'amber-t': row.isNearLimit }">{{ row.p95 }}</td>
            <td class="num r">{{ row.p99 }}</td>
            <td class="num r">{{ row.errors }}</td>
          </tr>
        </tbody>
        <tbody v-else>
          <tr>
            <td colspan="6" style="text-align: center; color: var(--text-3); padding: 32px;">
              No request samples recorded for this run.
            </td>
          </tr>
        </tbody>
      </table>
    </section>

    <!-- Database Findings Card -->
    <section class="card">
      <div class="card-head row">
        <div>
          <h2>Database findings</h2>
          <p>From the MariaDB slow log and lock monitor during the run.</p>
        </div>
        <div class="summary" v-if="report?.slow_queries && report.slow_queries.length">
          <span v-if="report.slow_queries.filter(q => q.severity === 'CRITICAL').length" class="badge badge-amber">
            {{ report.slow_queries.filter(q => q.severity === 'CRITICAL').length }} critical
          </span>
          <span class="badge badge-gray">
            {{ report.slow_queries.filter(q => q.severity !== 'CRITICAL').length }} recommendation{{ report.slow_queries.filter(q => q.severity !== 'CRITICAL').length === 1 ? '' : 's' }}
          </span>
        </div>
      </div>

      <div v-if="report?.slow_queries && report.slow_queries.length">
        <div v-for="q in report.slow_queries" :key="q.id" class="finding">
          <div class="f-head">
            <span class="f-icon" :class="q.severity === 'CRITICAL' ? 'amber' : 'gray'">
              <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                <path v-if="q.severity === 'CRITICAL'" d="M12 4 2.5 20h19zM12 10v4M12 17h.01"/>
                <circle v-else cx="12" cy="12" r="9"/>
              </svg>
            </span>
            <div class="f-title">
              <h3>{{ q.title }}</h3>
              <p>{{ q.root_cause }} · {{ q.concurrency_impact }}</p>
            </div>
          </div>
          <div class="f-body">
            <div class="f-col">
              <div class="f-label">Recommended Optimization</div>
              <p>{{ q.estimated_speedup }} with recommended index.</p>
            </div>
            <div class="f-col">
              <div class="f-label">Observed Execution Duration</div>
              <p>{{ q.duration_ms }} ms ({{ q.severity }})</p>
            </div>
          </div>
          <div v-if="q.recommended_index" class="code">
            <span>{{ q.recommended_index }}</span>
            <button
              type="button"
              class="copy-btn"
              title="Copy SQL"
              @click="copyToClipboard(q.recommended_index, q.id)"
            >
              {{ copiedIndexId === q.id ? 'Copied' : 'Copy' }}
            </button>
          </div>
        </div>
      </div>
      <div v-else style="padding: 24px; text-align: center; color: var(--text-3);">
        No database lock contention or slow queries recorded during this run.
      </div>
    </section>

    <!-- Fineprint -->
    <p class="fineprint">
      Results reflect this test site and load profile only. Re-run on production-sized data before go-live sign-off.
    </p>
  </div>
</template>
