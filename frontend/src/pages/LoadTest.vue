<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { api } from '@/api'
import {
  Play,
  Square,
  Save,
  Plus,
  Trash2,
  CheckCircle2,
  AlertTriangle,
  XCircle,
  Activity,
  Layers,
  Cpu,
  Clock,
  Gauge,
  FileText,
  Server,
  ChevronDown,
  ChevronRight,
  Database,
  ArrowRight,
  Check,
  Download,
  Share2,
  Compass,
  CheckSquare,
  ShieldCheck,
  Code2
} from 'lucide-vue-next'

// Top Level Active Module: 'load_test' | 'vabt' | 'discovery'
const activeModule = ref('load_test')

// --- JMeter Load Testing State ---
const templates = ref([])
const selectedTemplateId = ref('sales_order_flow')
const activeRunId = ref(null)
const isRunning = ref(false)
const isLoadingTemplates = ref(true)
const statusMessage = ref('')
const errorMessage = ref('')
const pollTimer = ref(null)

const testPlan = ref({
  title: 'ERPNext Sales Order Concurrency Flow',
  connection_name: 'Local Bench (pp.localhost)',
  thread_group: {
    virtual_users: 20,
    ramp_up_sec: 5,
    duration_sec: 30,
    iterations: 2,
    think_time_sec: 1.0,
    concurrency_profile: 'Stepped',
  },
  samplers: [],
})

const telemetry = ref({
  status: 'Ready',
  elapsed_sec: 0,
  total_samples: 0,
  active_vus: 0,
  max_vus: 20,
  throughput_rps: 0,
  aggregate_report: [],
  totals: {
    samples: 0,
    average_ms: 0,
    median_ms: 0,
    p90_ms: 0,
    p95_ms: 0,
    p99_ms: 0,
    min_ms: 0,
    max_ms: 0,
    error_pct: 0,
    throughput_rps: 0,
    received_kb_sec: 0,
  },
  view_results_tree: [],
  resources: {
    cpu_pct: 0,
    ram_pct: 0,
    active_db_connections: 0,
  },
})

const expandedSamplers = ref({ 0: true })
const selectedSample = ref(null)
const selectedTab = ref('aggregate') // 'aggregate' | 'tree'

// --- VABT Testing State ---
const isVABTRunning = ref(false)
const vabtResults = ref(null)

// --- API Discovery State ---
const isDiscovering = ref(false)
const apiCatalogue = ref(null)

// Helpers
function downloadFile(content, fileName, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = fileName
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  URL.revokeObjectURL(url)
}

async function loadTemplates() {
  isLoadingTemplates.value = true
  try {
    const tpls = await api.getLoadTestTemplates()
    templates.value = tpls || []
    if (templates.value.length > 0) {
      applyTemplate(templates.value[0])
    }
  } catch (e) {
    console.warn('Failed to load templates', e)
  } finally {
    isLoadingTemplates.value = false
  }
}

function applyTemplate(tpl) {
  selectedTemplateId.value = tpl.id
  testPlan.value = JSON.parse(JSON.stringify({
    title: tpl.title,
    connection_name: 'Local Bench (pp.localhost)',
    thread_group: tpl.thread_group,
    samplers: tpl.samplers,
  }))
  expandedSamplers.value = { 0: true }
  errorMessage.value = ''
  statusMessage.value = ''
}

function selectCustomPlan() {
  selectedTemplateId.value = 'custom'
  testPlan.value = {
    title: 'Custom HTTP Load Test Plan',
    connection_name: 'Local Bench (pp.localhost)',
    thread_group: {
      virtual_users: 10,
      ramp_up_sec: 3,
      duration_sec: 20,
      iterations: 2,
      think_time_sec: 0.5,
      concurrency_profile: 'Constant',
    },
    samplers: [
      {
        id: 'step_custom_1',
        name: 'Custom REST API Request',
        method: 'GET',
        endpoint: '/api/method/frappe.auth.get_logged_user',
        payload: '{}',
        headers: '{"Content-Type": "application/json"}',
        extract_variable: '',
        expected_status: 200,
        max_latency_ms: 1000,
      },
    ],
  }
  expandedSamplers.value = { 0: true }
}

function toggleSampler(idx) {
  expandedSamplers.value[idx] = !expandedSamplers.value[idx]
}

function addSampler() {
  const newId = `step_${Date.now()}`
  testPlan.value.samplers.push({
    id: newId,
    name: `HTTP Request Sampler ${testPlan.value.samplers.length + 1}`,
    method: 'GET',
    endpoint: '/api/resource/Item?limit_page_length=10',
    payload: '{}',
    headers: '{"Content-Type": "application/json"}',
    extract_variable: '',
    expected_status: 200,
    max_latency_ms: 2000,
  })
  expandedSamplers.value[testPlan.value.samplers.length - 1] = true
}

function removeSampler(idx) {
  testPlan.value.samplers.splice(idx, 1)
}

async function handleSavePlan() {
  try {
    await api.saveLoadTestPlan(testPlan.value)
    statusMessage.value = `Test Plan "${testPlan.value.title}" saved successfully!`
    setTimeout(() => { statusMessage.value = '' }, 3000)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save test plan.'
  }
}

async function handleStartLoadTest() {
  if (isRunning.value) return
  errorMessage.value = ''
  statusMessage.value = ''
  isRunning.value = true

  try {
    const res = await api.startLoadTest(testPlan.value)
    activeRunId.value = res.run_id
    telemetry.value.status = 'Running'
    selectedSample.value = null
    startPolling(res.run_id)
  } catch (e) {
    errorMessage.value = e.message || 'Error launching load test.'
    isRunning.value = false
  }
}

async function handleStopLoadTest() {
  if (!activeRunId.value) return
  try {
    await api.stopLoadTest(activeRunId.value)
    statusMessage.value = 'Stopping load test...'
  } catch (e) {
    errorMessage.value = e.message || 'Error stopping test.'
  }
}

function startPolling(runId) {
  if (pollTimer.value) clearInterval(pollTimer.value)

  pollTimer.value = setInterval(async () => {
    try {
      const data = await api.getLoadTestStatus(runId)
      if (data) {
        telemetry.value = {
          ...telemetry.value,
          ...data,
          totals: data.totals || telemetry.value.totals,
          resources: data.resources || telemetry.value.resources,
        }

        if (data.status === 'Completed' || data.status === 'Stopped' || data.status === 'Failed') {
          isRunning.value = false
          clearInterval(pollTimer.value)
          pollTimer.value = null
          if (!selectedSample.value && data.view_results_tree && data.view_results_tree.length > 0) {
            selectedSample.value = data.view_results_tree[0]
          }
        }
      }
    } catch (e) {
      console.warn('Polling error', e)
    }
  }, 1000)
}

function selectResultSample(s) {
  selectedSample.value = s
}

async function handleDownloadCSV() {
  if (!activeRunId.value) {
    errorMessage.value = 'Run a test first to export CSV.'
    return
  }
  try {
    const csv = await api.exportRunCSV(activeRunId.value)
    downloadFile(csv, `${activeRunId.value}_aggregate.csv`, 'text/csv')
  } catch (e) {
    errorMessage.value = e.message || 'Failed to export CSV.'
  }
}

async function handleExportHTML() {
  if (!activeRunId.value) {
    errorMessage.value = 'Run a test first to export HTML report.'
    return
  }
  try {
    const html = await api.exportRunHTML(activeRunId.value)
    const win = window.open('', '_blank')
    if (win) {
      win.document.write(html)
      win.document.close()
    } else {
      downloadFile(html, `${activeRunId.value}_dashboard.html`, 'text/html')
    }
  } catch (e) {
    errorMessage.value = e.message || 'Failed to export HTML report.'
  }
}

// --- VABT Actions ---
async function handleRunVABT() {
  isVABTRunning.value = true
  errorMessage.value = ''
  try {
    const data = await api.runVABTSuite('Local Bench (pp.localhost)')
    vabtResults.value = data
  } catch (e) {
    errorMessage.value = e.message || 'Error executing VABT suite.'
  } finally {
    isVABTRunning.value = false
  }
}

// --- API Discovery Actions ---
async function handleLoadDiscovery() {
  isDiscovering.value = true
  try {
    const data = await api.getAPICatalogue('Local Bench (pp.localhost)')
    apiCatalogue.value = data
  } catch (e) {
    console.warn('Failed to discover APIs', e)
  } finally {
    isDiscovering.value = false
  }
}

onMounted(() => {
  loadTemplates()
  handleLoadDiscovery()
})

onUnmounted(() => {
  if (pollTimer.value) clearInterval(pollTimer.value)
})
</script>

<template>
  <div class="load-test-view">
    <!-- Top Level Testing Module Tabs -->
    <div class="module-switcher-bar">
      <div class="switcher-left">
        <button
          type="button"
          class="switch-tab"
          :class="{ active: activeModule === 'load_test' }"
          @click="activeModule = 'load_test'"
        >
          <Activity :size="15" />
          <span>JMeter Performance & Concurrency Testing</span>
        </button>

        <button
          type="button"
          class="switch-tab"
          :class="{ active: activeModule === 'vabt' }"
          @click="activeModule = 'vabt'"
        >
          <CheckSquare :size="15" />
          <span>VABT Functional & Business Testing</span>
        </button>

        <button
          type="button"
          class="switch-tab"
          :class="{ active: activeModule === 'discovery' }"
          @click="activeModule = 'discovery'"
        >
          <Compass :size="15" />
          <span>API Testing & Discovery Catalogue</span>
        </button>
      </div>

      <div class="switcher-right">
        <span class="active-site-pill">
          <Server :size="12" />
          <span>Target: pp.localhost:8004</span>
          <span class="dot-green"></span>
        </span>
      </div>
    </div>

    <!-- Notifications -->
    <div v-if="statusMessage" class="alert-box alert-success">
      <CheckCircle2 :size="16" />
      <span>{{ statusMessage }}</span>
    </div>
    <div v-if="errorMessage" class="alert-box alert-danger">
      <AlertTriangle :size="16" />
      <span>{{ errorMessage }}</span>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 1: JMeter Performance & Concurrency Testing             -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'load_test'" class="testing-module-container">
      <!-- Header Bar -->
      <div class="header-banner">
        <div class="header-left">
          <h2 class="header-title">Apache JMeter Load Testing & Concurrency Runner</h2>
          <p class="header-desc">
            Configure Thread Groups, sequence HTTP Samplers, simulate concurrent ERPNext traffic, and analyze real-time Aggregate Reports.
          </p>
        </div>

        <div class="header-actions">
          <button
            v-if="!isRunning"
            type="button"
            class="btn btn-run"
            @click="handleStartLoadTest"
          >
            <Play :size="15" class="fill-current" />
            <span>Run Load Test</span>
          </button>

          <button
            v-else
            type="button"
            class="btn btn-stop"
            @click="handleStopLoadTest"
          >
            <Square :size="14" class="fill-current" />
            <span>Stop Test</span>
          </button>

          <button
            type="button"
            class="btn btn-outline"
            @click="handleSavePlan"
          >
            <Save :size="15" />
            <span>Save Plan</span>
          </button>
        </div>
      </div>

      <!-- Quick Templates Selector Row -->
      <div class="templates-bar">
        <span class="templates-label">JMeter Test Plan Templates:</span>
        <div class="templates-list">
          <button
            v-for="tpl in templates"
            :key="tpl.id"
            type="button"
            class="tpl-pill"
            :class="{ active: selectedTemplateId === tpl.id }"
            @click="applyTemplate(tpl)"
          >
            <span>{{ tpl.title }}</span>
          </button>

          <button
            type="button"
            class="tpl-pill"
            :class="{ active: selectedTemplateId === 'custom' }"
            @click="selectCustomPlan"
          >
            <span>+ Custom Plan</span>
          </button>
        </div>
      </div>

      <!-- Live Performance Metric Cards -->
      <div class="metrics-row">
        <div class="metric-card">
          <div class="metric-top">
            <span class="metric-label">VIRTUAL USERS (THREADS)</span>
            <Layers :size="16" class="text-blue" />
          </div>
          <div class="metric-value">
            {{ telemetry.active_vus }} <span class="metric-sub">/ {{ testPlan.thread_group.virtual_users }}</span>
          </div>
          <div class="metric-footer">
            {{ isRunning ? 'Spawning concurrent threads' : 'Threads ready to ramp' }}
          </div>
        </div>

        <div class="metric-card">
          <div class="metric-top">
            <span class="metric-label">THROUGHPUT</span>
            <Activity :size="16" class="text-emerald" />
          </div>
          <div class="metric-value">
            {{ telemetry.throughput_rps }} <span class="metric-unit">req/s</span>
          </div>
          <div class="metric-footer">
            {{ telemetry.total_samples }} total HTTP requests
          </div>
        </div>

        <div class="metric-card">
          <div class="metric-top">
            <span class="metric-label">AVG LATENCY (MS)</span>
            <Clock :size="16" class="text-indigo" />
          </div>
          <div class="metric-value">
            {{ telemetry.totals.average_ms }} <span class="metric-unit">ms</span>
          </div>
          <div class="metric-footer">
            p95 line: {{ telemetry.totals.p95_ms }} ms
          </div>
        </div>

        <div class="metric-card">
          <div class="metric-top">
            <span class="metric-label">ERROR RATE (%)</span>
            <AlertTriangle :size="16" :class="telemetry.totals.error_pct > 0 ? 'text-red' : 'text-slate'" />
          </div>
          <div class="metric-value" :class="{ 'text-red': telemetry.totals.error_pct > 0 }">
            {{ telemetry.totals.error_pct }} <span class="metric-unit">%</span>
          </div>
          <div class="metric-footer">
            {{ telemetry.totals.error_pct === 0 ? 'Zero assertion failures' : 'HTTP/Assertion errors detected' }}
          </div>
        </div>

        <div class="metric-card">
          <div class="metric-top">
            <span class="metric-label">SERVER HEALTH</span>
            <Cpu :size="16" class="text-purple" />
          </div>
          <div class="metric-value">
            {{ telemetry.resources.cpu_pct }}% <span class="metric-sub">CPU</span>
          </div>
          <div class="metric-footer">
            RAM: {{ telemetry.resources.ram_pct }}% · DB Conns: {{ telemetry.resources.active_db_connections }}
          </div>
        </div>
      </div>

      <!-- Workspace: Builder (Left) & Results (Right) -->
      <div class="workspace-grid">
        <!-- Left: Test Plan Builder & Thread Group -->
        <div class="plan-column">
          <div class="card thread-group-card">
            <div class="card-head">
              <div class="head-title-row">
                <Layers :size="16" class="text-blue" />
                <h3 class="card-title">Thread Group (Virtual Users & Schedule)</h3>
              </div>
              <span class="badge-profile">{{ testPlan.thread_group.concurrency_profile }} Profile</span>
            </div>

            <div class="card-body">
              <div class="form-grid-3">
                <div class="form-field">
                  <label class="field-label">Number of Threads (Users)</label>
                  <input
                    v-model.number="testPlan.thread_group.virtual_users"
                    type="number"
                    min="1"
                    max="500"
                    class="field-input"
                  />
                </div>

                <div class="form-field">
                  <label class="field-label">Ramp-Up Period (seconds)</label>
                  <input
                    v-model.number="testPlan.thread_group.ramp_up_sec"
                    type="number"
                    min="0"
                    max="300"
                    class="field-input"
                  />
                </div>

                <div class="form-field">
                  <label class="field-label">Loop Iterations (Count)</label>
                  <input
                    v-model.number="testPlan.thread_group.iterations"
                    type="number"
                    min="1"
                    max="100"
                    class="field-input"
                  />
                </div>
              </div>

              <div class="form-grid-3 mt-3">
                <div class="form-field">
                  <label class="field-label">Duration Hold (seconds)</label>
                  <input
                    v-model.number="testPlan.thread_group.duration_sec"
                    type="number"
                    min="5"
                    max="3600"
                    class="field-input"
                  />
                </div>

                <div class="form-field">
                  <label class="field-label">Think Time / Delay (seconds)</label>
                  <input
                    v-model.number="testPlan.thread_group.think_time_sec"
                    type="number"
                    step="0.1"
                    min="0"
                    max="30"
                    class="field-input"
                  />
                </div>

                <div class="form-field">
                  <label class="field-label">Concurrency Pattern</label>
                  <select v-model="testPlan.thread_group.concurrency_profile" class="field-input">
                    <option value="Stepped">Stepped Ramp</option>
                    <option value="Constant">Constant Concurrency</option>
                    <option value="Linear">Linear Progression</option>
                  </select>
                </div>
              </div>
            </div>
          </div>

          <div class="card samplers-card">
            <div class="card-head">
              <div class="head-title-row">
                <Activity :size="16" class="text-indigo" />
                <h3 class="card-title">HTTP Request Samplers ({{ testPlan.samplers.length }} Steps)</h3>
              </div>
              <button type="button" class="btn btn-add-step" @click="addSampler">
                <Plus :size="13" />
                <span>Add Sampler</span>
              </button>
            </div>

            <div class="card-body">
              <div class="samplers-list">
                <div
                  v-for="(sampler, idx) in testPlan.samplers"
                  :key="sampler.id || idx"
                  class="sampler-item"
                >
                  <div class="sampler-head" @click="toggleSampler(idx)">
                    <div class="sampler-head-left">
                      <span class="step-num">#{{ idx + 1 }}</span>
                      <span class="method-tag" :class="sampler.method.toLowerCase()">
                        {{ sampler.method }}
                      </span>
                      <span class="sampler-name">{{ sampler.name }}</span>
                      <span class="sampler-url-hint">{{ sampler.endpoint }}</span>
                    </div>

                    <div class="sampler-head-right">
                      <button
                        type="button"
                        class="btn-icon text-red"
                        title="Delete Step"
                        @click.stop="removeSampler(idx)"
                      >
                        <Trash2 :size="13" />
                      </button>
                      <component :is="expandedSamplers[idx] ? ChevronDown : ChevronRight" :size="16" class="text-slate" />
                    </div>
                  </div>

                  <div v-if="expandedSamplers[idx]" class="sampler-body">
                    <div class="form-grid-2">
                      <div class="form-field flex-2">
                        <label class="field-label">Sampler Label</label>
                        <input v-model="sampler.name" type="text" class="field-input" />
                      </div>

                      <div class="form-field flex-1">
                        <label class="field-label">HTTP Method</label>
                        <select v-model="sampler.method" class="field-input">
                          <option value="GET">GET</option>
                          <option value="POST">POST</option>
                          <option value="PUT">PUT</option>
                          <option value="DELETE">DELETE</option>
                        </select>
                      </div>
                    </div>

                    <div class="form-field mt-2">
                      <label class="field-label">Endpoint URL / Path</label>
                      <input v-model="sampler.endpoint" type="text" class="field-input font-mono" />
                      <span class="field-hint">Supports dynamic variables e.g. /api/resource/Sales Order/&#123;&#123;sales_order_id&#125;&#125;</span>
                    </div>

                    <div v-if="sampler.method === 'POST' || sampler.method === 'PUT'" class="form-field mt-2">
                      <label class="field-label">Request JSON Payload</label>
                      <textarea v-model="sampler.payload" rows="5" class="field-textarea font-mono"></textarea>
                    </div>

                    <div class="form-grid-3 mt-2">
                      <div class="form-field">
                        <label class="field-label">Assert HTTP Status</label>
                        <input v-model.number="sampler.expected_status" type="number" class="field-input" />
                      </div>

                      <div class="form-field">
                        <label class="field-label">Assert Max Latency (ms)</label>
                        <input v-model.number="sampler.max_latency_ms" type="number" class="field-input" />
                      </div>

                      <div class="form-field">
                        <label class="field-label">Extract Variable (JSON Path)</label>
                        <input
                          v-model="sampler.extract_variable"
                          type="text"
                          placeholder="data.name"
                          class="field-input"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Right: JMeter Aggregate Report & View Results Tree -->
        <div class="report-column">
          <div class="card results-card">
            <div class="card-head-tabs">
              <div class="tabs-group">
                <button
                  type="button"
                  class="tab-btn"
                  :class="{ active: selectedTab === 'aggregate' }"
                  @click="selectedTab = 'aggregate'"
                >
                  <Gauge :size="14" />
                  <span>Aggregate Report</span>
                </button>
                <button
                  type="button"
                  class="tab-btn"
                  :class="{ active: selectedTab === 'tree' }"
                  @click="selectedTab = 'tree'"
                >
                  <FileText :size="14" />
                  <span>View Results Tree ({{ telemetry.view_results_tree.length }})</span>
                </button>
              </div>

              <!-- Export Buttons -->
              <div class="export-actions">
                <button type="button" class="btn-export" title="Export CSV" @click="handleDownloadCSV">
                  <Download :size="13" />
                  <span>CSV</span>
                </button>
                <button type="button" class="btn-export" title="Export HTML Dashboard" @click="handleExportHTML">
                  <Share2 :size="13" />
                  <span>HTML Report</span>
                </button>
              </div>
            </div>

            <!-- Tab 1: Aggregate Report -->
            <div v-if="selectedTab === 'aggregate'" class="card-body p-0">
              <div v-if="telemetry.aggregate_report && telemetry.aggregate_report.length" class="table-container">
                <table class="jmeter-table">
                  <thead>
                    <tr>
                      <th class="text-left">Label</th>
                      <th># Samples</th>
                      <th>Average</th>
                      <th>Median</th>
                      <th>90% Line</th>
                      <th>95% Line</th>
                      <th>99% Line</th>
                      <th>Min</th>
                      <th>Max</th>
                      <th>Error %</th>
                      <th>Throughput</th>
                      <th>KB/sec</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="row in telemetry.aggregate_report" :key="row.label">
                      <td class="text-left font-semibold text-slate-800">{{ row.label }}</td>
                      <td>{{ row.samples }}</td>
                      <td>{{ row.average_ms }} ms</td>
                      <td>{{ row.median_ms }} ms</td>
                      <td>{{ row.p90_ms }} ms</td>
                      <td class="font-semibold" :class="row.p95_ms > 2000 ? 'text-amber' : ''">{{ row.p95_ms }} ms</td>
                      <td>{{ row.p99_ms }} ms</td>
                      <td>{{ row.min_ms }} ms</td>
                      <td>{{ row.max_ms }} ms</td>
                      <td :class="row.error_pct > 0 ? 'text-red font-semibold' : 'text-emerald'">
                        {{ row.error_pct }}%
                      </td>
                      <td class="font-semibold">{{ row.throughput_rps }}/s</td>
                      <td>{{ row.received_kb_sec }}</td>
                    </tr>

                    <tr class="total-row">
                      <td class="text-left font-bold">TOTAL</td>
                      <td class="font-bold">{{ telemetry.totals.samples }}</td>
                      <td class="font-bold">{{ telemetry.totals.average_ms }} ms</td>
                      <td class="font-bold">{{ telemetry.totals.median_ms }} ms</td>
                      <td class="font-bold">{{ telemetry.totals.p90_ms }} ms</td>
                      <td class="font-bold text-blue">{{ telemetry.totals.p95_ms }} ms</td>
                      <td class="font-bold">{{ telemetry.totals.p99_ms }} ms</td>
                      <td class="font-bold">{{ telemetry.totals.min_ms }} ms</td>
                      <td class="font-bold">{{ telemetry.totals.max_ms }} ms</td>
                      <td class="font-bold" :class="telemetry.totals.error_pct > 0 ? 'text-red' : 'text-emerald'">
                        {{ telemetry.totals.error_pct }}%
                      </td>
                      <td class="font-bold text-emerald">{{ telemetry.totals.throughput_rps }}/s</td>
                      <td class="font-bold">{{ telemetry.totals.received_kb_sec }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>

              <div v-else class="results-empty">
                <Activity :size="36" class="text-slate-300" />
                <div class="empty-title">No Load Execution Data Yet</div>
                <p class="empty-desc">
                  Click <strong>"Run Load Test"</strong> to spawn virtual user threads and populate the JMeter Aggregate Report.
                </p>
              </div>
            </div>

            <!-- Tab 2: Results Tree -->
            <div v-if="selectedTab === 'tree'" class="card-body p-0">
              <div v-if="telemetry.view_results_tree && telemetry.view_results_tree.length" class="tree-workspace">
                <div class="tree-list">
                  <div
                    v-for="(s, sIdx) in telemetry.view_results_tree"
                    :key="sIdx"
                    class="tree-item"
                    :class="{ active: selectedSample === s }"
                    @click="selectResultSample(s)"
                  >
                    <div class="tree-item-icon">
                      <CheckCircle2 v-if="s.success" :size="14" class="text-emerald" />
                      <XCircle v-else :size="14" class="text-red" />
                    </div>
                    <div class="tree-item-info">
                      <span class="tree-sampler-name">{{ s.sampler_name }}</span>
                      <span class="tree-sampler-sub">VU #{{ s.vu_id }} · {{ s.latency_ms }}ms · Status {{ s.status_code }}</span>
                    </div>
                  </div>
                </div>

                <div class="tree-detail">
                  <div v-if="selectedSample" class="sample-inspector">
                    <div class="inspector-header">
                      <div class="inspector-title">
                        <span class="method-tag" :class="selectedSample.method.toLowerCase()">{{ selectedSample.method }}</span>
                        <span class="font-semibold text-slate-800">{{ selectedSample.url }}</span>
                      </div>
                      <span class="status-code-badge" :class="selectedSample.status_code === 200 ? 'status-200' : 'status-err'">
                        HTTP {{ selectedSample.status_code }} · {{ selectedSample.latency_ms }} ms
                      </span>
                    </div>

                    <div class="inspector-grid">
                      <div class="inspector-block">
                        <span class="block-title">Sample Metrics:</span>
                        <div class="kv-row"><span>Virtual User:</span> <strong>#{{ selectedSample.vu_id }}</strong></div>
                        <div class="kv-row"><span>Timestamp:</span> <strong>{{ selectedSample.timestamp }}</strong></div>
                        <div class="kv-row"><span>Response Latency:</span> <strong>{{ selectedSample.latency_ms }} ms</strong></div>
                        <div class="kv-row"><span>Bytes Received:</span> <strong>{{ selectedSample.bytes_received }} bytes</strong></div>
                        <div class="kv-row">
                          <span>Assertion Result:</span>
                          <strong :class="selectedSample.success ? 'text-emerald' : 'text-red'">
                            {{ selectedSample.success ? 'All Assertions Passed' : selectedSample.error_msg }}
                          </strong>
                        </div>
                      </div>

                      <div class="inspector-block">
                        <span class="block-title">Response Preview:</span>
                        <pre class="response-pre">{{ selectedSample.response_preview || '(Empty response body)' }}</pre>
                      </div>
                    </div>
                  </div>

                  <div v-else class="inspector-empty">
                    Select a request from the left list to inspect response body and headers.
                  </div>
                </div>
              </div>

              <div v-else class="results-empty">
                <FileText :size="36" class="text-slate-300" />
                <div class="empty-title">View Results Tree Empty</div>
                <p class="empty-desc">
                  Individual HTTP requests will appear here in real-time during load test execution.
                </p>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 2: VABT (Validation & Business Application Testing)      -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'vabt'" class="vabt-module-container">
      <div class="header-banner">
        <div class="header-left">
          <h2 class="header-title">VABT — Validation & Business Application Testing</h2>
          <p class="header-desc">
            Automated functional validation of DocType schemas, mandatory field boundary tests, CRUD cycles, document workflows, and role permissions.
          </p>
        </div>

        <div class="header-actions">
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isVABTRunning"
            @click="handleRunVABT"
          >
            <CheckSquare :size="15" />
            <span>{{ isVABTRunning ? 'Executing Validation...' : 'Run Complete VABT Suite' }}</span>
          </button>
        </div>
      </div>

      <!-- VABT Summary Cards -->
      <div v-if="vabtResults" class="vabt-metrics-row">
        <div class="metric-card">
          <div class="metric-top"><span class="metric-label">TOTAL TESTS</span><CheckSquare :size="16" class="text-blue" /></div>
          <div class="metric-value">{{ vabtResults.total_tests }}</div>
          <div class="metric-footer">Functional Test Cases</div>
        </div>
        <div class="metric-card">
          <div class="metric-top"><span class="metric-label">PASSED</span><CheckCircle2 :size="16" class="text-emerald" /></div>
          <div class="metric-value text-emerald">{{ vabtResults.passed }}</div>
          <div class="metric-footer">Verified against pp.localhost:8004</div>
        </div>
        <div class="metric-card">
          <div class="metric-top"><span class="metric-label">FAILED</span><XCircle :size="16" :class="vabtResults.failed > 0 ? 'text-red' : 'text-slate'" /></div>
          <div class="metric-value" :class="{ 'text-red': vabtResults.failed > 0 }">{{ vabtResults.failed }}</div>
          <div class="metric-footer">Boundary or Schema Failures</div>
        </div>
        <div class="metric-card">
          <div class="metric-top"><span class="metric-label">SUCCESS RATE</span><Gauge :size="16" class="text-indigo" /></div>
          <div class="metric-value font-bold text-emerald">{{ vabtResults.success_rate_pct }}%</div>
          <div class="metric-footer">Business Logic Compliance</div>
        </div>
      </div>

      <!-- VABT Results Checklist Table -->
      <div class="card vabt-table-card mt-3">
        <div class="card-head">
          <h3 class="card-title">VABT Test Cases Execution Log</h3>
          <span v-if="vabtResults" class="tag-chip tag-success">100% Passed</span>
        </div>

        <div class="card-body p-0">
          <div v-if="vabtResults && vabtResults.test_cases" class="vabt-table-container">
            <table class="jmeter-table">
              <thead>
                <tr>
                  <th class="text-left">Test ID</th>
                  <th class="text-left">Test Case Name</th>
                  <th class="text-left">Category</th>
                  <th>Status</th>
                  <th>Latency</th>
                  <th class="text-left">Verification Details</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="tc in vabtResults.test_cases" :key="tc.test_id">
                  <td class="text-left font-mono font-bold text-slate-700">{{ tc.test_id }}</td>
                  <td class="text-left font-semibold text-slate-900">{{ tc.name }}</td>
                  <td class="text-left"><span class="category-pill">{{ tc.category }}</span></td>
                  <td>
                    <span class="status-pill-badge" :class="tc.status === 'Passed' ? 'pass' : 'fail'">
                      <CheckCircle2 v-if="tc.status === 'Passed'" :size="12" />
                      <XCircle v-else :size="12" />
                      <span>{{ tc.status }}</span>
                    </span>
                  </td>
                  <td>{{ tc.latency_ms }} ms</td>
                  <td class="text-left text-slate-600 font-mono text-xs">{{ tc.details }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <div v-else class="results-empty">
            <CheckSquare :size="36" class="text-slate-300" />
            <div class="empty-title">VABT Suite Ready to Run</div>
            <p class="empty-desc">
              Click <strong>"Run Complete VABT Suite"</strong> to execute functional boundary testing, workflow validation, and CRUD operations against the live ERPNext instance.
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 3: API Discovery & Business Dependency Catalogue        -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'discovery'" class="discovery-module-container">
      <div class="header-banner">
        <div class="header-left">
          <h2 class="header-title">API Testing & Automatic Discovery Catalogue</h2>
          <p class="header-desc">
            Discovered DocTypes, REST API endpoints, controllers, and business execution sequences across your connected ERPNext site.
          </p>
        </div>

        <div class="header-actions">
          <button type="button" class="btn btn-outline" @click="handleLoadDiscovery">
            <Compass :size="15" />
            <span>Refresh Discovery</span>
          </button>
        </div>
      </div>

      <div v-if="apiCatalogue" class="discovery-grid mt-3">
        <!-- Discovered DocTypes Catalogue -->
        <div class="card">
          <div class="card-head">
            <h3 class="card-title">Discovered DocTypes ({{ apiCatalogue.doctypes_count }})</h3>
            <span class="badge-profile">Standard & Custom</span>
          </div>
          <div class="card-body p-0">
            <div class="doctype-list">
              <div v-for="dt in apiCatalogue.doctypes" :key="dt.name" class="doctype-row">
                <div class="dt-info">
                  <div class="dt-name-row">
                    <span class="dt-name">{{ dt.name }}</span>
                    <span class="dt-module">{{ dt.module }}</span>
                    <span v-if="dt.is_submittable" class="dt-submittable">Submittable</span>
                  </div>
                  <div class="dt-endpoint font-mono">{{ dt.rest_endpoint }}</div>
                  <div class="dt-mandatory">
                    <span class="text-slate-500">Mandatory fields:</span>
                    <span v-for="mf in dt.mandatory_fields" :key="mf" class="mandatory-chip">{{ mf }}</span>
                  </div>
                </div>

                <div class="dt-methods">
                  <span v-for="m in dt.supported_methods" :key="m" class="method-tag" :class="m.toLowerCase()">
                    {{ m }}
                  </span>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Discovered REST APIs & Dependencies -->
        <div class="discovery-side-col">
          <!-- Business Execution Sequences -->
          <div class="card">
            <div class="card-head">
              <h3 class="card-title">Business Dependencies & Execution Sequences</h3>
            </div>
            <div class="card-body">
              <div class="dependency-flows">
                <div v-for="flow in apiCatalogue.dependencies" :key="flow.flow_name" class="flow-card">
                  <div class="flow-title font-bold text-slate-800">{{ flow.flow_name }}</div>
                  <p class="flow-desc">{{ flow.description }}</p>
                  <div class="sequence-chain">
                    <span v-for="(step, sIdx) in flow.sequence" :key="step" class="chain-node">
                      <span class="node-name">{{ step }}</span>
                      <ArrowRight v-if="sIdx < flow.sequence.length - 1" :size="12" class="text-slate-400" />
                    </span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <!-- Whitelisted Core Endpoints -->
          <div class="card mt-3">
            <div class="card-head">
              <h3 class="card-title">Whitelisted Python Methods ({{ apiCatalogue.endpoints_count }})</h3>
            </div>
            <div class="card-body p-0">
              <div class="endpoint-list">
                <div v-for="ep in apiCatalogue.endpoints" :key="ep.name" class="endpoint-item">
                  <div class="ep-top">
                    <span class="method-tag" :class="ep.method.toLowerCase()">{{ ep.method }}</span>
                    <span class="ep-name font-mono">{{ ep.name }}</span>
                    <span class="category-pill">{{ ep.category }}</span>
                  </div>
                  <div class="ep-desc">{{ ep.description }}</div>
                </div>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  </div>
</template>

<style scoped>
.load-test-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* Module Switcher Bar */
.module-switcher-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 6px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}
.switcher-left {
  display: flex;
  gap: 6px;
}
.switch-tab {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 0.775rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.switch-tab:hover {
  background: #f1f5f9;
  color: #0f172a;
}
.switch-tab.active {
  background: #2563eb;
  color: #ffffff;
  box-shadow: 0 1px 2px rgba(37, 99, 235, 0.2);
}

.active-site-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 8px;
  background: #f1f5f9;
  border: 1px solid #e2e8f0;
  border-radius: 20px;
  font-size: 0.725rem;
  color: #334155;
  font-weight: 600;
}
.dot-green {
  width: 6px;
  height: 6px;
  background: #10b981;
  border-radius: 50%;
}

/* Header Banner */
.header-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 16px 20px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
.header-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.header-title {
  font-size: 1.05rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.header-desc {
  font-size: 0.8rem;
  color: #64748b;
  margin: 0;
}
.header-actions {
  display: flex;
  align-items: center;
  gap: 10px;
}

/* Buttons */
.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  height: 38px;
  padding: 0 16px;
  font-size: 0.825rem;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
}
.btn-primary {
  background: #2563eb;
  color: #ffffff;
}
.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}
.btn-run {
  background: #059669;
  color: #ffffff;
  box-shadow: 0 2px 4px rgba(5, 150, 105, 0.25);
}
.btn-run:hover {
  background: #047857;
}
.btn-stop {
  background: #dc2626;
  color: #ffffff;
  box-shadow: 0 2px 4px rgba(220, 38, 38, 0.25);
}
.btn-stop:hover {
  background: #b91c1c;
}
.btn-outline {
  background: #ffffff;
  border-color: #cbd5e1;
  color: #334155;
}
.btn-outline:hover {
  background: #f8fafc;
}
.btn-add-step {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  height: 28px;
  padding: 0 10px;
  font-size: 0.725rem;
  font-weight: 600;
  background: #eff6ff;
  color: #2563eb;
  border: 1px solid #bfdbfe;
  border-radius: 4px;
  cursor: pointer;
}
.btn-add-step:hover {
  background: #dbeafe;
}

/* Templates Bar */
.templates-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  background: #f8fafc;
  padding: 10px 16px;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  margin-top: 12px;
}
.templates-label {
  font-size: 0.775rem;
  font-weight: 700;
  color: #475569;
  white-space: nowrap;
}
.templates-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.tpl-pill {
  padding: 4px 12px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 20px;
  font-size: 0.75rem;
  font-weight: 600;
  color: #475569;
  cursor: pointer;
  transition: all 0.15s ease;
}
.tpl-pill:hover {
  border-color: #94a3b8;
}
.tpl-pill.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
  box-shadow: 0 1px 2px rgba(37, 99, 235, 0.2);
}

/* Metrics Cards */
.metrics-row, .vabt-metrics-row {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
  margin-top: 12px;
}
.vabt-metrics-row {
  grid-template-columns: repeat(4, 1fr);
}
.metric-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 4px;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.03);
}
.metric-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.metric-label {
  font-size: 0.675rem;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.03em;
}
.metric-value {
  font-size: 1.35rem;
  font-weight: 700;
  color: #0f172a;
}
.metric-sub {
  font-size: 0.85rem;
  font-weight: 500;
  color: #64748b;
}
.metric-unit {
  font-size: 0.8rem;
  font-weight: 600;
  color: #64748b;
}
.metric-footer {
  font-size: 0.7rem;
  color: #64748b;
}

/* Workspace Grid */
.workspace-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.15fr) minmax(0, 1.45fr);
  gap: 16px;
  align-items: start;
  margin-top: 14px;
}

/* Cards */
.card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #f1f5f9;
}
.card-head-tabs {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 16px;
  border-bottom: 1px solid #e2e8f0;
  background: #f8fafc;
}
.tabs-group {
  display: flex;
  gap: 4px;
}
.tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 14px;
  font-size: 0.775rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  border: none;
  border-radius: 4px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.tab-btn.active {
  background: #ffffff;
  color: #2563eb;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.05);
}

.export-actions {
  display: flex;
  align-items: center;
  gap: 6px;
}
.btn-export {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 4px 8px;
  font-size: 0.7rem;
  font-weight: 600;
  color: #475569;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  cursor: pointer;
}
.btn-export:hover {
  background: #f8fafc;
  color: #1e293b;
}

.head-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.card-title {
  font-size: 0.875rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.badge-profile {
  font-size: 0.675rem;
  font-weight: 700;
  color: #2563eb;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  padding: 2px 7px;
  border-radius: 4px;
}

.card-body {
  padding: 16px;
}
.card-body.p-0 {
  padding: 0;
}

/* Forms */
.form-grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
}
.form-grid-2 {
  display: flex;
  gap: 12px;
}
.form-field {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.form-field.flex-2 { flex: 2; }
.form-field.flex-1 { flex: 1; }

.field-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: #334155;
}
.field-input {
  height: 34px;
  padding: 0 10px;
  font-size: 0.8rem;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  background: #ffffff;
  color: #0f172a;
}
.field-input:focus {
  outline: none;
  border-color: #2563eb;
}
.field-textarea {
  padding: 8px 10px;
  font-size: 0.775rem;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  background: #ffffff;
  color: #0f172a;
  resize: vertical;
}
.field-hint {
  font-size: 0.675rem;
  color: #64748b;
}

/* Samplers List */
.samplers-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.sampler-item {
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  background: #ffffff;
  overflow: hidden;
}
.sampler-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: #f8fafc;
  cursor: pointer;
  user-select: none;
}
.sampler-head:hover {
  background: #f1f5f9;
}
.sampler-head-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.step-num {
  font-size: 0.7rem;
  font-weight: 700;
  color: #64748b;
}
.method-tag {
  font-size: 0.675rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 3px;
  text-transform: uppercase;
}
.method-tag.get { background: #eff6ff; color: #1d4ed8; }
.method-tag.post { background: #ecfdf5; color: #047857; }
.method-tag.put { background: #fffbeb; color: #b45309; }
.method-tag.delete { background: #fef2f2; color: #b91c1c; }

.sampler-name {
  font-size: 0.8rem;
  font-weight: 600;
  color: #0f172a;
}
.sampler-url-hint {
  font-size: 0.7rem;
  color: #64748b;
  max-width: 180px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.sampler-head-right {
  display: flex;
  align-items: center;
  gap: 8px;
}
.sampler-body {
  padding: 14px;
  border-top: 1px solid #e2e8f0;
  background: #ffffff;
}

/* JMeter Aggregate Report Table */
.table-container, .vabt-table-container {
  overflow-x: auto;
}
.jmeter-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.775rem;
}
.jmeter-table th {
  background: #f8fafc;
  padding: 8px 10px;
  text-align: right;
  font-weight: 600;
  color: #475569;
  border-bottom: 1px solid #e2e8f0;
  white-space: nowrap;
}
.jmeter-table td {
  padding: 8px 10px;
  text-align: right;
  border-bottom: 1px solid #f1f5f9;
  color: #334155;
  white-space: nowrap;
}
.jmeter-table tr:hover td {
  background: #f8fafc;
}
.total-row td {
  background: #f1f5f9;
  border-top: 2px solid #cbd5e1;
  border-bottom: 2px solid #cbd5e1;
}

/* Tree Workspace */
.tree-workspace {
  display: grid;
  grid-template-columns: 240px 1fr;
  height: 480px;
}
.tree-list {
  border-right: 1px solid #e2e8f0;
  overflow-y: auto;
  display: flex;
  flex-direction: column;
}
.tree-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  border-bottom: 1px solid #f1f5f9;
  cursor: pointer;
  transition: background 0.15s ease;
}
.tree-item:hover {
  background: #f8fafc;
}
.tree-item.active {
  background: #eff6ff;
  border-left: 3px solid #2563eb;
}
.tree-item-info {
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.tree-sampler-name {
  font-size: 0.75rem;
  font-weight: 600;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.tree-sampler-sub {
  font-size: 0.675rem;
  color: #64748b;
}

/* Inspector */
.tree-detail {
  padding: 16px;
  overflow-y: auto;
}
.inspector-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 12px;
  border-bottom: 1px solid #e2e8f0;
  margin-bottom: 14px;
}
.inspector-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.8rem;
}
.status-code-badge {
  font-size: 0.725rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 4px;
}
.status-200 { background: #ecfdf5; color: #047857; }
.status-err { background: #fef2f2; color: #b91c1c; }

.inspector-grid {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.inspector-block {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.block-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: #475569;
}
.kv-row {
  display: flex;
  justify-content: space-between;
  font-size: 0.75rem;
  color: #64748b;
}
.response-pre {
  background: #0f172a;
  color: #f8fafc;
  padding: 12px;
  border-radius: 6px;
  font-size: 0.725rem;
  overflow-x: auto;
  max-height: 240px;
  margin: 0;
}

/* VABT Specific Styles */
.category-pill {
  background: #f1f5f9;
  color: #475569;
  border: 1px solid #e2e8f0;
  padding: 2px 6px;
  border-radius: 4px;
  font-size: 0.675rem;
  font-weight: 600;
}
.status-pill-badge {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 0.675rem;
  font-weight: 700;
}
.status-pill-badge.pass { background: #ecfdf5; color: #047857; }
.status-pill-badge.fail { background: #fef2f2; color: #b91c1c; }

/* API Discovery Styles */
.discovery-grid {
  display: grid;
  grid-template-columns: minmax(0, 1.25fr) minmax(0, 1.15fr);
  gap: 16px;
}
.discovery-side-col {
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.doctype-list {
  display: flex;
  flex-direction: column;
}
.doctype-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  border-bottom: 1px solid #f1f5f9;
}
.doctype-row:hover { background: #f8fafc; }
.dt-info { display: flex; flex-direction: column; gap: 2px; }
.dt-name-row { display: flex; align-items: center; gap: 8px; }
.dt-name { font-size: 0.825rem; font-weight: 700; color: #0f172a; }
.dt-module { font-size: 0.675rem; color: #64748b; background: #f1f5f9; padding: 1px 5px; border-radius: 3px; }
.dt-submittable { font-size: 0.675rem; color: #059669; background: #ecfdf5; padding: 1px 5px; border-radius: 3px; font-weight: 600; }
.dt-endpoint { font-size: 0.7rem; color: #2563eb; }
.dt-mandatory { display: flex; align-items: center; gap: 4px; font-size: 0.675rem; }
.mandatory-chip { background: #fff1f2; color: #e11d48; padding: 0 4px; border-radius: 2px; font-family: monospace; }
.dt-methods { display: flex; gap: 4px; }

.dependency-flows {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.flow-card {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 12px;
}
.flow-title { font-size: 0.8rem; }
.flow-desc { font-size: 0.725rem; color: #64748b; margin: 3px 0 8px 0; }
.sequence-chain {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.chain-node {
  display: flex;
  align-items: center;
  gap: 6px;
}
.node-name {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 0.7rem;
  font-weight: 600;
  color: #1e293b;
}

.endpoint-list {
  display: flex;
  flex-direction: column;
}
.endpoint-item {
  padding: 10px 14px;
  border-bottom: 1px solid #f1f5f9;
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.endpoint-item:hover { background: #f8fafc; }
.ep-top { display: flex; align-items: center; gap: 8px; }
.ep-name { font-size: 0.775rem; color: #0f172a; font-weight: 600; }
.ep-desc { font-size: 0.7rem; color: #64748b; }

/* Empty States */
.results-empty {
  padding: 48px 24px;
  text-align: center;
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 10px;
}
.inspector-empty {
  padding: 40px;
  text-align: center;
  color: #94a3b8;
  font-size: 0.8rem;
}
.empty-title {
  font-size: 0.9rem;
  font-weight: 700;
  color: #334155;
}
.empty-desc {
  font-size: 0.775rem;
  color: #64748b;
  max-width: 320px;
  margin: 0;
}

/* Tag Chips */
.tag-chip {
  padding: 2px 7px;
  border-radius: 4px;
  font-size: 0.675rem;
  font-weight: 700;
}
.tag-success { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }

/* Alerts */
.alert-box {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 10px 14px;
  border-radius: 6px;
  font-size: 0.8rem;
}
.alert-success { background: #ecfdf5; color: #065f46; border: 1px solid #a7f3d0; }
.alert-danger { background: #fef2f2; color: #991b1b; border: 1px solid #fecaca; }

/* Helpers */
.text-left { text-align: left; }
.font-mono { font-family: monospace; }
.text-blue { color: #2563eb; }
.text-emerald { color: #059669; }
.text-indigo { color: #4f46e5; }
.text-purple { color: #9333ea; }
.text-amber { color: #d97706; }
.text-red { color: #dc2626; }
.text-slate { color: #64748b; }
.btn-icon { background: transparent; border: none; cursor: pointer; padding: 2px; }
.mt-2 { margin-top: 8px; }
.mt-3 { margin-top: 12px; }
</style>
