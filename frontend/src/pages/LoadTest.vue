<script setup>
import { ref, computed, onMounted, onUnmounted } from 'vue'
import { useRoute, useRouter } from 'vue-router'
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
  Database,
  ArrowRight,
  ArrowLeft,
  Check,
  Download,
  ExternalLink,
  Copy,
  RefreshCw,
  Search,
  Sliders,
  Send,
  HelpCircle
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

// Active module: 'load_test' | 'discovery' | 'vabt' | 'fleet' | 'slow_query'
const activeModule = ref('load_test')

// Active view in load_test: 'studio' (Configuration) | 'results' (Live JMeter Dashboard)
const activeStudioView = ref('studio')

const siteDomain = ref('pp.localhost:8004')
const activeRunId = ref(null)
const isRunning = ref(false)
const statusMessage = ref('')
const errorMessage = ref('')
const pollTimer = ref(null)

// 1. Scenarios / Templates
const templates = ref([
  {
    id: 'sales_order_flow',
    title: 'Sales Order flow',
    desc: 'Create and submit Sales Orders with customer lookup.',
    requestsCount: '4 requests',
    thread_group: {
      virtual_users: 100,
      ramp_up_sec: 60,
      duration_sec: 300,
      think_time_sec: 1.0,
      concurrency_profile: 'Stepped',
      iterations: 2
    },
    samplers: [
      { id: 1, name: 'Auth Verification', method: 'GET', endpoint: '/api/method/frappe.auth.get_logged_user', extract: '—', expect: 200 },
      { id: 2, name: 'Customer Lookup', method: 'GET', endpoint: '/api/resource/Customer/{{customer}}', extract: '—', expect: 200 },
      { id: 3, name: 'Create Sales Order', method: 'POST', endpoint: '/api/resource/Sales Order', extract: 'data.name → so_name', expect: 200 },
      { id: 4, name: 'Submit Sales Order', method: 'POST', endpoint: '/api/method/frappe.client.submit', extract: '—', expect: 200 },
    ]
  },
  {
    id: 'document_burst',
    title: 'Document create burst',
    desc: 'Many users saving the same DocType at once. Finds naming-series and row locks.',
    requestsCount: '1 request',
    thread_group: {
      virtual_users: 50,
      ramp_up_sec: 10,
      duration_sec: 45,
      think_time_sec: 0.5,
      concurrency_profile: 'Linear',
      iterations: 2
    },
    samplers: [
      { id: 1, name: 'Concurrent Order Insert', method: 'POST', endpoint: '/api/resource/Sales Order', extract: 'data.name → so_name', expect: 200 },
    ]
  },
  {
    id: 'read_benchmark',
    title: 'Read benchmark',
    desc: 'List and get calls on Items and Customers. Measures read throughput.',
    requestsCount: '2 requests',
    thread_group: {
      virtual_users: 30,
      ramp_up_sec: 5,
      duration_sec: 60,
      think_time_sec: 0.2,
      concurrency_profile: 'Constant',
      iterations: 5
    },
    samplers: [
      { id: 1, name: 'List Items API', method: 'GET', endpoint: '/api/resource/Item?limit=20', extract: '—', expect: 200 },
      { id: 2, name: 'List Customers API', method: 'GET', endpoint: '/api/resource/Customer?limit=20', extract: '—', expect: 200 },
    ]
  }
])
const selectedTemplateId = ref('sales_order_flow')

// 2. Active Test Plan
const testPlan = ref({
  title: 'ERPNext Sales Order Concurrency Flow',
  connection_name: 'Local Bench (pp.localhost)',
  thread_group: {
    virtual_users: 100,
    ramp_up_sec: 60,
    duration_sec: 300,
    iterations: 2,
    think_time_sec: 1.0,
    concurrency_profile: 'Stepped',
  },
  samplers: JSON.parse(JSON.stringify(templates.value[0].samplers)),
})

// 3. Execution Telemetry State
const telemetry = ref({
  status: 'Ready',
  elapsed_sec: 0,
  total_samples: 0,
  active_vus: 0,
  max_vus: 100,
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

const selectedResultsTab = ref('aggregate') // 'aggregate' | 'tree' | 'diagnostics'
const selectedSample = ref(null)
const sampleViewMode = ref('response') // 'request' | 'response'

// Pass Criteria
const passCriteria = ref({
  p95_ms: 1000,
  error_pct: 1.0,
  lock_wait_sec: 2.0,
})
const showPassCriteriaModal = ref(false)

// Modals
const showAIPromptModal = ref(false)
const aiPromptInput = ref('Simulate 50 virtual users creating Sales Orders with 2s think time and 5s ramp-up')
const isGeneratingAI = ref(false)

const showEditRequestModal = ref(false)
const editingRequest = ref(null)

// Extra Modules Data
const discoveryData = ref(null)
const isLoadingDiscovery = ref(false)
const vabtResults = ref(null)
const isRunningVABT = ref(false)
const workerFleet = ref([])
const isPingingFleet = ref(false)
const slowQueries = ref([])
const customSql = ref("SELECT name, customer, delivery_date FROM `tabSales Order` WHERE customer = 'Test Customer' LIMIT 20;")
const customExplainResult = ref(null)
const isExplaining = ref(false)

// Quick Presets
const vuPresets = [10, 25, 50, 100, 200, 500]
function setQuickVUs(val) {
  testPlan.value.thread_group.virtual_users = val
}

const currentScenario = computed(() => {
  return templates.value.find(t => t.id === selectedTemplateId.value) || templates.value[0]
})

function selectScenario(t) {
  selectedTemplateId.value = t.id
  testPlan.value.title = `ERPNext ${t.title}`
  if (t.thread_group) {
    testPlan.value.thread_group.virtual_users = t.thread_group.virtual_users || testPlan.value.thread_group.virtual_users
    testPlan.value.thread_group.ramp_up_sec = t.thread_group.ramp_up_sec || testPlan.value.thread_group.ramp_up_sec
    testPlan.value.thread_group.duration_sec = t.thread_group.duration_sec || testPlan.value.thread_group.duration_sec
    testPlan.value.thread_group.think_time_sec = t.thread_group.think_time_sec || testPlan.value.thread_group.think_time_sec
    testPlan.value.thread_group.concurrency_profile = t.thread_group.concurrency_profile || 'Stepped'
    testPlan.value.thread_group.iterations = t.thread_group.iterations || 2
  }
  if (t.samplers && Array.isArray(t.samplers)) {
    testPlan.value.samplers = JSON.parse(JSON.stringify(t.samplers))
  }
}

function setStudioView(view) {
  activeStudioView.value = view
  router.push({ path: '/load-test', query: { ...route.query, view } })
}

function goToReports() {
  router.push('/reports')
}

const totalDurationFormatted = computed(() => {
  const totalSec = (testPlan.value.thread_group.ramp_up_sec || 0) + (testPlan.value.thread_group.duration_sec || 0)
  const min = Math.floor(totalSec / 60)
  const sec = totalSec % 60
  if (min > 0 && sec > 0) return `${min} min ${sec} s`
  if (min > 0) return `${min} min`
  return `${sec} s`
})

const estimatedRequestsFormatted = computed(() => {
  const vus = testPlan.value.thread_group.virtual_users || 100
  const duration = testPlan.value.thread_group.duration_sec || 300
  const think = (testPlan.value.thread_group.think_time_sec || 1) + 0.3
  const reqsPerUser = Math.floor(duration / think) * (testPlan.value.samplers?.length || 4)
  const total = Math.round((vus * reqsPerUser) / 1000) * 1000
  return `≈ ${total.toLocaleString()}`
})

// Execution Handlers
async function handleStartLoadTest() {
  if (isRunning.value) return
  isRunning.value = true
  errorMessage.value = ''
  statusMessage.value = 'Initializing JMeter test engine...'

  try {
    const res = await api.startLoadTest(testPlan.value)
    activeRunId.value = res.run_id
    telemetry.value.status = 'Running'
    selectedSample.value = null
    startPolling(res.run_id)
    setStudioView('results')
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
          aggregate_report: data.aggregate_report || telemetry.value.aggregate_report,
          view_results_tree: data.view_results_tree || telemetry.value.view_results_tree,
        }

        if (data.status === 'Completed' || data.status === 'Stopped' || data.status === 'Failed') {
          isRunning.value = false
          clearInterval(pollTimer.value)
          pollTimer.value = null
          statusMessage.value = `Execution ${data.status.toLowerCase()}. Generated ${telemetry.value.totals.samples} samples.`
        }
      }
    } catch (e) {
      console.warn('Status poll failed', e)
    }
  }, 1200)
}

async function handleSavePlan() {
  try {
    await api.saveLoadTestPlan(testPlan.value)
    alert('Test plan saved successfully.')
  } catch (e) {
    alert('Failed to save plan: ' + e.message)
  }
}

function handleDownloadCSV() {
  if (!activeRunId.value) return
  window.open(`/api/method/perfproof.api.load_test.export_run_csv?run_id=${activeRunId.value}`, '_blank')
}

function handleExportHTML() {
  if (!activeRunId.value) return
  window.open(`/api/method/perfproof.api.load_test.export_run_html?run_id=${activeRunId.value}`, '_blank')
}

// Request Editing
function openEditRequest(req) {
  editingRequest.value = JSON.parse(JSON.stringify(req))
  showEditRequestModal.value = true
}

function saveEditRequest() {
  if (!editingRequest.value) return
  const idx = testPlan.value.samplers.findIndex(s => s.id === editingRequest.value.id)
  if (idx !== -1) {
    testPlan.value.samplers[idx] = { ...editingRequest.value }
  }
  showEditRequestModal.value = false
}

function addRequest() {
  const newId = testPlan.value.samplers.length + 1
  testPlan.value.samplers.push({
    id: newId,
    name: `Request #${newId}`,
    method: 'GET',
    endpoint: '/api/resource/Sales Order?limit=10',
    extract: '—',
    expect: 200
  })
}

function deleteRequest(idx) {
  testPlan.value.samplers.splice(idx, 1)
}

function selectSampleDetail(sample) {
  selectedSample.value = sample
  sampleViewMode.value = 'response'
}

// AI Plan Generation
async function handleGenerateAIPlan() {
  if (!aiPromptInput.value.trim()) return
  isGeneratingAI.value = true
  try {
    const res = await api.generateAIPlan(aiPromptInput.value)
    // Support both direct plan object and wrapped { plan: ... }
    const plan = (res && res.plan) ? res.plan : res
    if (plan && (plan.title || plan.samplers || plan.thread_group)) {
      if (plan.title) testPlan.value.title = plan.title
      if (plan.thread_group) {
        testPlan.value.thread_group.virtual_users = plan.thread_group.virtual_users ?? 50
        testPlan.value.thread_group.ramp_up_sec = plan.thread_group.ramp_up_sec ?? 10
        testPlan.value.thread_group.duration_sec = plan.thread_group.duration_sec ?? 60
        if (plan.thread_group.think_time_sec !== undefined) {
          testPlan.value.thread_group.think_time_sec = plan.thread_group.think_time_sec
        }
        if (plan.thread_group.concurrency_profile) {
          testPlan.value.thread_group.concurrency_profile = plan.thread_group.concurrency_profile
        }
        if (plan.thread_group.iterations) {
          testPlan.value.thread_group.iterations = plan.thread_group.iterations
        }
      }
      if (plan.samplers && Array.isArray(plan.samplers)) {
        testPlan.value.samplers = plan.samplers.map((s, i) => ({
          id: i + 1,
          name: s.name || `Step #${i + 1}`,
          method: s.method || 'GET',
          endpoint: s.endpoint || s.path || '/api/method/ping',
          extract: s.extract_variable || '—',
          expect: s.expected_status || 200,
          payload: typeof s.payload === 'object' ? JSON.stringify(s.payload, null, 2) : (s.payload || '{}'),
          headers: typeof s.headers === 'object' ? JSON.stringify(s.headers, null, 2) : (s.headers || '{"Content-Type": "application/json"}')
        }))
      }

      // Add/update synthesized scenario in the scenario cards
      const cleanTitle = (plan.title || 'Synthesized Plan').replace(/^AI Generated:\s*/i, '')
      const aiTemplate = {
        id: 'ai_synthesized',
        title: cleanTitle,
        desc: `Synthesized from: "${aiPromptInput.value}"`,
        requestsCount: `${testPlan.value.samplers.length} requests`,
        thread_group: { ...testPlan.value.thread_group },
        samplers: JSON.parse(JSON.stringify(testPlan.value.samplers))
      }

      const existingIdx = templates.value.findIndex(t => t.id === 'ai_synthesized')
      if (existingIdx >= 0) {
        templates.value[existingIdx] = aiTemplate
      } else {
        templates.value.unshift(aiTemplate)
      }
      selectedTemplateId.value = 'ai_synthesized'
    }
    showAIPromptModal.value = false
  } catch (e) {
    alert('Plan Generation: ' + e.message)
  } finally {
    isGeneratingAI.value = false
  }
}

// Module Loaders
async function loadDiscovery() {
  isLoadingDiscovery.value = true
  try {
    discoveryData.value = await api.getAPICatalogue()
  } catch (e) {
    console.warn('Discovery error', e)
  } finally {
    isLoadingDiscovery.value = false
  }
}

async function runVABT() {
  isRunningVABT.value = true
  try {
    vabtResults.value = await api.runVABTSuite()
  } catch (e) {
    alert('VABT Suite execution error: ' + e.message)
  } finally {
    isRunningVABT.value = false
  }
}

async function loadFleet() {
  try {
    workerFleet.value = await api.getWorkerNodes()
  } catch (_) {}
}

async function pingFleet() {
  isPingingFleet.value = true
  try {
    for (const w of workerFleet.value) {
      await api.pingWorkerNode(w.node_id)
    }
    await loadFleet()
  } catch (_) {}
  finally {
    isPingingFleet.value = false
  }
}

async function loadSlowQueries() {
  try {
    slowQueries.value = await api.getSlowQueries()
  } catch (_) {}
}

async function runExplain() {
  if (!customSql.value.trim()) return
  isExplaining.value = true
  try {
    customExplainResult.value = await api.explainQuery(customSql.value)
  } catch (e) {
    customExplainResult.value = { success: false, error: e.message }
  } finally {
    isExplaining.value = false
  }
}

function renderEndpointHtml(ep) {
  if (!ep) return ''
  return ep.replace(/(\{\{[^}]+\}\})/g, "<span class='var'>$1</span>")
}

onMounted(async () => {
  if (route.query && route.query.view === 'results') {
    activeStudioView.value = 'results'
  }
  try {
    const list = await api.getLoadTestTemplates()
    if (list && Array.isArray(list) && list.length > 0) {
      templates.value = list.map((t, idx) => ({
        id: t.id || `tpl_${idx}`,
        title: t.title || 'Scenario',
        desc: t.description || '',
        requestsCount: `${t.samplers?.length || 1} requests`,
        thread_group: t.thread_group,
        samplers: (t.samplers || []).map((s, i) => ({
          id: i + 1,
          name: s.name || `Request #${i + 1}`,
          method: s.method || 'GET',
          endpoint: s.endpoint || s.path || '/api/method/ping',
          extract: s.extract_variable || '—',
          expect: s.expected_status || 200
        }))
      }))
      selectScenario(templates.value[0])
    }
  } catch (_) {}

  // Check site name
  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      const active = conns.find(c => c.connection_status === 'Connected') || conns[0]
      if (active && active.site_url) {
        siteDomain.value = active.site_url.replace(/^https?:\/\//, '')
      }
    }
  } catch (_) {}
})

onUnmounted(() => {
  if (pollTimer.value) clearInterval(pollTimer.value)
})
</script>

<template>
  <div class="page-shell">
    <div class="page">
      <!-- Page Header -->
      <div class="page-head">
        <div>
          <h1>{{ activeStudioView === 'results' ? 'Execution Telemetry' : 'Configure load test' }}</h1>
          <p v-if="activeStudioView === 'results'" class="meta-line">
            <span>Run #{{ activeRunId || 24 }}</span>
            <span class="mid">·</span>
            <span class="mono">{{ siteDomain }}</span>
            <span class="mid">·</span>
            <span>{{ testPlan.title }}</span>
            <span class="mid">·</span>
            <span>{{ testPlan.thread_group.virtual_users }} users</span>
          </p>
          <p v-else>Choose a scenario, set the load, review the requests, then start.</p>
        </div>

        <div class="head-actions">
          <button
            v-if="activeStudioView === 'results'"
            type="button"
            class="btn btn-secondary"
            @click="setStudioView('studio')"
          >
            <ArrowLeft :size="14" />
            <span>Back to Studio</span>
          </button>

          <button
            v-if="activeStudioView === 'studio' && (activeRunId || telemetry.aggregate_report.length > 0 || isRunning)"
            type="button"
            class="btn btn-secondary"
            @click="setStudioView('results')"
          >
            <Activity :size="14" />
            <span>View Live Telemetry</span>
          </button>

          <button
            v-if="activeStudioView === 'studio'"
            type="button"
            class="btn btn-secondary"
            @click="handleSavePlan"
          >
            <span>Save as plan</span>
          </button>
        </div>
      </div>

      <!-- Module Tabs -->
      <div style="display: flex; align-items: center; justify-content: space-between;">
        <div class="seg">
          <button
            type="button"
            class="seg-item"
            :class="{ on: activeModule === 'load_test' }"
            @click="activeModule = 'load_test'"
          >
            Load Test & Cockpit
          </button>
          <button
            type="button"
            class="seg-item"
            :class="{ on: activeModule === 'discovery' }"
            @click="activeModule = 'discovery'; loadDiscovery()"
          >
            API Catalogue
          </button>
          <button
            type="button"
            class="seg-item"
            :class="{ on: activeModule === 'vabt' }"
            @click="activeModule = 'vabt'"
          >
            VABT Suite
          </button>
          <button
            type="button"
            class="seg-item"
            :class="{ on: activeModule === 'fleet' }"
            @click="activeModule = 'fleet'; loadFleet()"
          >
            Worker Fleet
          </button>
          <button
            type="button"
            class="seg-item"
            :class="{ on: activeModule === 'slow_query' }"
            @click="activeModule = 'slow_query'; loadSlowQueries()"
          >
            Slow Query Explainer
          </button>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- VIEW A: STUDIO VIEW (Configuration & Concurrency Setup)   -->
      <!-- ======================================================== -->
      <div v-if="activeModule === 'load_test' && activeStudioView === 'studio'" class="grid-main-side">
        <!-- Main Setup Column -->
        <div class="stack">
          <!-- 1. Choose a scenario Card -->
          <section class="card">
            <div class="card-head row">
              <div class="card-title-row">
                <span class="sec-num">1</span>
                <div>
                  <h2>Choose a scenario</h2>
                  <p>What each virtual user will do.</p>
                </div>
              </div>
              <a class="link" @click="showAIPromptModal = true">Build from description</a>
            </div>
            <div class="card-body">
              <div class="rc-grid">
                <div
                  v-for="t in templates"
                  :key="t.id"
                  class="radio-card"
                  :class="{ on: selectedTemplateId === t.id }"
                  @click="selectScenario(t)"
                >
                  <div class="rc-top">
                    <span class="rc-title">{{ t.title }}</span>
                  </div>
                  <p>{{ t.desc }}</p>
                  <span class="rc-meta">{{ t.requestsCount }}</span>
                </div>
              </div>
            </div>
          </section>

          <!-- 2. Set the load Card -->
          <section class="card">
            <div class="card-head row">
              <div class="card-title-row">
                <span class="sec-num">2</span>
                <div>
                  <h2>Set the load</h2>
                  <p>How many users, how fast they join and how long they stay.</p>
                </div>
              </div>
              <span class="badge badge-gray">{{ testPlan.thread_group.concurrency_profile }} profile</span>
            </div>

            <div class="card-body">
              <!-- Single Virtual Users Block: Slider + Number Box + Quick Pick -->
              <div class="vu-block">
                <div class="field">
                  <label>Virtual users</label>
                  <div class="vu-slider-row">
                    <input
                      type="range"
                      min="1"
                      max="500"
                      step="1"
                      v-model.number="testPlan.thread_group.virtual_users"
                      class="vu-range"
                    />
                    <div class="input has-suffix vu-box">
                      <input
                        v-model.number="testPlan.thread_group.virtual_users"
                        type="number"
                        min="1"
                        max="500"
                      />
                      <span class="suffix">users</span>
                    </div>
                  </div>
                </div>

                <div class="vu-presets-row">
                  <span class="vu-presets-label">Quick pick</span>
                  <button
                    v-for="vu in vuPresets"
                    :key="vu"
                    type="button"
                    class="preset-pill"
                    :class="{ on: testPlan.thread_group.virtual_users === vu }"
                    @click="setQuickVUs(vu)"
                  >
                    {{ vu }}
                  </button>
                </div>
              </div>

              <!-- 4 Equal Parameter Input Fields -->
              <div class="form-grid four">
                <div class="field">
                  <label>Ramp-up time</label>
                  <div class="input has-suffix">
                    <input v-model.number="testPlan.thread_group.ramp_up_sec" type="number" min="0" max="300" />
                    <span class="suffix">sec</span>
                  </div>
                  <div class="help">Time to reach all users</div>
                </div>

                <div class="field">
                  <label>Test duration</label>
                  <div class="input has-suffix">
                    <input v-model.number="testPlan.thread_group.duration_sec" type="number" min="5" max="3600" />
                    <span class="suffix">sec</span>
                  </div>
                  <div class="help">Time at full load</div>
                </div>

                <div class="field">
                  <label>Think time</label>
                  <div class="input has-suffix">
                    <input v-model.number="testPlan.thread_group.think_time_sec" type="number" step="0.5" min="0" max="30" />
                    <span class="suffix">sec</span>
                  </div>
                  <div class="help">Pause between requests</div>
                </div>

                <div class="field">
                  <label>Loops per user</label>
                  <div class="input select">
                    <select v-model.number="testPlan.thread_group.iterations">
                      <option :value="1">1 iteration</option>
                      <option :value="2">2 iterations</option>
                      <option :value="5">5 iterations</option>
                      <option :value="10">10 iterations</option>
                    </select>
                    <svg class="ic muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                      <path d="m6 9 6 6 6-6"/>
                    </svg>
                  </div>
                </div>
              </div>

              <!-- Ramp Profile Full Width Select -->
              <div class="form-grid one" style="margin-top: 18px;">
                <div class="field">
                  <label>Ramp profile</label>
                  <div class="input select">
                    <select v-model="testPlan.thread_group.concurrency_profile">
                      <option value="Stepped">Stepped Ramp (Gradual incremental load)</option>
                      <option value="Linear">Linear Ramp (Steady continuous rise)</option>
                      <option value="Constant">Constant Load (Instant full concurrency)</option>
                      <option value="Spike">Spike Burst (Sudden traffic surge)</option>
                    </select>
                    <svg class="ic muted" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                      <path d="m6 9 6 6 6-6"/>
                    </svg>
                  </div>
                </div>
              </div>

              <!-- Mini Active Users Stepped Ramp Visualizer -->
              <div class="chart-wrap">
                <svg width="100%" viewBox="0 0 640 150" class="chart">
                  <line x1="36" x2="632" y1="128.0" y2="128.0" class="g"/>
                  <text x="28" y="132.0" class="ax" text-anchor="end">0</text>
                  <line x1="36" x2="632" y1="69.0" y2="69.0" class="g"/>
                  <text x="28" y="73.0" class="ax" text-anchor="end">{{ Math.round((testPlan.thread_group.virtual_users || 100) / 2) }}</text>
                  <line x1="36" x2="632" y1="10.0" y2="10.0" class="g"/>
                  <text x="28" y="14.0" class="ax" text-anchor="end">{{ testPlan.thread_group.virtual_users || 100 }}</text>

                  <text x="36.0" y="146" class="ax" text-anchor="start">0:00</text>
                  <text x="127.7" y="146" class="ax" text-anchor="middle">1:00</text>
                  <text x="311.1" y="146" class="ax" text-anchor="middle">3:00</text>
                  <text x="494.5" y="146" class="ax" text-anchor="middle">5:00</text>
                  <text x="632.0" y="146" class="ax" text-anchor="end">{{ totalDurationFormatted }}</text>

                  <path d="M36.0,128.0 L58.9,128.0 L58.9,98.5 L81.8,98.5 L81.8,69.0 L104.8,69.0 L104.8,39.5 L127.7,39.5 L127.7,10.0 L586.2,10.0 L632.0,128.0 L632.0,128.0 Z" class="area"/>
                  <path d="M36.0,128.0 L58.9,128.0 L58.9,98.5 L81.8,98.5 L81.8,69.0 L104.8,69.0 L104.8,39.5 L127.7,39.5 L127.7,10.0 L586.2,10.0 L632.0,128.0" class="line"/>

                  <line x1="127.7" x2="127.7" y1="10" y2="128.0" class="g dash"/>
                  <line x1="586.2" x2="586.2" y1="10" y2="128.0" class="g dash"/>

                  <text x="81.8" y="26.0" class="ann" text-anchor="middle">Ramp-up ({{ testPlan.thread_group.ramp_up_sec }}s)</text>
                  <text x="356.9" y="26.0" class="ann" text-anchor="middle">Hold at {{ testPlan.thread_group.virtual_users || 100 }} users ({{ testPlan.thread_group.duration_sec }}s)</text>
                </svg>
              </div>
            </div>
          </section>

          <!-- 3. Review requests Card -->
          <section class="card">
            <div class="card-head row">
              <div class="card-title-row">
                <span class="sec-num">3</span>
                <div>
                  <h2>Review requests</h2>
                  <p>Each virtual user sends these in order.</p>
                </div>
              </div>
              <button type="button" class="btn btn-secondary btn-sm" @click="addRequest">
                <Plus :size="14" />
                <span>Add request</span>
              </button>
            </div>

            <div style="overflow-x: auto;">
              <table class="table compact">
                <thead>
                  <tr>
                    <th class="w40">#</th>
                    <th class="w72">Method</th>
                    <th>Request</th>
                    <th>Save value</th>
                    <th class="w64">Expect</th>
                    <th class="w72"></th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="(req, idx) in testPlan.samplers" :key="req.id || idx">
                    <td class="muted num">{{ idx + 1 }}</td>
                    <td>
                      <span
                        class="method"
                        :class="req.method === 'POST' ? 'm-post' : (req.method === 'PUT' ? 'm-put' : (req.method === 'DELETE' ? 'm-delete' : 'm-get'))"
                      >
                        {{ req.method }}
                      </span>
                    </td>
                    <td>
                      <div class="t-main">{{ req.name }}</div>
                      <div class="mono ep" v-html="renderEndpointHtml(req.endpoint || req.path)"></div>
                    </td>
                    <td class="small nowrap">
                      <span v-if="req.extract && req.extract !== '—'" class="mono" v-html="renderEndpointHtml(req.extract)"></span>
                      <span v-else class="muted">—</span>
                    </td>
                    <td class="num">{{ req.expect || 200 }}</td>
                    <td class="r nowrap">
                      <button type="button" class="icon-btn" title="Edit request" @click="openEditRequest(req)">
                        <svg class="ic" width="14" height="14" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                          <path d="M4 20h4L19 9l-4-4L4 16z"/>
                        </svg>
                      </button>
                      <button type="button" class="icon-btn" title="Delete request" @click="deleteRequest(idx)">
                        <Trash2 :size="14" />
                      </button>
                    </td>
                  </tr>
                </tbody>
              </table>
            </div>
          </section>
        </div>

        <!-- Side Column: Sticky Run Summary -->
        <div class="stack">
          <section class="card sticky">
            <div class="card-head">
              <h2>Run summary</h2>
            </div>
            <dl class="kv">
              <div>
                <dt>Site</dt>
                <dd class="mono">{{ siteDomain }}</dd>
              </div>
              <div>
                <dt>Scenario</dt>
                <dd>{{ currentScenario.title }}</dd>
              </div>
              <div>
                <dt>Peak users</dt>
                <dd class="num">{{ testPlan.thread_group.virtual_users || 100 }}</dd>
              </div>
              <div>
                <dt>Total duration</dt>
                <dd class="num">{{ totalDurationFormatted }}</dd>
              </div>
              <div>
                <dt>Est. requests</dt>
                <dd class="num">{{ estimatedRequestsFormatted }}</dd>
              </div>
              <div>
                <dt>Load generator</dt>
                <dd>1 worker · local</dd>
              </div>
            </dl>

            <div class="card-sub">Pass criteria</div>
            <dl class="kv tight">
              <div>
                <dt>p95 response time</dt>
                <dd class="num">&lt; {{ passCriteria.p95_ms.toLocaleString() }} ms</dd>
              </div>
              <div>
                <dt>Error rate</dt>
                <dd class="num">&lt; {{ passCriteria.error_pct }}%</dd>
              </div>
              <div>
                <dt>Lock wait</dt>
                <dd class="num">&lt; {{ passCriteria.lock_wait_sec }} s</dd>
              </div>
            </dl>

            <div class="card-foot">
              <p class="help" style="margin-top: 0; margin-bottom: 10px;">
                p95: 95 of every 100 requests finish within this time.
              </p>
              <a class="link small" @click="showPassCriteriaModal = true">Edit pass criteria</a>
            </div>
          </section>
        </div>
      </div>

      <!-- ======================================================== -->
      <!-- VIEW B: LIVE RESULTS COCKPIT (The Duration Table View)   -->
      <!-- ======================================================== -->
      <div v-else-if="activeModule === 'load_test' && activeStudioView === 'results'" class="stack">
        <!-- Live Action Banner Card -->
        <section class="card">
          <div class="card-head row">
            <div style="display: flex; align-items: center; gap: 12px; flex-wrap: wrap;">
              <span
                class="badge"
                :class="isRunning ? 'badge-blue' : 'badge-green'"
              >
                <span class="bdot"></span>
                {{ isRunning ? 'Test running' : 'Execution completed' }}
              </span>
              <span class="mono small muted">Run ID: {{ activeRunId || '—' }}</span>
              <span class="mono small muted">Target: {{ siteDomain }}</span>
            </div>

            <div class="head-actions">
              <button
                v-if="isRunning"
                type="button"
                class="btn btn-danger btn-sm"
                @click="handleStopLoadTest"
              >
                <Square :size="12" />
                <span>Stop test</span>
              </button>
              <button
                v-else
                type="button"
                class="btn btn-secondary btn-sm"
                @click="handleStartLoadTest"
              >
                <RefreshCw :size="12" />
                <span>Re-run test</span>
              </button>
              <button type="button" class="btn btn-secondary btn-sm" @click="handleDownloadCSV">
                <Download :size="12" />
                <span>CSV</span>
              </button>
              <button type="button" class="btn btn-secondary btn-sm" @click="handleExportHTML">
                <ExternalLink :size="12" />
                <span>HTML</span>
              </button>
            </div>
          </div>

          <!-- Live Duration Progress Bar -->
          <div class="card-body" style="padding-top: 14px; padding-bottom: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px;">
              <span style="font-size: 13px; font-weight: 500; color: var(--text);">Executing Concurrent Thread Cycles:</span>
              <span class="num" style="font-size: 13px; color: var(--text-2);">
                <b>{{ telemetry.elapsed_sec }}s</b> elapsed / {{ testPlan.thread_group.duration_sec }}s sustain duration
              </span>
            </div>
            <div style="height: 6px; background: var(--subtle); border-radius: 9999px; overflow: hidden;">
              <div
                :style="{ width: Math.min(100, Math.round((telemetry.elapsed_sec / (testPlan.thread_group.duration_sec || 30)) * 100)) + '%' }"
                style="height: 100%; background: var(--accent); transition: width 0.3s ease;"
              ></div>
            </div>
          </div>
        </section>

        <!-- Metric KPI Row -->
        <div class="kpis">
          <div class="kpi">
            <div class="k-label">Active Virtual Users</div>
            <div class="k-val">{{ telemetry.active_vus }}<span>/ {{ testPlan.thread_group.virtual_users }}</span></div>
            <div class="k-sub">{{ isRunning ? 'Spawning threads' : 'All threads finished' }}</div>
          </div>

          <div class="kpi">
            <div class="k-label">Throughput</div>
            <div class="k-val">{{ telemetry.totals.throughput_rps }}<span>req/s</span></div>
            <div class="k-sub">{{ telemetry.totals.samples.toLocaleString() }} total samples</div>
          </div>

          <div class="kpi">
            <div class="k-label">Average Latency</div>
            <div class="k-val">{{ telemetry.totals.average_ms }}<span>ms</span></div>
            <div class="k-sub">p95: {{ telemetry.totals.p95_ms }} ms · p99: {{ telemetry.totals.p99_ms }} ms</div>
          </div>

          <div class="kpi">
            <div class="k-label">Error Rate</div>
            <div class="k-val" :style="{ color: telemetry.totals.error_pct > 0 ? 'var(--red)' : 'var(--text)' }">
              {{ telemetry.totals.error_pct }}<span>%</span>
            </div>
            <div class="k-sub">{{ telemetry.totals.error_pct === 0 ? '0 HTTP / socket errors' : 'Errors detected' }}</div>
          </div>
        </div>

        <!-- Tab View for Durations & Results Tree -->
        <section class="card">
          <div class="card-head row">
            <div class="seg">
              <button
                type="button"
                class="seg-item"
                :class="{ on: selectedResultsTab === 'aggregate' }"
                @click="selectedResultsTab = 'aggregate'"
              >
                JMeter Aggregate Report
              </button>
              <button
                type="button"
                class="seg-item"
                :class="{ on: selectedResultsTab === 'tree' }"
                @click="selectedResultsTab = 'tree'"
              >
                View Results Tree
                <span v-if="telemetry.view_results_tree.length" class="count" style="margin-left: 4px;">
                  ({{ telemetry.view_results_tree.length }})
                </span>
              </button>
            </div>
          </div>

          <!-- 1. The JMeter Aggregate Report Table View -->
          <div v-if="selectedResultsTab === 'aggregate'">
            <div v-if="telemetry.aggregate_report && telemetry.aggregate_report.length" style="overflow-x: auto;">
              <table class="table">
                <thead>
                  <tr>
                    <th>Label</th>
                    <th class="r"># Samples</th>
                    <th class="r">Average</th>
                    <th class="r">Median</th>
                    <th class="r">90% Line</th>
                    <th class="r">95% Line</th>
                    <th class="r">99% Line</th>
                    <th class="r">Min</th>
                    <th class="r">Max</th>
                    <th class="r">Error %</th>
                    <th class="r">Throughput</th>
                    <th class="r">KB/sec</th>
                  </tr>
                </thead>
                <tbody>
                  <tr v-for="row in telemetry.aggregate_report" :key="row.label">
                    <td style="font-weight: 500;">{{ row.label }}</td>
                    <td class="num r">{{ row.samples }}</td>
                    <td class="num r">{{ row.average_ms }} ms</td>
                    <td class="num r">{{ row.median_ms }} ms</td>
                    <td class="num r">{{ row.p90_ms }} ms</td>
                    <td class="num r">
                      <span
                        class="badge"
                        :class="row.p95_ms > 2000 ? 'badge-red' : (row.p95_ms > 500 ? 'badge-amber' : 'badge-green')"
                      >
                        {{ row.p95_ms }} ms
                      </span>
                    </td>
                    <td class="num r">{{ row.p99_ms }} ms</td>
                    <td class="num r">{{ row.min_ms }} ms</td>
                    <td class="num r">{{ row.max_ms }} ms</td>
                    <td class="num r" :style="{ color: row.error_pct > 0 ? 'var(--red)' : 'var(--green)', fontWeight: 600 }">
                      {{ row.error_pct }}%
                    </td>
                    <td class="num r" style="font-weight: 500;">{{ row.throughput_rps }}/s</td>
                    <td class="num r">{{ row.received_kb_sec }}</td>
                  </tr>

                  <!-- Bold Total Summary Row -->
                  <tr style="background: var(--subtle); font-weight: 600;">
                    <td>TOTAL</td>
                    <td class="num r">{{ telemetry.totals.samples }}</td>
                    <td class="num r">{{ telemetry.totals.average_ms }} ms</td>
                    <td class="num r">{{ telemetry.totals.median_ms }} ms</td>
                    <td class="num r">{{ telemetry.totals.p90_ms }} ms</td>
                    <td class="num r">
                      <span
                        class="badge"
                        :class="telemetry.totals.p95_ms > 2000 ? 'badge-red' : (telemetry.totals.p95_ms > 500 ? 'badge-amber' : 'badge-green')"
                      >
                        {{ telemetry.totals.p95_ms }} ms
                      </span>
                    </td>
                    <td class="num r">{{ telemetry.totals.p99_ms }} ms</td>
                    <td class="num r">{{ telemetry.totals.min_ms }} ms</td>
                    <td class="num r">{{ telemetry.totals.max_ms }} ms</td>
                    <td class="num r" :style="{ color: telemetry.totals.error_pct > 0 ? 'var(--red)' : 'var(--green)' }">
                      {{ telemetry.totals.error_pct }}%
                    </td>
                    <td class="num r">{{ telemetry.totals.throughput_rps }}/s</td>
                    <td class="num r">{{ telemetry.totals.received_kb_sec }}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div v-else class="card-body" style="text-align: center; padding: 48px 20px;">
              <p class="muted">No aggregate telemetry recorded yet. Start a load test to populate duration benchmarks.</p>
            </div>
          </div>

          <!-- 2. View Results Tree -->
          <div v-else-if="selectedResultsTab === 'tree'" style="display: grid; grid-template-columns: 360px minmax(0, 1fr); min-height: 400px;">
            <!-- Samples List Column -->
            <div style="border-right: 1px solid var(--divider); overflow-y: auto; max-height: 480px;">
              <div
                v-for="(s, idx) in telemetry.view_results_tree"
                :key="idx"
                style="padding: 10px 14px; border-bottom: 1px solid var(--divider); cursor: pointer;"
                :style="{ background: selectedSample === s ? 'var(--subtle)' : 'transparent' }"
                @click="selectSampleDetail(s)"
              >
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 2px;">
                  <span class="method" :class="s.method === 'POST' ? 'm-post' : 'm-get'">{{ s.method }}</span>
                  <span class="num small muted">{{ s.latency_ms }} ms</span>
                </div>
                <div class="small" style="font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                  {{ s.label }}
                </div>
                <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
                  <span class="mono small muted">{{ s.time_str || s.timestamp }}</span>
                  <span class="badge" :class="s.status_code === 200 ? 'badge-green' : 'badge-red'">
                    {{ s.status_code }}
                  </span>
                </div>
              </div>
              <div v-if="!telemetry.view_results_tree.length" style="padding: 32px 16px; text-align: center;" class="muted small">
                Waiting for request samples...
              </div>
            </div>

            <!-- Sample Detail Column -->
            <div style="padding: 16px 20px; overflow-y: auto; max-height: 480px; min-width: 0;">
              <div v-if="selectedSample">
                <div style="display: flex; gap: 8px; margin-bottom: 12px;">
                  <button
                    type="button"
                    class="btn btn-secondary btn-sm"
                    :class="{ 'btn-primary': sampleViewMode === 'response' }"
                    @click="sampleViewMode = 'response'"
                  >
                    Response Body
                  </button>
                  <button
                    type="button"
                    class="btn btn-secondary btn-sm"
                    :class="{ 'btn-primary': sampleViewMode === 'request' }"
                    @click="sampleViewMode = 'request'"
                  >
                    Request Payload & Headers
                  </button>
                </div>

                <div v-if="sampleViewMode === 'response'">
                  <div class="small muted" style="margin-bottom: 6px;">HTTP Status: {{ selectedSample.status_code }} · Latency: {{ selectedSample.latency_ms }} ms</div>
                  <div class="code" style="margin: 0; max-height: 320px; overflow-y: auto;">
                    <pre>{{ selectedSample.response_body || 'No response body recorded' }}</pre>
                  </div>
                </div>

                <div v-else>
                  <div class="small muted" style="margin-bottom: 6px;">URL: {{ selectedSample.url || selectedSample.endpoint }}</div>
                  <div class="code" style="margin: 0; max-height: 320px; overflow-y: auto;">
                    <pre>{{ selectedSample.request_headers || selectedSample.payload || 'No request payload' }}</pre>
                  </div>
                </div>
              </div>
              <div v-else style="padding: 64px 20px; text-align: center;" class="muted">
                Select an HTTP request sample on the left to inspect its payload, headers, and response.
              </div>
            </div>
          </div>
        </section>
      </div>

      <!-- ======================================================== -->
      <!-- VIEW C: API CATALOGUE MODULE                             -->
      <!-- ======================================================== -->
      <div v-else-if="activeModule === 'discovery'" class="stack">
        <section class="card">
          <div class="card-head row">
            <div>
              <h2>Discovered REST API Endpoints</h2>
              <p>Automatically scanned DocTypes and callable whitelist API endpoints.</p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" :disabled="isLoadingDiscovery" @click="loadDiscovery">
              <RefreshCw :size="14" :class="{ 'animate-spin': isLoadingDiscovery }" />
              <span>Rescan</span>
            </button>
          </div>
          <div v-if="discoveryData && discoveryData.routes" style="overflow-x: auto;">
            <table class="table">
              <thead>
                <tr>
                  <th>Method</th>
                  <th>Route / Endpoint</th>
                  <th>DocType / Module</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(r, idx) in discoveryData.routes" :key="idx">
                  <td><span class="method m-get">{{ r.method || 'GET' }}</span></td>
                  <td class="mono ep">{{ r.route }}</td>
                  <td>{{ r.doctype || 'System' }}</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="card-body" style="text-align: center; padding: 48px;">
            <p class="muted">Click "Rescan" to introspect the target site's API catalogue.</p>
          </div>
        </section>
      </div>

      <!-- ======================================================== -->
      <!-- VIEW D: VABT FUNCTIONAL SUITE MODULE                     -->
      <!-- ======================================================== -->
      <div v-else-if="activeModule === 'vabt'" class="stack">
        <section class="card">
          <div class="card-head row">
            <div>
              <h2>Validation & Application Boundary Tests (VABT)</h2>
              <p>Automated functional verification across business transaction chains.</p>
            </div>
            <button type="button" class="btn btn-primary btn-sm" :disabled="isRunningVABT" @click="runVABT">
              <Play :size="14" />
              <span>{{ isRunningVABT ? 'Executing tests...' : 'Run VABT Suite' }}</span>
            </button>
          </div>
          <div v-if="vabtResults && vabtResults.tests" style="overflow-x: auto;">
            <table class="table">
              <thead>
                <tr>
                  <th>Test Case</th>
                  <th>DocType</th>
                  <th>Status</th>
                  <th class="r">Duration</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(t, idx) in vabtResults.tests" :key="idx">
                  <td style="font-weight: 500;">{{ t.name }}</td>
                  <td class="mono small">{{ t.doctype }}</td>
                  <td>
                    <span class="badge" :class="t.status === 'PASS' ? 'badge-green' : 'badge-red'">
                      {{ t.status }}
                    </span>
                  </td>
                  <td class="num r">{{ t.duration_ms }} ms</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="card-body" style="text-align: center; padding: 48px;">
            <p class="muted">Run the automated boundary test suite to verify business logic integrity.</p>
          </div>
        </section>
      </div>

      <!-- ======================================================== -->
      <!-- VIEW E: WORKER FLEET MODULE                              -->
      <!-- ======================================================== -->
      <div v-else-if="activeModule === 'fleet'" class="stack">
        <section class="card">
          <div class="card-head row">
            <div>
              <h2>Load Generator Fleet</h2>
              <p>Load generator worker nodes configured for concurrent traffic simulation.</p>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" :disabled="isPingingFleet" @click="pingFleet">
              <RefreshCw :size="14" :class="{ 'animate-spin': isPingingFleet }" />
              <span>Ping nodes</span>
            </button>
          </div>
          <div v-if="workerFleet.length" style="overflow-x: auto;">
            <table class="table">
              <thead>
                <tr>
                  <th>Node ID</th>
                  <th>Host / IP</th>
                  <th>Region</th>
                  <th>Status</th>
                  <th class="r">Latency</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="node in workerFleet" :key="node.node_id">
                  <td style="font-weight: 500;">{{ node.name || node.node_id }}</td>
                  <td class="mono small">{{ node.host || '127.0.0.1' }}</td>
                  <td>{{ node.region || 'Local' }}</td>
                  <td>
                    <span class="badge badge-green"><span class="bdot"></span>Online</span>
                  </td>
                  <td class="num r">{{ node.latency_ms || 2 }} ms</td>
                </tr>
              </tbody>
            </table>
          </div>
          <div v-else class="card-body" style="text-align: center; padding: 48px;">
            <p class="muted">1 local worker node active.</p>
          </div>
        </section>
      </div>

      <!-- ======================================================== -->
      <!-- VIEW F: SLOW QUERY EXPLAINER MODULE                      -->
      <!-- ======================================================== -->
      <div v-else-if="activeModule === 'slow_query'" class="stack">
        <section class="card">
          <div class="card-head">
            <h2>MariaDB EXPLAIN Query Analyzer</h2>
            <p>Inspect query execution plans, full table scans, filesorts, and index coverage.</p>
          </div>
          <div class="card-body">
            <div class="field" style="margin-bottom: 14px;">
              <label>SQL Query to Analyze</label>
              <textarea
                v-model="customSql"
                class="modal-textarea mono"
                style="min-height: 72px; font-size: 13px;"
              ></textarea>
            </div>
            <button type="button" class="btn btn-primary btn-sm" :disabled="isExplaining" @click="runExplain">
              <span>{{ isExplaining ? 'Running EXPLAIN...' : 'Run EXPLAIN Plan' }}</span>
            </button>

            <div v-if="customExplainResult" style="margin-top: 16px;">
              <div v-if="customExplainResult.success" style="overflow-x: auto;">
                <table class="table">
                  <thead>
                    <tr>
                      <th>Table</th>
                      <th>Type</th>
                      <th>Possible Keys</th>
                      <th>Key Used</th>
                      <th class="r">Rows</th>
                      <th>Extra</th>
                    </tr>
                  </thead>
                  <tbody>
                    <tr v-for="(row, idx) in customExplainResult.plan" :key="idx">
                      <td class="mono">{{ row.table }}</td>
                      <td><span class="badge" :class="row.type === 'ALL' ? 'badge-amber' : 'badge-green'">{{ row.type }}</span></td>
                      <td class="mono small muted">{{ row.possible_keys || 'None' }}</td>
                      <td class="mono small">{{ row.key || 'None' }}</td>
                      <td class="num r">{{ row.rows }}</td>
                      <td class="small">{{ row.Extra }}</td>
                    </tr>
                  </tbody>
                </table>
              </div>
              <div v-else class="note" style="border-color: #FECACA; background: var(--red-bg);">
                <span style="color: var(--red);">{{ customExplainResult.error }}</span>
              </div>
            </div>
          </div>
        </section>
      </div>
    </div>

    <!-- Sticky Footer Bar: Step 3 of 4 (Studio View) -->
    <footer v-if="activeModule === 'load_test' && activeStudioView === 'studio'" class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span class="muted">Step 3 of 4</span>
          <span v-if="statusMessage" class="small muted">{{ statusMessage }}</span>
          <span v-if="errorMessage" class="foot-warn">{{ errorMessage }}</span>
        </div>
        <div class="foot-right">
          <button
            type="button"
            class="btn btn-secondary"
            @click="router.push('/prerequisites')"
          >
            <ArrowLeft :size="14" />
            <span>Back</span>
          </button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isRunning"
            @click="handleStartLoadTest"
          >
            <span>Start load test</span>
            <ArrowRight :size="16" />
          </button>
        </div>
      </div>
    </footer>

    <!-- Sticky Footer Bar: Results View -->
    <footer v-else-if="activeModule === 'load_test' && activeStudioView === 'results'" class="footbar">
      <div class="footbar-inner">
        <div class="foot-left">
          <span class="muted">Status: {{ telemetry.status }}</span>
        </div>
        <div class="foot-right">
          <button
            type="button"
            class="btn btn-secondary"
            @click="setStudioView('studio')"
          >
            Configure another test
          </button>
          <button
            type="button"
            class="btn btn-primary"
            @click="goToReports"
          >
            <span>View Go-Live Report</span>
            <ArrowRight :size="16" />
          </button>
        </div>
      </div>
    </footer>

    <!-- ======================================================== -->
    <!-- MODALS                                                   -->
    <!-- ======================================================== -->
    <!-- Build from Description Modal -->
    <div v-if="showAIPromptModal" class="modal-overlay" @click.self="showAIPromptModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>Build scenario from description</h3>
          <button type="button" class="icon-btn" @click="showAIPromptModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <p class="small muted" style="margin-bottom: 12px;">
            Describe the ERPNext workflow, transaction steps, and user scale you want to simulate.
          </p>
          <textarea
            v-model="aiPromptInput"
            class="modal-textarea"
            placeholder="e.g. Simulate 50 virtual users creating Sales Orders with 2s think time"
          ></textarea>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showAIPromptModal = false">Cancel</button>
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isGeneratingAI"
            @click="handleGenerateAIPlan"
          >
            {{ isGeneratingAI ? 'Generating...' : 'Synthesize plan' }}
          </button>
        </div>
      </div>
    </div>

    <!-- Edit Pass Criteria Modal -->
    <div v-if="showPassCriteriaModal" class="modal-overlay" @click.self="showPassCriteriaModal = false">
      <div class="modal-card" style="max-width: 440px;">
        <div class="modal-header">
          <h3>Edit pass criteria</h3>
          <button type="button" class="icon-btn" @click="showPassCriteriaModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid one" style="gap: 14px;">
            <div class="field">
              <label>Target p95 response time</label>
              <div class="input has-suffix">
                <input v-model.number="passCriteria.p95_ms" type="number" />
                <span class="suffix">ms</span>
              </div>
            </div>
            <div class="field">
              <label>Maximum error rate</label>
              <div class="input has-suffix">
                <input v-model.number="passCriteria.error_pct" type="number" step="0.1" />
                <span class="suffix">%</span>
              </div>
            </div>
            <div class="field">
              <label>Maximum row lock wait</label>
              <div class="input has-suffix">
                <input v-model.number="passCriteria.lock_wait_sec" type="number" step="0.5" />
                <span class="suffix">sec</span>
              </div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showPassCriteriaModal = false">Cancel</button>
          <button type="button" class="btn btn-primary" @click="showPassCriteriaModal = false">Save criteria</button>
        </div>
      </div>
    </div>

    <!-- Edit Request Modal -->
    <div v-if="showEditRequestModal && editingRequest" class="modal-overlay" @click.self="showEditRequestModal = false">
      <div class="modal-card">
        <div class="modal-header">
          <h3>Edit HTTP Request #{{ editingRequest.id }}</h3>
          <button type="button" class="icon-btn" @click="showEditRequestModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body">
          <div class="form-grid one" style="gap: 14px;">
            <div class="field">
              <label>HTTP Method</label>
              <div class="input select">
                <select v-model="editingRequest.method">
                  <option value="GET">GET</option>
                  <option value="POST">POST</option>
                  <option value="PUT">PUT</option>
                  <option value="DELETE">DELETE</option>
                </select>
              </div>
            </div>
            <div class="field">
              <label>API Endpoint Path</label>
              <div class="input mono">
                <input v-model="editingRequest.endpoint" />
              </div>
            </div>
            <div class="field">
              <label>Variable Extract Expression</label>
              <div class="input mono">
                <input v-model="editingRequest.extract" placeholder="data.name → so_name" />
              </div>
            </div>
            <div class="field">
              <label>Expected HTTP Status</label>
              <div class="input">
                <input v-model.number="editingRequest.expect" type="number" />
              </div>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showEditRequestModal = false">Cancel</button>
          <button type="button" class="btn btn-primary" @click="saveEditRequest">Save changes</button>
        </div>
      </div>
    </div>
  </div>
</template>
