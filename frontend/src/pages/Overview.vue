<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'

const loading = ref(false)

const overviewData = ref({
  safeUsers: 450,
  breakpointUsers: 780,
  breakpointReason: 'MariaDB CPU fails first',
  productionTarget: 2000,
  p95Current: 0.64,
  p95Before: 1.90,
  errorCurrent: 0.2,
  errorBefore: 6.1,
  findingsCount: 23,
  criticalCount: 5,
  highCount: 9,
  fixesVerified: 7,
  fixesTotal: 12,
  notFaster: 3,
  awaitingReview: 2,
  appHealth: [
    { name: 'erpnext', score: 92, color: '#10b981' },
    { name: 'hrms', score: 88, color: '#10b981' },
    { name: 'india_compliance', score: 74, color: '#f59e0b' },
    { name: 'acme_custom', score: 41, color: '#ef4444' }
  ],
  topFindings: [
    {
      title: 'frappe.get_doc inside a loop on Sales Order validate',
      subtitle: 'acme_custom/sales_order.py:141 · 28 queries per save',
      status: 'VERIFIED',
      type: 'critical'
    },
    {
      title: 'Missing index on tabStock Ledger Entry (item_code, warehouse, posting_date)',
      subtitle: 'EXPLAIN: full scan, 2.1M rows',
      status: 'VERIFIED',
      type: 'critical'
    },
    {
      title: 'Naming series lock held across a commit in Sales Invoice',
      subtitle: 'SINV-.YYYY.- · 210 ms mean wait at 300 users',
      status: 'REVIEW',
      type: 'high'
    },
    {
      title: 'Uncached price list lookup in Delivery Note item hook',
      subtitle: 'acme_custom/hooks: delivery_note.validate',
      status: 'VERIFIED',
      type: 'high'
    },
    {
      title: '"Sales Register" report unfiltered by default',
      subtitle: 'Query Report · 48 s under load',
      status: 'NOT FASTER',
      type: 'critical'
    }
  ],
  safetyItems: [
    { label: 'Production', status: 'Blocked from tests' },
    { label: 'Email & SMS', status: 'Muted · 1,842 held' },
    { label: 'GST e-invoice', status: 'Mocked · 612 calls' },
    { label: 'Payment gateway', status: 'Mocked · 96 calls' },
    { label: 'Test data', status: 'Tagged · cleaned up' }
  ]
})

async function loadData() {
  try {
    loading.value = true
    const res = await api.getOverview()
    if (res && res.overview) {
      overviewData.value = {
        ...overviewData.value,
        ...res.overview,
      }
    }
  } catch (err) {
    console.warn('API overview fallback to baseline metrics', err)
  } finally {
    loading.value = false
  }
}

onMounted(loadData)
</script>

<template>
  <div class="overview-page">
    <!-- Live Pipeline & Splitter Execution Telemetry Bar -->
    <div v-if="overviewData.latestPipeline || overviewData.latestSplitter || overviewData.latestSeeder" class="pipeline-live-banner">
      <div class="live-badge">
        <span class="pulse-indicator"></span>
        <span style="font-weight: 700; letter-spacing: 0.04em;">LIVE PIPELINE & SPLITTER TELEMETRY</span>
      </div>
      <div class="live-metrics-row">
        <div v-if="overviewData.latestPipeline" class="live-stat-item">
          <span class="live-lbl">Pipeline Concurrency:</span>
          <span class="live-val">{{ overviewData.latestPipeline.stage_2_load.concurrency }} Users ({{ overviewData.latestPipeline.stage_2_load.error_rate_pct }}% Err)</span>
        </div>
        <div v-if="overviewData.latestSplitter" class="live-stat-item">
          <span class="live-lbl">Splitter Throughput:</span>
          <span class="live-val">{{ overviewData.latestSplitter.overall_throughput_rps }} req/s · {{ overviewData.latestSplitter.drained_requests }} Drained (0 Dropped)</span>
        </div>
        <div v-if="overviewData.totalSalesOrders" class="live-stat-item">
          <span class="live-lbl">Seeded Volume:</span>
          <span class="live-val">{{ Number(overviewData.totalSalesOrders).toLocaleString() }} Orders in MariaDB</span>
        </div>
      </div>
      <router-link to="/pipeline" class="view-pipeline-link">Open Pipeline Runner →</router-link>
    </div>

    <!-- Evidence Legend Bar -->
    <div class="evidence-bar">
      <div class="evidence-tag">
        <span class="tag-measured">MEASURED</span>
        <span class="tag-subtext">taken on stage</span>
      </div>
      <div class="evidence-tag">
        <span class="tag-calculated">CALCULATED</span>
        <span class="tag-subtext">derived from measured costs</span>
      </div>
      <div class="evidence-tag">
        <span class="tag-verified">VERIFIED</span>
        <span class="tag-subtext">confirmed on a production-sized run</span>
      </div>
    </div>

    <!-- Top Section: Go-Live Readiness Banner + 4 KPI Cards -->
    <div class="top-overview-grid">
      <!-- Go-Live Readiness Banner (Left) -->
      <div class="ui-card readiness-banner">
        <div class="readiness-tag">GO-LIVE READINESS</div>
        <div class="readiness-headline">
          <span class="go-text">GO</span>
          <span class="go-subtext">up to {{ overviewData.safeUsers }} concurrent users</span>
        </div>
        <p class="readiness-desc">
          Stage handled the month-end scenario at 320 users after 7 verified fixes. Before
          the fixes it was a no-go: p95 save time reached 4.8 s at 200 users and MariaDB
          CPU hit 96%.
        </p>

        <div class="readiness-metrics">
          <div class="metric-row">
            <span class="metric-label">Safe capacity</span>
            <span class="metric-val">
              <strong>{{ overviewData.safeUsers }} users</strong>
              <span class="tag-measured">MEASURED</span>
            </span>
          </div>
          <div class="metric-row">
            <span class="metric-label">Break point</span>
            <span class="metric-val">
              <strong>{{ overviewData.breakpointUsers }} users · {{ overviewData.breakpointReason }}</strong>
              <span class="tag-measured">MEASURED</span>
            </span>
          </div>
          <div class="metric-row">
            <span class="metric-label">Production target</span>
            <span class="metric-val">
              <strong>{{ overviewData.productionTarget.toLocaleString() }} users · 3 app servers + report replica</strong>
              <span class="tag-calculated">CALCULATED</span>
            </span>
          </div>
        </div>
      </div>

      <!-- 4 KPI Cards (Right 2x2 grid) -->
      <div class="kpi-quad-grid">
        <div class="ui-card kpi-box">
          <div class="kpi-title">p95 response at 320 users</div>
          <div class="kpi-value">{{ overviewData.p95Current }}<span class="kpi-unit">s</span></div>
          <div class="kpi-delta green-delta">▼ from {{ overviewData.p95Before.toFixed(2) }} s before fixes</div>
        </div>

        <div class="ui-card kpi-box">
          <div class="kpi-title">Error rate at 320 users</div>
          <div class="kpi-value">{{ overviewData.errorCurrent }}<span class="kpi-unit">%</span></div>
          <div class="kpi-delta green-delta">▼ from {{ overviewData.errorBefore }}% (lock timeouts)</div>
        </div>

        <div class="ui-card kpi-box">
          <div class="kpi-title">Findings</div>
          <div class="kpi-value">{{ overviewData.findingsCount }}</div>
          <div class="kpi-badges">
            <span class="badge-critical">{{ overviewData.criticalCount }} CRITICAL</span>
            <span class="badge-high">{{ overviewData.highCount }} HIGH</span>
          </div>
        </div>

        <div class="ui-card kpi-box">
          <div class="kpi-title">Fixes verified on stage</div>
          <div class="kpi-value">{{ overviewData.fixesVerified }}<span class="kpi-unit" style="font-size: 16px; font-weight: 500; color: #64748b;"> / {{ overviewData.fixesTotal }}</span></div>
          <div class="kpi-sub">{{ overviewData.notFaster }} not faster · {{ overviewData.awaitingReview }} awaiting review</div>
        </div>
      </div>
    </div>

    <!-- Middle Section: Response Time Curve + App Health Card -->
    <div class="middle-overview-grid">
      <!-- Response time stepped curve -->
      <div class="ui-card chart-card">
        <div class="card-title-row">
          <div class="card-title">Response time as load steps up</div>
          <div class="card-subtitle">
            p95 of Sales Order save · 10 → 1,000 users
            <span class="tag-measured" style="margin-left: 6px;">MEASURED</span>
          </div>
        </div>

        <div class="svg-chart-container">
          <svg viewBox="0 0 700 240" class="response-chart-svg">
            <!-- Grid Lines & Y Axis Labels -->
            <!-- 6s -->
            <line x1="45" y1="30" x2="680" y2="30" stroke="#f1f5f9" stroke-width="1" />
            <text x="35" y="34" font-size="11" fill="#64748b" text-anchor="end">6 s</text>

            <!-- 4s -->
            <line x1="45" y1="85" x2="680" y2="85" stroke="#f1f5f9" stroke-width="1" />
            <text x="35" y="89" font-size="11" fill="#64748b" text-anchor="end">4 s</text>

            <!-- 2s Target Reference line (red dashed) -->
            <line x1="45" y1="140" x2="680" y2="140" stroke="#ef4444" stroke-width="1.2" stroke-dasharray="4,4" />
            <text x="35" y="144" font-size="11" fill="#64748b" text-anchor="end">2 s</text>

            <!-- 0s Base Axis -->
            <line x1="45" y1="195" x2="680" y2="195" stroke="#e2e8f0" stroke-width="1" />
            <text x="35" y="199" font-size="11" fill="#64748b" text-anchor="end">0 s</text>

            <!-- X Axis Labels (10, 100, 200, 320, 500, 700, 1000) -->
            <text x="75" y="215" font-size="11" fill="#64748b" text-anchor="middle">10</text>
            <text x="145" y="215" font-size="11" fill="#64748b" text-anchor="middle">100</text>
            <text x="215" y="215" font-size="11" fill="#64748b" text-anchor="middle">200</text>
            <text x="315" y="215" font-size="11" fill="#64748b" text-anchor="middle">320</text>
            <text x="445" y="215" font-size="11" fill="#64748b" text-anchor="middle">500</text>
            <text x="560" y="215" font-size="11" fill="#64748b" text-anchor="middle">700</text>
            <text x="660" y="215" font-size="11" fill="#64748b" text-anchor="middle">1000</text>

            <!-- Before Fixes Orange Line (run #9) -->
            <!-- Starts at 10 (~0.6s -> y=178), goes up to 100 (~2.8s -> y=118), hits 5.8s at 200 (y=35), flatlines at 35 -->
            <path
              d="M 75 180 L 145 118 L 215 35 L 680 35"
              fill="none"
              stroke="#f97316"
              stroke-width="2.5"
            />
            <circle cx="660" cy="35" r="4" fill="#f97316" />
            <text x="650" y="24" font-size="11" font-weight="700" fill="#334155" text-anchor="end">before: failed at 200</text>

            <!-- After Fixes Blue Line (run #14) -->
            <!-- 10 (0.4s -> 184), 100 (0.5s -> 181), 200 (0.55s -> 179), 320 (0.64s -> 177), 500 (1.6s -> 151), 700 (2.2s -> 135), 1000 (4.2s -> 80) -->
            <path
              d="M 75 184 C 145 182, 215 180, 315 177 C 400 173, 445 158, 500 148 C 560 135, 600 110, 660 80"
              fill="none"
              stroke="#2563eb"
              stroke-width="2.5"
            />
            <circle cx="660" cy="80" r="4" fill="#2563eb" />
            <text x="650" y="70" font-size="11" font-weight="600" fill="#64748b" text-anchor="end">after</text>
          </svg>
        </div>

        <!-- Legend -->
        <div class="chart-legend-row">
          <div class="legend-item">
            <span class="legend-line orange-line"></span>
            <span>Before fixes (run #9)</span>
          </div>
          <div class="legend-item">
            <span class="legend-line blue-line"></span>
            <span>After fixes (run #14)</span>
          </div>
          <div class="legend-item">
            <span class="legend-line red-dash-line"></span>
            <span>2 s target</span>
          </div>
        </div>
      </div>

      <!-- App Health Card -->
      <div class="ui-card health-card">
        <div class="card-title-row">
          <div class="card-title">App Health Card</div>
          <div class="card-subtitle">score per installed app</div>
        </div>

        <div class="health-bars-container">
          <div v-for="app in overviewData.appHealth" :key="app.name" class="health-bar-row">
            <span class="health-app-name">{{ app.name }}</span>
            <div class="health-bar-track">
              <div
                class="health-bar-fill"
                :style="{ width: app.score + '%', backgroundColor: app.color }"
              ></div>
            </div>
            <span class="health-score-val">{{ app.score }}</span>
          </div>
        </div>

        <p class="health-caption">
          Score blends hook cost, query efficiency, lock share and customization risk. Custom
          apps carry most of the slowdown on this site.
        </p>
      </div>
    </div>

    <!-- Bottom Section: Top Findings + Safety Status -->
    <div class="bottom-overview-grid">
      <!-- Top Findings -->
      <div class="ui-card findings-box">
        <div class="card-title-row">
          <div class="card-title">Top findings</div>
          <div class="card-subtitle">ranked by time saved at 320 users</div>
        </div>

        <div class="findings-list">
          <div
            v-for="(f, idx) in overviewData.topFindings"
            :key="idx"
            class="finding-item-row"
          >
            <div class="finding-info">
              <span
                class="square-indicator"
                :class="f.type === 'critical' ? 'sq-red' : 'sq-orange'"
              ></span>
              <div class="finding-texts">
                <div class="finding-title">{{ f.title }}</div>
                <div class="finding-sub">{{ f.subtitle }}</div>
              </div>
            </div>
            <div class="finding-badge-wrap">
              <span
                :class="{
                  'badge-verified': f.status === 'VERIFIED',
                  'badge-review': f.status === 'REVIEW',
                  'badge-not-faster': f.status === 'NOT FASTER'
                }"
              >
                {{ f.status }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <!-- Safety during this run -->
      <div class="ui-card safety-box">
        <div class="card-title-row">
          <div class="card-title">Safety during this run</div>
          <div class="card-subtitle">what PerfProof muted or mocked</div>
        </div>

        <div class="safety-grid">
          <div
            v-for="(s, sIdx) in overviewData.safetyItems"
            :key="sIdx"
            class="safety-tile"
          >
            <div class="safety-tile-label">{{ s.label }}</div>
            <div class="safety-tile-status">{{ s.status }}</div>
          </div>
        </div>

        <p class="safety-caption">
          Customer values inside queries are masked. Code sent to the AI provider was masked;
          provider: self-hosted model.
        </p>
      </div>
    </div>
  </div>
</template>

<style scoped>
.overview-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* Top Section */
.top-overview-grid {
  display: grid;
  grid-template-columns: 1.4fr 1fr;
  gap: 16px;
}

.readiness-banner {
  border-left: 4px solid #16a34a;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.readiness-tag {
  font-size: 10px;
  font-weight: 800;
  color: #15803d;
  letter-spacing: 0.05em;
  margin-bottom: 6px;
}

.readiness-headline {
  display: flex;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 8px;
}

.go-text {
  font-size: 34px;
  font-weight: 900;
  color: #0f172a;
  line-height: 1;
}

.go-subtext {
  font-size: 16px;
  font-weight: 600;
  color: #334155;
}

.readiness-desc {
  font-size: 12px;
  color: #475569;
  line-height: 1.45;
  margin-bottom: 16px;
}

.readiness-metrics {
  display: flex;
  flex-direction: column;
  gap: 6px;
  border-top: 1px solid #f1f5f9;
  padding-top: 12px;
}

.metric-row {
  display: flex;
  align-items: center;
  font-size: 12px;
  gap: 12px;
}

.metric-label {
  width: 120px;
  color: #64748b;
  font-size: 11px;
}

.metric-val {
  display: flex;
  align-items: center;
  gap: 6px;
  color: #1e293b;
}

/* 4 KPI Quad Grid */
.kpi-quad-grid {
  display: grid;
  grid-template-columns: repeat(2, 1fr);
  gap: 12px;
}

.kpi-box {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  padding: 14px 16px;
}

.kpi-title {
  font-size: 11px;
  font-weight: 500;
  color: #64748b;
}

.kpi-value {
  font-size: 24px;
  font-weight: 700;
  color: #0f172a;
  margin: 4px 0;
}

.kpi-unit {
  font-size: 14px;
  font-weight: 500;
  color: #64748b;
  margin-left: 2px;
}

.kpi-delta {
  font-size: 11px;
  font-weight: 500;
}

.green-delta {
  color: #16a34a;
}

.kpi-badges {
  display: flex;
  gap: 6px;
}

.kpi-sub {
  font-size: 11px;
  color: #64748b;
}

/* Middle Section */
.middle-overview-grid {
  display: grid;
  grid-template-columns: 1.6fr 1fr;
  gap: 16px;
}

.chart-card {
  display: flex;
  flex-direction: column;
}

.svg-chart-container {
  width: 100%;
  height: 200px;
  position: relative;
}

.response-chart-svg {
  width: 100%;
  height: 100%;
  overflow: visible;
}

.chart-legend-row {
  display: flex;
  align-items: center;
  gap: 20px;
  font-size: 11px;
  color: #475569;
  margin-top: 8px;
  padding-left: 10px;
}

.legend-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.legend-line {
  display: inline-block;
  width: 16px;
  height: 2.5px;
}

.orange-line { background-color: #f97316; }
.blue-line { background-color: #2563eb; }
.red-dash-line {
  border-top: 1.5px dashed #ef4444;
  height: 0;
}

/* App Health Card */
.health-bars-container {
  display: flex;
  flex-direction: column;
  gap: 12px;
  margin: 14px 0;
}

.health-bar-row {
  display: flex;
  align-items: center;
  gap: 12px;
}

.health-app-name {
  width: 110px;
  font-size: 11px;
  font-weight: 500;
  color: #334155;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}

.health-bar-track {
  flex: 1;
  background-color: #f1f5f9;
  height: 8px;
  border-radius: 4px;
  overflow: hidden;
}

.health-bar-fill {
  height: 100%;
  border-radius: 4px;
}

.health-score-val {
  width: 24px;
  font-size: 11px;
  font-weight: 600;
  color: #475569;
  text-align: right;
}

.health-caption {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.4;
  border-top: 1px solid #f1f5f9;
  padding-top: 10px;
}

/* Bottom Section */
.bottom-overview-grid {
  display: grid;
  grid-template-columns: 1.5fr 1fr;
  gap: 16px;
}

.findings-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.finding-item-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 6px 0;
  border-bottom: 1px solid #f8fafc;
}

.finding-info {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.finding-texts {
  display: flex;
  flex-direction: column;
}

.finding-title {
  font-size: 12px;
  font-weight: 600;
  color: #1e293b;
}

.finding-sub {
  font-size: 11px;
  color: #64748b;
  margin-top: 1px;
}

/* Safety Grid */
.safety-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 8px;
  margin-bottom: 12px;
}

.safety-tile {
  background-color: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 8px 10px;
}

.safety-tile-label {
  font-size: 10px;
  font-weight: 600;
  color: #475569;
  margin-bottom: 2px;
}

.safety-tile-status {
  font-size: 10px;
  color: #64748b;
}

.safety-caption {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.4;
}

/* Live Pipeline Telemetry Banner */
.pipeline-live-banner {
  background: linear-gradient(135deg, #0f172a 0%, #1e293b 100%);
  color: #ffffff;
  border-radius: 8px;
  padding: 10px 16px;
  display: flex;
  align-items: center;
  justify-content: space-between;
  margin-bottom: 12px;
  box-shadow: 0 4px 12px rgba(15, 23, 42, 0.15);
  font-size: 12px;
}

.live-badge {
  display: flex;
  align-items: center;
  gap: 8px;
  color: #38bdf8;
  font-size: 11px;
}

.pulse-indicator {
  width: 8px;
  height: 8px;
  background-color: #10b981;
  border-radius: 50%;
  box-shadow: 0 0 8px #10b981;
  animation: pulse-ring 2s cubic-bezier(0.4, 0, 0.6, 1) infinite;
}

@keyframes pulse-ring {
  0%, 100% { opacity: 1; transform: scale(1); }
  50% { opacity: 0.4; transform: scale(1.3); }
}

.live-metrics-row {
  display: flex;
  align-items: center;
  gap: 20px;
}

.live-stat-item {
  display: flex;
  align-items: center;
  gap: 6px;
}

.live-lbl {
  color: #94a3b8;
  font-size: 11px;
}

.live-val {
  color: #f8fafc;
  font-weight: 600;
}

.view-pipeline-link {
  color: #38bdf8;
  text-decoration: none;
  font-weight: 600;
  font-size: 11px;
  padding: 4px 8px;
  border-radius: 4px;
  background: rgba(56, 189, 248, 0.1);
  transition: all 0.2s;
}

.view-pipeline-link:hover {
  background: rgba(56, 189, 248, 0.2);
}
</style>
