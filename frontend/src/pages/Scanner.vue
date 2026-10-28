<script setup>
import { ref, onMounted } from 'vue'
import { api } from '@/api'

const scanning = ref(false)
const hoveredCell = ref(null)

const kpis = ref({
  serverScripts: '14 + 22',
  riskyScripts: 3,
  customFields: '186',
  deepChains: 31,
  reports: '9 script · 6 query',
  noFilterReports: 4,
  automations: '11 notif · 4 hooks · 3 wf',
  schedulerPeak: '7 scheduler jobs · 2 overlap peak hours'
})

const riskRows = ref([
  { module: 'Selling · Sales Order', custom: 6, txn: 5, size: 4, hooks: 6, risk: 6 },
  { module: 'Accounts · Sales Invoice', custom: 5, txn: 6, size: 3, hooks: 5, risk: 6 },
  { module: 'Stock · Stock Entry', custom: 3, txn: 4, size: 6, hooks: 4, risk: 5 },
  { module: 'Stock · Delivery Note', custom: 4, txn: 4, size: 4, hooks: 4, risk: 4 },
  { module: 'Accounts · Payment Entry', custom: 2, txn: 5, size: 1, hooks: 3, risk: 3 },
  { module: 'Buying · Purchase Order', custom: 3, txn: 2, size: 3, hooks: 3, risk: 3 },
  { module: 'HR · Employee Checkin', custom: 1, txn: 6, size: 1, hooks: 2, risk: 2 },
  { module: 'HR · Salary Slip', custom: 2, txn: 2, size: 3, hooks: 2, risk: 2 },
  { module: 'CRM · Lead', custom: 1, txn: 1, size: 1, hooks: 1, risk: 1 }
])

const riskyPatterns = ref([
  {
    title: 'Server Script "SO Margin Check" queries Item Price per row',
    location: 'Server Script · Sales Order · Before Save',
    severity: 'CRITICAL',
    type: 'critical'
  },
  {
    title: 'fetch_from chain: customer → customer_group → parent → territory',
    location: 'Custom Field · Sales Invoice · 4 levels',
    severity: 'CRITICAL',
    type: 'critical'
  },
  {
    title: 'Webhook on Stock Entry submit with 30 s timeout, no queue',
    location: 'Webhook · sync · wms.acme.local',
    severity: 'HIGH',
    type: 'high'
  },
  {
    title: 'Notification evaluates Jinja on every Sales Order save',
    location: 'Notification · 3 conditions · sends email',
    severity: 'HIGH',
    type: 'high'
  },
  {
    title: 'Scheduler "sync_prices" runs hourly during peak',
    location: 'acme_custom.tasks.sync_prices · 14 min avg',
    severity: 'HIGH',
    type: 'high'
  },
  {
    title: 'Workflow "Purchase Approval" with 6 states, 2 transitions call a webhook',
    location: 'Workflow · Purchase Order',
    severity: 'MEDIUM',
    type: 'medium'
  }
])

function getHeatClass(val) {
  if (val >= 6) return 'heat-6'
  if (val === 5) return 'heat-5'
  if (val === 4) return 'heat-4'
  if (val === 3) return 'heat-3'
  if (val === 2) return 'heat-2'
  return 'heat-1'
}

function handleCellEnter(module, col, val) {
  hoveredCell.value = `${module} · ${col}: ${val}/6`
}

function handleCellLeave() {
  hoveredCell.value = null
}

async function triggerScan() {
  try {
    scanning.value = true
    const res = await api.runScan()
    if (res && res.items) {
      // Dynamic updates if present
    }
  } catch (err) {
    console.warn('Scan trigger fallback', err)
  } finally {
    scanning.value = false
  }
}

onMounted(() => {
  // Check backend scan status
})
</script>

<template>
  <div class="scanner-page">
    <!-- Top 4 KPI Cards -->
    <div class="grid-4 top-kpi-row">
      <div class="ui-card kpi-card">
        <div class="kpi-label">Server & Client Scripts</div>
        <div class="kpi-main-val">{{ kpis.serverScripts }}</div>
        <div class="kpi-sub-row">
          <span class="badge-critical">{{ kpis.riskyScripts }} RISKY</span>
          <span class="kpi-sub-text">DB writes inside on_change</span>
        </div>
      </div>

      <div class="ui-card kpi-card">
        <div class="kpi-label">Custom Fields</div>
        <div class="kpi-main-val">{{ kpis.customFields }}</div>
        <div class="kpi-sub-row">
          <span class="badge-high">{{ kpis.deepChains }}</span>
          <span class="kpi-sub-text">fetch_from chains 2+ deep</span>
        </div>
      </div>

      <div class="ui-card kpi-card">
        <div class="kpi-label">Reports</div>
        <div class="kpi-main-val">{{ kpis.reports }}</div>
        <div class="kpi-sub-row">
          <span class="badge-high">{{ kpis.noFilterReports }}</span>
          <span class="kpi-sub-text">no default filters</span>
        </div>
      </div>

      <div class="ui-card kpi-card">
        <div class="kpi-label">Automations</div>
        <div class="kpi-main-val">{{ kpis.automations }}</div>
        <div class="kpi-sub-row">
          <span class="kpi-sub-text" style="color: #64748b;">{{ kpis.schedulerPeak }}</span>
        </div>
      </div>
    </div>

    <!-- Main Scanner Grid: Heatmap (Left) + Risky Patterns (Right) -->
    <div class="scanner-main-grid">
      <!-- Heatmap Table Card -->
      <div class="ui-card heatmap-card">
        <div class="card-title-row">
          <div class="card-title">Module Risk Map</div>
          <div class="card-subtitle">
            customization depth × transaction volume × document size × hook count
          </div>
        </div>

        <!-- Floating Tooltip if hovering -->
        <div class="tooltip-container">
          <div v-if="hoveredCell" class="hover-tooltip">
            {{ hoveredCell }}
          </div>
        </div>

        <table class="heatmap-table">
          <thead>
            <tr>
              <th style="width: 32%;"></th>
              <th style="width: 14%;">Custom depth</th>
              <th style="width: 14%;">Txn volume</th>
              <th style="width: 14%;">Doc size</th>
              <th style="width: 13%;">Hooks</th>
              <th style="width: 13%;">Risk</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="row in riskRows" :key="row.module">
              <td class="module-title-cell">{{ row.module }}</td>
              <td>
                <span
                  class="heat-cell"
                  :class="getHeatClass(row.custom)"
                  @mouseenter="handleCellEnter(row.module, 'Custom depth', row.custom)"
                  @mouseleave="handleCellLeave"
                >{{ row.custom }}</span>
              </td>
              <td>
                <span
                  class="heat-cell"
                  :class="getHeatClass(row.txn)"
                  @mouseenter="handleCellEnter(row.module, 'Txn volume', row.txn)"
                  @mouseleave="handleCellLeave"
                >{{ row.txn }}</span>
              </td>
              <td>
                <span
                  class="heat-cell"
                  :class="getHeatClass(row.size)"
                  @mouseenter="handleCellEnter(row.module, 'Doc size', row.size)"
                  @mouseleave="handleCellLeave"
                >{{ row.size }}</span>
              </td>
              <td>
                <span
                  class="heat-cell"
                  :class="getHeatClass(row.hooks)"
                  @mouseenter="handleCellEnter(row.module, 'Hooks', row.hooks)"
                  @mouseleave="handleCellLeave"
                >{{ row.hooks }}</span>
              </td>
              <td>
                <span
                  class="heat-cell"
                  :class="getHeatClass(row.risk)"
                  @mouseenter="handleCellEnter(row.module, 'Risk', row.risk)"
                  @mouseleave="handleCellLeave"
                >{{ row.risk }}</span>
              </td>
            </tr>
          </tbody>
        </table>

        <!-- Heatmap Legend -->
        <div class="heatmap-legend">
          <div class="legend-scale">
            <span class="legend-box heat-2"></span>
            <span>Low</span>
            <span class="legend-box heat-4" style="margin-left: 8px;"></span>
            <span>Medium</span>
            <span class="legend-box heat-5" style="margin-left: 8px;"></span>
            <span>High</span>
            <span class="legend-box heat-6" style="margin-left: 8px;"></span>
            <span style="font-weight: 600; color: #1e3a8a;">Test first</span>
          </div>
        </div>
      </div>

      <!-- Risky Patterns Found List -->
      <div class="ui-card patterns-card">
        <div class="card-title-row">
          <div class="card-title">Risky patterns found</div>
          <div class="card-subtitle">before any load test runs</div>
        </div>

        <div class="patterns-list">
          <div
            v-for="(pattern, pIdx) in riskyPatterns"
            :key="pIdx"
            class="pattern-item"
          >
            <div class="pattern-left">
              <span
                class="square-indicator"
                :class="{
                  'sq-red': pattern.type === 'critical',
                  'sq-orange': pattern.type === 'high',
                  'sq-blue': pattern.type === 'medium'
                }"
              ></span>
              <div class="pattern-texts">
                <div class="pattern-title">{{ pattern.title }}</div>
                <div class="pattern-location">{{ pattern.location }}</div>
              </div>
            </div>
            <div class="pattern-right">
              <span
                :class="{
                  'badge-critical': pattern.severity === 'CRITICAL',
                  'badge-high': pattern.severity === 'HIGH',
                  'badge-medium': pattern.severity === 'MEDIUM'
                }"
              >
                {{ pattern.severity }}
              </span>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.scanner-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.top-kpi-row {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}

.kpi-card {
  padding: 14px 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.kpi-label {
  font-size: 11px;
  color: #64748b;
  font-weight: 500;
}

.kpi-main-val {
  font-size: 22px;
  font-weight: 700;
  color: #0f172a;
  margin: 4px 0 6px 0;
}

.kpi-sub-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
}

.kpi-sub-text {
  color: #475569;
  font-size: 11px;
}

.scanner-main-grid {
  display: grid;
  grid-template-columns: 1.55fr 1fr;
  gap: 16px;
}

.heatmap-card {
  position: relative;
  display: flex;
  flex-direction: column;
}

.tooltip-container {
  height: 20px;
  margin-bottom: 4px;
}

.hover-tooltip {
  background-color: #0f172a;
  color: #ffffff;
  font-size: 11px;
  padding: 3px 8px;
  border-radius: 4px;
  display: inline-block;
  font-weight: 500;
}

.heatmap-table {
  width: 100%;
  border-collapse: collapse;
}

.heatmap-table th {
  padding: 8px 6px;
  font-size: 11px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 1px solid #e2e8f0;
  text-align: center;
}

.heatmap-table td {
  padding: 7px 6px;
  border-bottom: 1px solid #f1f5f9;
  text-align: center;
}

.module-title-cell {
  text-align: left !important;
  font-size: 11px;
  font-weight: 500;
  color: #334155;
}

.heatmap-legend {
  margin-top: 14px;
  padding-top: 10px;
  border-top: 1px solid #f1f5f9;
}

.legend-scale {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11px;
  color: #64748b;
}

.legend-box {
  width: 14px;
  height: 14px;
  border-radius: 2px;
  display: inline-block;
}

/* Patterns list */
.patterns-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}

.pattern-item {
  display: flex;
  justify-content: space-between;
  align-items: flex-start;
  padding-bottom: 10px;
  border-bottom: 1px solid #f8fafc;
}

.pattern-left {
  display: flex;
  align-items: flex-start;
  gap: 10px;
}

.pattern-texts {
  display: flex;
  flex-direction: column;
}

.pattern-title {
  font-size: 12px;
  font-weight: 600;
  color: #1e293b;
  line-height: 1.35;
}

.pattern-location {
  font-size: 11px;
  color: #64748b;
  margin-top: 2px;
}
</style>
