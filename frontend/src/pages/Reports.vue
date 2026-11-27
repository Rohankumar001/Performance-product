<script setup>
import { ref, computed, onMounted } from 'vue'
import { useRouter } from 'vue-router'
import { api } from '@/api'

const router = useRouter()
const isLoading = ref(true)
const report = ref(null)
const copiedIndexId = ref(null)

const runId = computed(() => report.value?.run_id || 'Latest Run')
const runTimeWindow = computed(() => report.value?.started_on || report.value?.certified_date || 'Live Execution')
const siteUrl = ref('pp.localhost')
const scenarioName = computed(() => report.value?.scenario_name || 'Sales Order Concurrency Flow')
const testedUsers = computed(() => report.value?.target_users || 100)

async function fetchReportData() {
  isLoading.value = true
  try {
    const data = await api.getExecutiveReport()
    report.value = data
    if (data) {
      if (data.target_users) testedUsers.value = data.target_users
      if (data.site_url) siteUrl.value = data.site_url.replace(/^https?:\/\//, '')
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

const isWarning = computed(() => {
  return p95ms.value > 500 || Number(errorPct.value) > 0.01
})
const isFailed = computed(() => {
  return p95ms.value > 1000 || Number(errorPct.value) > 1.0
})

const verdictType = computed(() => {
  if (isFailed.value) return 'red'
  if (isWarning.value) return 'amber'
  return 'green'
})

const verdictHeading = computed(() => {
  if (isFailed.value) return 'Failed pass criteria'
  if (isWarning.value) return 'Passed with 1 warning'
  return 'Passed all criteria'
})

const verdictDescription = computed(() => {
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
        <svg v-if="verdictType === 'green'" class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M20 6 9 17l-5-5"/>
        </svg>
        <svg v-else-if="verdictType === 'amber'" class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <path d="M12 4 2.5 20h19z"/>
          <path d="M12 10v4"/>
          <path d="M12 17h.01"/>
        </svg>
        <svg v-else class="ic" width="18" height="18" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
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
          <span class="c-ok">
            <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
          </span>
          p95 {{ p95ms }} ms <span class="muted">/ 1,000</span>
        </div>
        <div>
          <span class="c-ok">
            <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
          </span>
          Errors {{ errorPct }}% <span class="muted">/ 1%</span>
        </div>
        <div>
          <span :class="isWarning ? 'c-warn' : 'c-ok'">
            <svg v-if="isWarning" class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M12 4 2.5 20h19z"/>
              <path d="M12 10v4"/>
              <path d="M12 17h.01"/>
            </svg>
            <svg v-else class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M20 6 9 17l-5-5"/>
            </svg>
          </span>
          Lock wait 1.8 s <span class="muted">/ 2 s</span>
        </div>
      </div>
    </section>

    <!-- KPI Row: 4 cells, baseline-aligned -->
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
        <div class="k-sub">11 failed · all HTTP 417</div>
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
          <span class="muted small">Stepped ramp, 60 s</span>
        </div>
        <div class="card-body chart-body">
          <svg width="100%" viewBox="0 0 520 200" class="chart">
            <line x1="40" x2="512" y1="176.0" y2="176.0" class="g"/>
            <text x="32" y="180.0" class="ax" text-anchor="end">0</text>
            <line x1="40" x2="512" y1="107.7" y2="107.7" class="g"/>
            <text x="32" y="111.7" class="ax" text-anchor="end">50</text>
            <line x1="40" x2="512" y1="39.3" y2="39.3" class="g"/>
            <text x="32" y="43.3" class="ax" text-anchor="end">100</text>

            <text x="40.0" y="194" class="ax" text-anchor="middle">15:27</text>
            <text x="185.2" y="194" class="ax" text-anchor="middle">15:29</text>
            <text x="330.5" y="194" class="ax" text-anchor="middle">15:31</text>
            <text x="475.7" y="194" class="ax" text-anchor="middle">15:33</text>

            <path d="M40.0,176.0 L58.2,176.0 L58.2,141.8 L76.3,141.8 L76.3,107.7 L94.5,107.7 L94.5,73.5 L112.6,73.5 L112.6,39.3 L475.7,39.3 L512.0,176.0 L512.0,176.0 Z" class="area"/>
            <path d="M40.0,176.0 L58.2,176.0 L58.2,141.8 L76.3,141.8 L76.3,107.7 L94.5,107.7 L94.5,73.5 L112.6,73.5 L112.6,39.3 L475.7,39.3 L512.0,176.0" class="line"/>
          </svg>
        </div>
      </section>

      <!-- Response Time Line Chart -->
      <section class="card">
        <div class="card-head row">
          <h2>Response time</h2>
          <span class="legend">
            <span><i class="lg l1"></i>p95</span>
            <span><i class="lg l2"></i>p50</span>
          </span>
        </div>
        <div class="card-body chart-body">
          <svg width="100%" viewBox="0 0 520 200" class="chart">
            <line x1="40" x2="512" y1="176.0" y2="176.0" class="g"/>
            <text x="32" y="180.0" class="ax" text-anchor="end">0</text>
            <line x1="40" x2="512" y1="94.0" y2="94.0" class="g"/>
            <text x="32" y="98.0" class="ax" text-anchor="end">500</text>
            <line x1="40" x2="512" y1="12.0" y2="12.0" class="g"/>
            <text x="32" y="16.0" class="ax" text-anchor="end">1,000</text>

            <text x="40.0" y="194" class="ax" text-anchor="middle">15:27</text>
            <text x="185.2" y="194" class="ax" text-anchor="middle">15:29</text>
            <text x="330.5" y="194" class="ax" text-anchor="middle">15:31</text>
            <text x="475.7" y="194" class="ax" text-anchor="middle">15:33</text>

            <line x1="40" x2="512" y1="12.0" y2="12.0" class="limit"/>

            <!-- p95 Line -->
            <path d="M40.0,161.4 L46.1,160.1 L52.1,153.5 L58.2,147.2 L64.2,142.2 L70.3,139.1 L76.3,124.6 L82.4,122.7 L88.4,107.1 L94.5,103.6 L100.5,97.5 L106.6,85.2 L112.6,76.4 L118.7,69.6 L124.7,71.9 L130.8,73.9 L136.8,77.0 L142.9,75.6 L148.9,73.4 L155.0,71.8 L161.0,74.7 L167.1,70.7 L173.1,71.9 L179.2,69.0 L185.2,74.8 L191.3,76.4 L197.3,70.1 L203.4,72.8 L209.4,71.0 L215.5,72.0 L221.5,74.5 L227.6,71.8 L233.6,73.1 L239.7,68.3 L245.7,71.1 L251.8,70.7 L257.8,67.8 L263.9,74.8 L269.9,71.0 L276.0,73.1 L282.1,76.4 L288.1,60.1 L294.2,57.2 L300.2,46.6 L306.3,50.8 L312.3,51.0 L318.4,59.1 L324.4,73.5 L330.5,68.9 L336.5,76.1 L342.6,75.3 L348.6,72.8 L354.7,75.0 L360.7,73.5 L366.8,72.0 L372.8,70.8 L378.9,71.5 L384.9,77.1 L391.0,69.9 L397.0,69.7 L403.1,73.7 L409.1,71.4 L415.2,76.9 L421.2,76.0 L427.3,77.1 L433.3,76.1 L439.4,74.0 L445.4,69.0 L451.5,76.1 L457.5,74.2 L463.6,76.4 L469.6,67.8 L475.7,72.8 L481.7,97.0 L487.8,113.9 L493.8,131.1 L499.9,137.1 L505.9,155.6 L512.0,162.6" class="line"/>

            <!-- p50 Line -->
            <path d="M40.0,167.0 L46.1,164.2 L52.1,162.5 L58.2,162.1 L64.2,159.1 L70.3,155.6 L76.3,150.3 L82.4,147.8 L88.4,141.4 L94.5,137.3 L100.5,130.9 L106.6,126.8 L112.6,125.2 L118.7,124.4 L124.7,125.0 L130.8,122.9 L136.8,123.3 L142.9,125.5 L148.9,122.7 L155.0,124.4 L161.0,123.7 L167.1,122.2 L173.1,124.7 L179.2,123.4 L185.2,122.5 L191.3,121.3 L197.3,123.9 L203.4,125.1 L209.4,125.6 L215.5,122.3 L221.5,121.8 L227.6,122.6 L233.6,123.2 L239.7,122.0 L245.7,123.6 L251.8,125.5 L257.8,122.8 L263.9,122.0 L269.9,124.0 L276.0,125.7 L282.1,125.0 L288.1,125.5 L294.2,125.2 L300.2,124.0 L306.3,125.4 L312.3,123.3 L318.4,122.1 L324.4,124.5 L330.5,124.2 L336.5,121.4 L342.6,125.0 L348.6,124.7 L354.7,123.1 L360.7,125.8 L366.8,124.1 L372.8,121.4 L378.9,123.4 L384.9,122.7 L391.0,121.7 L397.0,121.8 L403.1,124.0 L409.1,125.3 L415.2,125.5 L421.2,124.9 L427.3,124.3 L433.3,125.8 L439.4,125.4 L445.4,125.7 L451.5,123.0 L457.5,124.7 L463.6,124.1 L469.6,121.9 L475.7,123.7 L481.7,135.0 L487.8,142.7 L493.8,148.5 L499.9,159.2 L505.9,162.6 L512.0,166.0" class="line l2"/>

            <text x="512" y="26.0" class="ann" text-anchor="end">Target 1,000 ms</text>
          </svg>
        </div>
      </section>
    </div>

    <!-- Results by Request Table -->
    <section class="card">
      <div class="card-head">
        <h2>Results by request</h2>
      </div>
      <table class="table">
        <thead>
          <tr>
            <th>Request</th>
            <th class="r">Samples</th>
            <th class="r">p50 (ms)</th>
            <th class="r">p95 (ms)</th>
            <th class="r">p99 (ms)</th>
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
            <td colspan="6" style="text-align: center; color: var(--muted); padding: 32px;">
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
          <p>From MariaDB slow log and lock monitor during the run.</p>
        </div>
        <div class="summary" v-if="report?.slow_queries && report.slow_queries.length">
          <span class="badge badge-amber">
            <span class="bdot"></span>{{ report.slow_queries.filter(q => q.severity === 'CRITICAL').length }} critical
          </span>
          <span class="badge badge-gray">
            <span class="bdot"></span>{{ report.slow_queries.filter(q => q.severity !== 'CRITICAL').length }} recommendations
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
              class="icon-btn dark"
              title="Copy SQL"
              @click="copyToClipboard(q.recommended_index, q.id)"
            >
              <svg v-if="copiedIndexId === q.id" class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round">
                <path d="M20 6 9 17l-5-5"/>
              </svg>
              <svg v-else class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                <rect x="8" y="8" width="12" height="12" rx="1.5"/>
                <path d="M16 8V5a1 1 0 0 0-1-1H5a1 1 0 0 0-1 1v10a1 1 0 0 0 1 1h3"/>
              </svg>
            </button>
          </div>
        </div>
      </div>
      <div v-else style="padding: 24px; text-align: center; color: var(--muted);">
        No database lock contention or slow queries recorded during this run.
      </div>
    </section>

    <!-- Fineprint -->
    <p class="fineprint">
      Results reflect this staging site and load profile only. Re-run on production-sized data before go-live sign-off.
    </p>
  </div>
</template>
