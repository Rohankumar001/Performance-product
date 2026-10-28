<script setup>
import { ref } from 'vue'
import { api } from '@/api'

const promptText = ref(
  'Month-end close: 100 sales users creating sales orders, 200 accountants downloading invoices as PDF, 20 storekeepers posting stock entries. Some orders go all the way to payment.'
)

const building = ref(false)

const scenarioRoles = ref([
  {
    role: 'Sales User',
    users: 100,
    flow: ['Sales Order', 'Delivery Note', 'Sales Invoice', 'Payment Entry'],
    flowSub: '· 30% of orders',
    dataSpread: '6-40 rows · 380 customers',
    thinkTime: '8-20 s'
  },
  {
    role: 'Accounts User',
    users: 200,
    flow: ['List Sales Invoice', 'Open', 'Print PDF'],
    flowSub: '',
    dataSpread: '3 print formats · 2 companies',
    thinkTime: '5-15 s'
  },
  {
    role: 'Stock User',
    users: 20,
    flow: ['Stock Entry'],
    flowSub: 'Material Transfer · submit',
    dataSpread: '10-120 rows · 6 warehouses',
    thinkTime: '20-45 s'
  }
])

const runners = ref([
  { id: 'runner-blr-1', spec: '4 vCPU · 2,000 virtual users', status: 'IDLE' },
  { id: 'runner-blr-2', spec: '4 vCPU · 2,000 virtual users', status: 'IDLE' },
  { id: 'runner-blr-3', spec: '4 vCPU · 2,000 virtual users', status: 'IDLE' }
])

const preflightItems = ref([
  { text: 'Site is not production', status: 'OK', type: 'ok' },
  { text: 'Code on stage matches commit a3f9c1e', status: 'OK', type: 'ok' },
  { text: 'Email, SMS, e-invoice, payments muted', status: 'OK', type: 'ok' },
  { text: 'Test users for 3 roles created (tagged)', status: 'OK', type: 'ok' },
  { text: 'Recorder overhead estimated at 4%', status: 'NOTE', type: 'note' }
])

async function handleBuildScenario() {
  try {
    building.value = true
    const res = await api.buildScenarioFromText(promptText.value)
    if (res && res.title) {
      // Scenario updated
    }
  } catch (err) {
    console.warn('Scenario building fallback', err)
  } finally {
    building.value = false
  }
}

function loadTemplate() {
  promptText.value = 'Flash sale: 500 concurrent buyers browsing Item Catalog, 150 adding to cart, 80 checking out via Sales Order with stock reservation.'
}
</script>

<template>
  <div class="scenarios-page">
    <!-- Top Row: Describe Busy Period + Scenario The AI Built -->
    <div class="scenarios-top-grid">
      <!-- Describe the busy period (Left) -->
      <div class="ui-card prompt-card">
        <div class="card-title-row">
          <div class="card-title">Describe the busy period</div>
          <div class="card-subtitle">plain words</div>
        </div>

        <textarea
          v-model="promptText"
          class="prompt-textarea"
          rows="4"
          placeholder="Describe your peak concurrent workload..."
        ></textarea>

        <div class="prompt-actions">
          <button class="btn-blue" :disabled="building" @click="handleBuildScenario">
            {{ building ? 'Building...' : 'Build scenario' }}
          </button>
          <button class="btn-white" @click="loadTemplate">Load a saved template</button>
        </div>

        <p class="prompt-caption">
          Test data is generated from DocType metadata and spread across 1,240 items, 380 customers
          and 6 warehouses. Real roles are used, never Administrator.
        </p>
      </div>

      <!-- Scenario the AI built (Right) -->
      <div class="ui-card built-card">
        <div class="card-title-row">
          <div class="card-title">Scenario the AI built</div>
          <span class="badge-ready">READY TO RUN</span>
        </div>

        <table class="scenario-table">
          <thead>
            <tr>
              <th style="width: 16%;">ROLE</th>
              <th style="width: 10%;">USERS</th>
              <th style="width: 44%;">FLOW</th>
              <th style="width: 20%;">DATA SPREAD</th>
              <th style="width: 10%;">THINK TIME</th>
            </tr>
          </thead>
          <tbody>
            <tr v-for="item in scenarioRoles" :key="item.role">
              <td class="role-cell">{{ item.role }}</td>
              <td class="users-cell">{{ item.users }}</td>
              <td>
                <div class="flow-pills-row">
                  <template v-for="(step, idx) in item.flow" :key="idx">
                    <span class="flow-pill">{{ step }}</span>
                    <span v-if="idx < item.flow.length - 1" class="flow-arrow">→</span>
                  </template>
                </div>
                <div v-if="item.flowSub" class="flow-sub">{{ item.flowSub }}</div>
              </td>
              <td class="data-cell">{{ item.dataSpread }}</td>
              <td class="think-cell">{{ item.thinkTime }}</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>

    <!-- Bottom Row: Load Ramp + Runners + Pre-flight -->
    <div class="scenarios-bottom-grid">
      <!-- Load ramp Card -->
      <div class="ui-card load-ramp-card">
        <div class="card-title-row">
          <div class="card-title">Load ramp</div>
          <div class="card-subtitle">users per step · 5 min each</div>
        </div>

        <!-- Stepped Bar Graphic -->
        <div class="ramp-graphic">
          <div class="ramp-col">
            <span class="ramp-num">10</span>
            <div class="ramp-bar ramp-step-1"></div>
          </div>
          <div class="ramp-col">
            <span class="ramp-num">50</span>
            <div class="ramp-bar ramp-step-2"></div>
          </div>
          <div class="ramp-col">
            <span class="ramp-num">100</span>
            <div class="ramp-bar ramp-step-3"></div>
          </div>
          <div class="ramp-col">
            <span class="ramp-num">200</span>
            <div class="ramp-bar ramp-step-4"></div>
          </div>
          <div class="ramp-col">
            <span class="ramp-num">320</span>
            <div class="ramp-bar ramp-step-5"></div>
          </div>
          <div class="ramp-col">
            <span class="ramp-num" style="color: #94a3b8;">500</span>
            <div class="ramp-bar ramp-step-6-dashed"></div>
          </div>
        </div>

        <p class="ramp-caption">
          Stops automatically when error rate passes 5% or p95 passes 5 s. Scales to 10,000
          users on distributed runners.
        </p>
      </div>

      <!-- Runners Card -->
      <div class="ui-card runners-card">
        <div class="card-title-row">
          <div class="card-title">Runners</div>
          <div class="card-subtitle">distributed load</div>
        </div>

        <div class="runners-list">
          <div v-for="r in runners" :key="r.id" class="runner-item">
            <div class="runner-left">
              <span class="runner-dot">●</span>
              <div class="runner-details">
                <div class="runner-id">{{ r.id }}</div>
                <div class="runner-spec">{{ r.spec }}</div>
              </div>
            </div>
            <span class="badge-idle">{{ r.status }}</span>
          </div>
        </div>
      </div>

      <!-- Pre-flight Card -->
      <div class="ui-card preflight-card">
        <div class="card-title-row">
          <div class="card-title">Pre-flight</div>
          <div class="card-subtitle">runs before load starts</div>
        </div>

        <div class="preflight-list">
          <div v-for="(pf, pfIdx) in preflightItems" :key="pfIdx" class="preflight-item">
            <div class="preflight-left">
              <span
                class="square-indicator"
                :class="pf.type === 'ok' ? 'sq-green' : 'sq-orange'"
              ></span>
              <span class="preflight-text">{{ pf.text }}</span>
            </div>
            <span
              :class="pf.status === 'OK' ? 'badge-verified' : 'badge-review'"
              style="padding: 1px 6px; font-size: 9px;"
            >
              {{ pf.status }}
            </span>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.scenarios-page {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

.scenarios-top-grid {
  display: grid;
  grid-template-columns: 1.1fr 1.6fr;
  gap: 16px;
}

.prompt-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.prompt-textarea {
  width: 100%;
  padding: 10px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12px;
  line-height: 1.45;
  color: #1e293b;
  resize: vertical;
  background-color: #ffffff;
  outline: none;
}

.prompt-textarea:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
}

.prompt-actions {
  display: flex;
  gap: 8px;
  margin: 12px 0 8px 0;
}

.prompt-caption {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.4;
  border-top: 1px solid #f1f5f9;
  padding-top: 10px;
}

/* Scenario Built Table */
.built-card {
  overflow-x: auto;
}

.scenario-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 11px;
}

.scenario-table th {
  padding: 8px 6px;
  font-weight: 600;
  color: #64748b;
  border-bottom: 1px solid #e2e8f0;
  text-align: left;
}

.scenario-table td {
  padding: 10px 6px;
  border-bottom: 1px solid #f1f5f9;
  vertical-align: middle;
}

.role-cell {
  font-weight: 600;
  color: #1e293b;
}

.users-cell {
  font-weight: 600;
  color: #334155;
}

.flow-pills-row {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 3px;
}

.flow-sub {
  font-size: 10px;
  color: #64748b;
  margin-top: 4px;
}

.data-cell {
  color: #475569;
}

.think-cell {
  color: #475569;
  white-space: nowrap;
}

/* Bottom Grid */
.scenarios-bottom-grid {
  display: grid;
  grid-template-columns: 1.1fr 1fr 1fr;
  gap: 16px;
}

.load-ramp-card {
  display: flex;
  flex-direction: column;
  justify-content: space-between;
}

.ramp-graphic {
  display: flex;
  align-items: flex-end;
  justify-content: space-between;
  height: 90px;
  padding: 8px 10px 0 10px;
  gap: 8px;
}

.ramp-col {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 4px;
  flex: 1;
}

.ramp-num {
  font-size: 10px;
  font-weight: 600;
  color: #64748b;
}

.ramp-bar {
  width: 100%;
  background-color: #3b82f6;
  border-radius: 2px 2px 0 0;
}

.ramp-step-1 { height: 12px; }
.ramp-step-2 { height: 24px; }
.ramp-step-3 { height: 38px; }
.ramp-step-4 { height: 52px; }
.ramp-step-5 { height: 68px; }
.ramp-step-6-dashed {
  height: 82px;
  background-color: #f8fafc;
  border: 1px dashed #94a3b8;
}

.ramp-caption {
  font-size: 10px;
  color: #94a3b8;
  line-height: 1.35;
  margin-top: 12px;
  border-top: 1px solid #f1f5f9;
  padding-top: 8px;
}

/* Runners Card */
.runners-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}

.runner-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 10px;
  border: 1px solid #f1f5f9;
  border-radius: 6px;
  background-color: #fafbfc;
}

.runner-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.runner-dot {
  color: #10b981;
  font-size: 12px;
}

.runner-id {
  font-size: 12px;
  font-weight: 600;
  color: #1e293b;
}

.runner-spec {
  font-size: 10px;
  color: #64748b;
}

/* Pre-flight Card */
.preflight-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}

.preflight-item {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 4px 0;
  border-bottom: 1px solid #f8fafc;
}

.preflight-left {
  display: flex;
  align-items: center;
  gap: 8px;
}

.preflight-text {
  font-size: 11px;
  color: #334155;
}
</style>
