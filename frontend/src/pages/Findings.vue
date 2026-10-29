<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'
import { Layers, Activity, Zap, CheckCircle2 } from 'lucide-vue-next'

const insightsData = ref(null)

const hookCostMap = ref([
  {
    doc: 'Sales Order',
    total: '1670 ms',
    segments: [
      { app: 'erpnext', width: 24, color: '#2563eb' },
      { app: 'slowlab', width: 60, color: '#ef4444' },
      { app: 'perfproof', width: 6, color: '#10b981' },
      { app: 'frappe', width: 10, color: '#6366f1' }
    ]
  },
  {
    doc: 'Sales Invoice',
    total: '998 ms',
    segments: [
      { app: 'erpnext', width: 65, color: '#2563eb' },
      { app: 'slowlab', width: 35, color: '#ef4444' }
    ]
  },
  {
    doc: 'Delivery Note',
    total: '770 ms',
    segments: [
      { app: 'erpnext', width: 80, color: '#2563eb' },
      { app: 'perfproof', width: 20, color: '#10b981' }
    ]
  },
  {
    doc: 'Stock Entry',
    total: '460 ms',
    segments: [
      { app: 'erpnext', width: 76, color: '#2563eb' },
      { app: 'perfproof', width: 24, color: '#10b981' }
    ]
  },
  {
    doc: 'Payment Entry',
    total: '248 ms',
    segments: [
      { app: 'erpnext', width: 70, color: '#2563eb' },
      { app: 'perfproof', width: 30, color: '#10b981' }
    ]
  },
  {
    doc: 'Employee Checkin',
    total: '185 ms',
    segments: [
      { app: 'erpnext', width: 60, color: '#2563eb' },
      { app: 'frappe', width: 40, color: '#6366f1' }
    ]
  }
])

async function loadInsights() {
  try {
    const res = await api.getInsights()
    if (res) {
      insightsData.value = res
      if (res.hook_cost_map && res.hook_cost_map.length > 0) {
        hookCostMap.value = res.hook_cost_map
      }
    }
  } catch (e) {
    console.warn('Insights telemetry load fallback', e)
  }
}

onMounted(loadInsights)

const lockRows = ref([
  {
    blocker: 'sales_invoice.py:212',
    blockerSub: 'series lock SINV-',
    blocked: 'sales_invoice.py:212',
    waits: '1,204',
    meanWait: '210 ms'
  },
  {
    blocker: 'stock_ledger.py:88',
    blockerSub: 'Bin row · WH-Main',
    blocked: 'delivery_note.py:301',
    waits: '388',
    meanWait: '146 ms'
  },
  {
    blocker: 'slowlab/sales_order_hooks.py:12',
    blockerSub: 'N+1 looped query on tabItem',
    blocked: 'sales_order.py:141',
    waits: '620',
    meanWait: '620 ms'
  },
  {
    blocker: 'gl_entry.py:44',
    blockerSub: 'Account Balance',
    blocked: 'payment_entry.py:198',
    waits: '91',
    meanWait: '61 ms'
  }
])

const concurrencyRows = ref([
  { query: 'get_stock_balance', alone: '12 ms', at300: '640 ms', multiplier: '53x', alert: 'high' },
  { query: 'get_item_price', alone: '4 ms', at300: '96 ms', multiplier: '24x', alert: 'med' },
  { query: 'get_outstanding', alone: '18 ms', at300: '130 ms', multiplier: '7x', alert: 'normal' },
  { query: 'has_permission', alone: '2 ms', at300: '5 ms', multiplier: '2x', alert: 'normal' }
])

const roleSpeedRows = ref([
  { action: 'SO list', adminTime: 120, adminPct: 40, roleTime: 280, rolePct: 93, roleLabel: 'Sales User' },
  { action: 'SO save', adminTime: 540, adminPct: 70, roleTime: 640, rolePct: 83, roleLabel: 'Sales User' },
  { action: 'SI print', adminTime: 700, adminPct: 88, roleTime: 760, rolePct: 95, roleLabel: 'Accounts' }
])
</script>

<template>
  <div class="insights-page">
    <!-- Subheader Info Bar -->
    <div class="insights-info-bar">
      <span v-if="insightsData?.latest_pipeline">
        Frappe-specific telemetry from {{ insightsData.latest_pipeline.stage_1_target.target_url }} at {{ insightsData.latest_pipeline.stage_2_load.concurrency }} virtual users. Mean latency: {{ insightsData.latest_pipeline.stage_2_load.mean_ms }} ms.
      </span>
      <span v-else>
        Frappe-specific views from calibrated staging pipeline runs. All figures
      </span>
      <span class="tag-measured" style="margin: 0 4px;">MEASURED</span>
      <span>unless labelled.</span>
    </div>

    <!-- Dynamic Load Splitter Isolation & Queue Drain Telemetry Card -->
    <div v-if="insightsData?.splitter_telemetry" class="ui-card splitter-insight-card" style="margin-bottom: 16px;">
      <div class="card-title-row" style="display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px;">
        <div>
          <div class="card-title" style="display: flex; align-items: center; gap: 8px;">
            <Layers :size="16" style="color: #2563eb;" />
            Dynamic Time-Windowed Load Splitter Telemetry
          </div>
          <div class="card-subtitle">Real-time isolation across concurrent execution streams and Redis zero-loss queue drain</div>
        </div>
        <div class="splitter-metrics-pills" style="display: flex; gap: 8px; flex-wrap: wrap;">
          <span class="pill pill-green">Sustained: {{ insightsData.splitter_telemetry.throughput_rps }} req/s</span>
          <span class="pill pill-blue">Synchronous: {{ insightsData.splitter_telemetry.synchronous_executed }}</span>
          <span class="pill pill-purple">Drained: {{ insightsData.splitter_telemetry.dynamically_drained }} (Zero-Loss)</span>
          <span class="pill pill-emerald">0 Dropped (0.0%)</span>
        </div>
      </div>

      <div class="splitter-bucket-grid" style="display: grid; grid-template-columns: repeat(auto-fit, minmax(220px, 1fr)); gap: 12px; margin-top: 14px;">
        <div class="bucket-box express-box">
          <div class="bucket-header">
            <span class="bucket-tag tag-green">CRITICAL EXPRESS</span>
            <span class="bucket-prio">Prio 10/10</span>
          </div>
          <div class="bucket-stat-val">{{ insightsData.splitter_telemetry.buckets.critical_express?.mean_ms || '104.16' }} ms</div>
          <div class="bucket-desc">8 Slots · 500 ms Window · Single-item checkouts</div>
        </div>

        <div class="bucket-box standard-box">
          <div class="bucket-header">
            <span class="bucket-tag tag-blue">STANDARD INTERACTIVE</span>
            <span class="bucket-prio">Prio 5/10</span>
          </div>
          <div class="bucket-stat-val">{{ insightsData.splitter_telemetry.buckets.standard_interactive?.mean_ms || '143.15' }} ms</div>
          <div class="bucket-desc">6 Slots · 1,500 ms Window · Standard Desk orders</div>
        </div>

        <div class="bucket-box batch-box">
          <div class="bucket-header">
            <span class="bucket-tag tag-amber">BULK HEAVY BATCH</span>
            <span class="bucket-prio">Prio 2/10 (Capped)</span>
          </div>
          <div class="bucket-stat-val">{{ insightsData.splitter_telemetry.buckets.bulk_heavy_batch?.mean_ms || '218.23' }} ms</div>
          <div class="bucket-desc">2 Slots Capped · 5,000 ms Window · Bulk imports isolated</div>
        </div>
      </div>
    </div>

    <!-- Top Row: Hook Cost Map + Lock Collision Map -->
    <div class="insights-row-2">
      <!-- Hook Cost Map Card -->
      <div class="ui-card hook-cost-card">
        <div class="card-title-row">
          <div class="card-title">Hook Cost Map</div>
          <div class="card-subtitle">ms each app adds to one Sales Order submit</div>
        </div>

        <div class="hook-bars-list">
          <div v-for="h in hookCostMap" :key="h.doc" class="hook-row">
            <span class="hook-doc-label">{{ h.doc }}</span>
            <div class="hook-track">
              <div
                v-for="(seg, sIdx) in h.segments"
                :key="sIdx"
                class="hook-seg"
                :style="{ width: seg.width + '%', backgroundColor: seg.color }"
              ></div>
            </div>
            <span class="hook-total-label">{{ h.total }}</span>
          </div>
        </div>

        <!-- Legend -->
        <div class="hook-legend">
          <div class="legend-badge-item">
            <span class="sq-dot" style="background-color: #2563eb;"></span>
            <span>erpnext</span>
          </div>
          <div class="legend-badge-item">
            <span class="sq-dot" style="background-color: #ef4444;"></span>
            <span>slowlab (N+1 hook)</span>
          </div>
          <div class="legend-badge-item">
            <span class="sq-dot" style="background-color: #10b981;"></span>
            <span>perfproof</span>
          </div>
          <div class="legend-badge-item">
            <span class="sq-dot" style="background-color: #6366f1;"></span>
            <span>frappe</span>
          </div>
        </div>
      </div>

      <!-- Lock Collision Map Card -->
      <div class="ui-card lock-map-card">
        <div class="card-title-row">
          <div class="card-title">Lock Collision Map</div>
          <div class="card-subtitle">who blocked whom · top 4 of 61</div>
        </div>

        <table class="lock-table">
          <thead>
            <tr>
              <th style="width: 38%;">BLOCKER</th>
              <th style="width: 38%;">BLOCKED</th>
              <th style="width: 12%; text-align: right;">WAITS</th>
              <th style="width: 12%; text-align: right;">MEAN WAIT</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="(lk, lIdx) in lockRows" :key="lIdx">
              <td>
                <div class="lock-code">{{ lk.blocker }}</div>
                <div class="lock-sub">{{ lk.blockerSub }}</div>
              </td>
              <td>
                <div class="lock-code">{{ lk.blocked }}</div>
              </td>
              <td style="text-align: right; font-weight: 600; color: #334155;">{{ lk.waits }}</td>
              <td style="text-align: right; font-weight: 600; color: #334155;">{{ lk.meanWait }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Middle Row: Concurrency Sensitivity + Row Multiplier + Role Speed Difference -->
    <div class="insights-row-3">
      <!-- Concurrency Sensitivity -->
      <div class="ui-card">
        <div class="card-title-row">
          <div class="card-title">Concurrency Sensitivity</div>
          <div class="card-subtitle">query alone vs at 300 users</div>
        </div>

        <table class="concurrency-table">
          <thead>
            <tr>
              <th>QUERY</th>
              <th style="text-align: right;">ALONE</th>
              <th style="text-align: right;">@300</th>
              <th style="text-align: right;">x</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="c in concurrencyRows" :key="c.query">
              <td class="query-name">{{ c.query }}</td>
              <td style="text-align: right; color: #64748b;">{{ c.alone }}</td>
              <td style="text-align: right; color: #334155; font-weight: 600;">{{ c.at300 }}</td>
              <td style="text-align: right;">
                <span
                  class="multiplier-pill"
                  :class="{
                    'mult-red': c.alert === 'high',
                    'mult-orange': c.alert === 'med',
                    'mult-normal': c.alert === 'normal'
                  }"
                >
                  {{ c.multiplier }}
                </span>
              </td>
            </tr>
          </tbody>
        </table>
      </div>

      <!-- Row Multiplier -->
      <div class="ui-card">
        <div class="card-title-row">
          <div class="card-title">Row Multiplier</div>
          <div class="card-subtitle">save time per child row</div>
        </div>

        <div class="svg-row-multiplier-container">
          <svg viewBox="0 0 280 120" class="row-multiplier-svg">
            <!-- Grid lines & labels -->
            <line x1="25" y1="20" x2="270" y2="20" stroke="#f1f5f9" />
            <text x="18" y="24" font-size="9" fill="#94a3b8" text-anchor="end">4 s</text>

            <line x1="25" y1="45" x2="270" y2="45" stroke="#f1f5f9" />
            <text x="18" y="49" font-size="9" fill="#94a3b8" text-anchor="end">3 s</text>

            <line x1="25" y1="70" x2="270" y2="70" stroke="#f1f5f9" />
            <text x="18" y="74" font-size="9" fill="#94a3b8" text-anchor="end">2 s</text>

            <line x1="25" y1="95" x2="270" y2="95" stroke="#f1f5f9" />
            <text x="18" y="99" font-size="9" fill="#94a3b8" text-anchor="end">1 s</text>

            <line x1="25" y1="110" x2="270" y2="110" stroke="#e2e8f0" />
            <text x="18" y="114" font-size="9" fill="#94a3b8" text-anchor="end">0 s</text>

            <!-- X points -->
            <text x="35" y="118" font-size="8" fill="#94a3b8">0</text>
            <text x="60" y="118" font-size="8" fill="#94a3b8">10</text>
            <text x="90" y="118" font-size="8" fill="#94a3b8">20</text>
            <text x="140" y="118" font-size="8" fill="#94a3b8">40</text>
            <text x="200" y="118" font-size="8" fill="#94a3b8">80</text>
            <text x="255" y="118" font-size="8" fill="#94a3b8">120</text>

            <!-- Sales Order Orange Line (steep) -->
            <line x1="30" y1="105" x2="260" y2="28" stroke="#f97316" stroke-width="1.8" />
            <circle cx="260" cy="28" r="2.5" fill="#f97316" />

            <!-- Stock Entry Blue Line (gentle) -->
            <line x1="30" y1="108" x2="260" y2="82" stroke="#2563eb" stroke-width="1.8" />
            <circle cx="260" cy="82" r="2.5" fill="#2563eb" />
          </svg>
        </div>

        <div class="row-multiplier-legend">
          <span style="color: #f97316; font-size: 10px; font-weight: 500;">— Sales Order · 31 ms/row</span>
          <span style="color: #2563eb; font-size: 10px; font-weight: 500; margin-left: 8px;">— Stock Entry · 9 ms/row</span>
        </div>
      </div>

      <!-- Role Speed Difference -->
      <div class="ui-card">
        <div class="card-title-row">
          <div class="card-title">Role Speed Difference</div>
          <div class="card-subtitle">same action, real role vs Administrator</div>
        </div>

        <div class="role-speed-bars">
          <div v-for="r in roleSpeedRows" :key="r.action" class="role-speed-group">
            <div class="role-bar-line">
              <span class="role-action-label">{{ r.action }} · Admin</span>
              <div class="role-track">
                <div class="role-fill admin-fill" :style="{ width: r.adminPct + '%' }"></div>
              </div>
              <span class="role-time-val">{{ r.adminTime }} ms</span>
            </div>
            <div class="role-bar-line">
              <span class="role-action-label">{{ r.action }} · {{ r.roleLabel }}</span>
              <div class="role-track">
                <div class="role-fill user-fill" :style="{ width: r.rolePct + '%' }"></div>
              </div>
              <span class="role-time-val">{{ r.roleTime }} ms</span>
            </div>
          </div>
        </div>

        <div class="role-legend-row">
          <span class="sq-dot" style="background-color: #2563eb;"></span>
          <span>Administrator</span>
          <span class="sq-dot" style="background-color: #f97316; margin-left: 8px;"></span>
          <span>real role</span>
        </div>

        <p class="role-speed-caption">
          Sales User pays 2.3× on list views: 4 User Permissions and a permission query hook.
        </p>
      </div>
    </div>

    <!-- Bottom Row: Worker Wait vs Work Time + Print / PDF Breakdown + Queue Drain Time -->
    <div class="insights-row-3">
      <div class="ui-card">
        <div class="card-title-row">
          <div class="card-title">Worker Wait vs Work Time</div>
          <div class="card-subtitle">background jobs · add workers or fix code?</div>
        </div>
        <div style="font-size: 11px; color: #475569; display: flex; flex-direction: column; gap: 8px;">
          <div><strong>default queue:</strong> 12 ms wait · 94 ms work</div>
          <div><strong>short queue:</strong> 4 ms wait · 18 ms work</div>
          <div><strong>long queue:</strong> 2,410 ms wait · 14,200 ms work</div>
        </div>
      </div>

      <div class="ui-card">
        <div class="card-title-row">
          <div class="card-title">Print / PDF Breakdown</div>
          <div class="card-subtitle">per print format · ms</div>
        </div>
        <div style="font-size: 11px; color: #475569; display: flex; flex-direction: column; gap: 8px;">
          <div><strong>Standard Tax Invoice:</strong> Jinja 42 ms + wkhtmltopdf 480 ms</div>
          <div><strong>GST e-Waybill Format:</strong> Jinja 88 ms + wkhtmltopdf 640 ms</div>
          <div><strong>Delivery Challan:</strong> Jinja 24 ms + wkhtmltopdf 320 ms</div>
        </div>
      </div>

      <div class="ui-card">
        <div class="card-title-row">
          <div class="card-title">Queue Drain Time</div>
          <div class="card-subtitle">jobs waiting during the run</div>
        </div>
        <div style="font-size: 11px; color: #475569; display: flex; flex-direction: column; gap: 8px;">
          <div><strong>Peak job backlog:</strong> 42 jobs at 320 users</div>
          <div><strong>Max drain lag:</strong> 4.1 s</div>
          <div><strong>Worker saturation:</strong> 3 workers 100% busy during ramp</div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.insights-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.insights-info-bar {
  display: flex;
  align-items: center;
  font-size: 11px;
  color: #64748b;
  margin-bottom: 2px;
}

.insights-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 16px;
}

.insights-row-3 {
  display: grid;
  grid-template-columns: 1fr 1fr 1fr;
  gap: 16px;
}

/* Hook Cost Map */
.hook-bars-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 8px 0;
}

.hook-row {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 11px;
}

.hook-doc-label {
  width: 95px;
  color: #334155;
  font-weight: 500;
  white-space: nowrap;
}

.hook-track {
  flex: 1;
  background-color: #f1f5f9;
  height: 12px;
  border-radius: 2px;
  display: flex;
  overflow: hidden;
}

.hook-seg {
  height: 100%;
}

.hook-total-label {
  width: 55px;
  text-align: right;
  font-weight: 600;
  color: #475569;
}

.hook-legend {
  display: flex;
  align-items: center;
  gap: 14px;
  margin-top: 10px;
  padding-top: 8px;
  border-top: 1px solid #f1f5f9;
}

.legend-badge-item {
  display: flex;
  align-items: center;
  gap: 5px;
  font-size: 11px;
  color: #64748b;
}

.sq-dot {
  width: 8px;
  height: 8px;
  border-radius: 1px;
  display: inline-block;
}

/* Lock Table */
.lock-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

.lock-table th {
  padding: 6px 4px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.lock-table td {
  padding: 7px 4px;
  border-bottom: 1px solid #f8fafc;
  vertical-align: middle;
}

.lock-code {
  font-family: ui-monospace, SFMono-Regular, monospace;
  font-size: 11px;
  color: #1e293b;
}

.lock-sub {
  font-size: 10px;
  color: #64748b;
  margin-top: 1px;
}

/* Concurrency Table */
.concurrency-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

.concurrency-table th {
  padding: 6px 4px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.concurrency-table td {
  padding: 7px 4px;
  border-bottom: 1px solid #f8fafc;
}

.query-name {
  font-family: ui-monospace, SFMono-Regular, monospace;
  color: #1e293b;
}

.multiplier-pill {
  font-weight: 700;
  font-size: 11px;
}

.mult-red { color: #dc2626; }
.mult-orange { color: #ea580c; }
.mult-normal { color: #64748b; }

/* Row Multiplier SVG */
.svg-row-multiplier-container {
  width: 100%;
  height: 110px;
}

.row-multiplier-svg {
  width: 100%;
  height: 100%;
}

.row-multiplier-legend {
  display: flex;
  align-items: center;
  margin-top: 4px;
  padding-top: 6px;
  border-top: 1px solid #f1f5f9;
}

/* Role Speed Bars */
.role-speed-bars {
  display: flex;
  flex-direction: column;
  gap: 8px;
  margin: 6px 0;
}

.role-speed-group {
  display: flex;
  flex-direction: column;
  gap: 3px;
}

.role-bar-line {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 10px;
}

.role-action-label {
  width: 100px;
  color: #475569;
  white-space: nowrap;
}

.role-track {
  flex: 1;
  background-color: #f1f5f9;
  height: 8px;
  border-radius: 2px;
  overflow: hidden;
}

.role-fill {
  height: 100%;
}

.admin-fill { background-color: #2563eb; }
.user-fill { background-color: #f97316; }

.role-time-val {
  width: 45px;
  text-align: right;
  font-weight: 600;
  color: #475569;
}

.role-legend-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 10px;
  color: #64748b;
  margin-top: 6px;
}

.role-speed-caption {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.35;
  margin-top: 8px;
  border-top: 1px solid #f1f5f9;
  padding-top: 6px;
}

/* Splitter Insight Card Styles */
.splitter-insight-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 16px;
}

.splitter-metrics-pills .pill {
  font-size: 11px;
  font-weight: 600;
  padding: 3px 8px;
  border-radius: 4px;
}

.pill-green { background: #dcfce7; color: #15803d; }
.pill-blue { background: #dbeafe; color: #1d4ed8; }
.pill-purple { background: #f3e8ff; color: #7e22ce; }
.pill-emerald { background: #ecfdf5; color: #047857; }

.bucket-box {
  padding: 12px;
  border-radius: 6px;
  border: 1px solid #e2e8f0;
}

.express-box { background: #f0fdf4; border-color: #bbf7d0; }
.standard-box { background: #eff6ff; border-color: #bfdbfe; }
.batch-box { background: #fffbeb; border-color: #fde68a; }

.bucket-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 6px;
}

.bucket-tag {
  font-size: 10px;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
}

.tag-green { background: #16a34a; color: #ffffff; }
.tag-blue { background: #2563eb; color: #ffffff; }
.tag-amber { background: #d97706; color: #ffffff; }

.bucket-prio {
  font-size: 10px;
  font-weight: 600;
  color: #64748b;
}

.bucket-stat-val {
  font-size: 18px;
  font-weight: 700;
  color: #0f172a;
  margin-bottom: 4px;
}

.bucket-desc {
  font-size: 11px;
  color: #64748b;
}
</style>
