<script setup>
import { ref, computed, onMounted, onUnmounted, watch } from 'vue'
import { useRoute, useRouter } from 'vue-router'
import { api } from '@/api'
import { addToast, store } from '@/store'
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

function normalizeSampler(s, i = 0) {
  const extractVar = s.extract_variable || ''
  const varName = s.variable_name || ''
  let extractDisplay = s.extract || '—'
  if (extractVar && varName) {
    extractDisplay = `${extractVar} → ${varName}`
  } else if (extractVar) {
    extractDisplay = extractVar
  }
  const expectedStatus = Number(s.expected_status ?? s.expect ?? 200)
  return {
    id: s.id ?? i + 1,
    name: s.name || `Request #${i + 1}`,
    method: (s.method || 'GET').toUpperCase(),
    endpoint: s.endpoint || s.path || '/api/method/ping',
    payload: typeof s.payload === 'object' ? JSON.stringify(s.payload, null, 2) : (s.payload || '{}'),
    headers: typeof s.headers === 'object' ? JSON.stringify(s.headers, null, 2) : (s.headers || '{"Content-Type": "application/json"}'),
    extract_variable: extractVar,
    variable_name: varName,
    extract: extractDisplay,
    expected_status: expectedStatus,
    expect: expectedStatus,
    max_latency_ms: Number(s.max_latency_ms ?? 5000),
    response_contains: s.response_contains || '',
  }
}

// 1. Scenarios / Templates
const templates = ref([
  {
    id: 'sales_order_flow',
    title: 'Sales Order flow',
    desc: 'Create and submit Sales Orders with customer lookup.',
    requestsCount: '4 requests',
    thread_group: {
      virtual_users: 20,
      ramp_up_sec: 5,
      duration_sec: 30,
      think_time_sec: 1.0,
      concurrency_profile: 'Stepped',
      iterations: 2
    },
    samplers: [
      normalizeSampler({ id: 'step_auth', name: 'Auth Verification', method: 'GET', endpoint: '/api/method/frappe.auth.get_logged_user', expected_status: 200 }, 0),
      normalizeSampler({ id: 'step_customer', name: 'Customer Lookup', method: 'GET', endpoint: '/api/resource/Customer/PerfProof Customer 01', expected_status: 200 }, 1),
      normalizeSampler({
        id: 'step_create_so',
        name: 'Create Sales Order',
        method: 'POST',
        endpoint: '/api/resource/Sales Order',
        payload: '{\n  "customer": "PerfProof Customer 01",\n  "company": "PerfProof Test Company",\n  "delivery_date": "2026-12-31",\n  "items": [\n    {\n      "item_code": "PERF-ITEM-001",\n      "qty": 1,\n      "rate": 250.0\n    }\n  ]\n}',
        extract_variable: 'data.name',
        variable_name: 'sales_order_id',
        expected_status: 200
      }, 2),
      normalizeSampler({ id: 'step_verify_so', name: 'Verify Created Sales Order', method: 'GET', endpoint: '/api/resource/Sales Order/{{sales_order_id}}', expected_status: 200 }, 3),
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
const treeFilter = ref('all') // 'all' | 'passed' | 'failed'
const treeSearch = ref('')
const diagnosticsData = ref(null)
const isLoadingDiagnostics = ref(false)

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
    testPlan.value.samplers = t.samplers.map((s, i) => normalizeSampler(s, i))
  }
}

function formatTimeSec(sec) {
  const s = Math.max(0, Math.round(sec))
  const m = Math.floor(s / 60)
  const rem = s % 60
  return `${m}:${String(rem).padStart(2, '0')}`
}

const rampChart = computed(() => {
  const vus = Math.max(1, Number(testPlan.value.thread_group.virtual_users || 20))
  const ramp = Math.max(0, Number(testPlan.value.thread_group.ramp_up_sec || 0))
  const hold = Math.max(1, Number(testPlan.value.thread_group.duration_sec || 30))
  const total = Math.max(1, ramp + hold)
  const profile = (testPlan.value.thread_group.concurrency_profile || 'Stepped').toLowerCase()

  const x0 = 36, x1 = 632, yBot = 128, yTop = 10
  const xFor = (t) => x0 + (t / total) * (x1 - x0)
  const yFor = (u) => yBot - (u / vus) * (yBot - yTop)

  const pts = [[0, 0]]
  if (ramp <= 0 || profile === 'constant') {
    pts.push([0, vus], [total, vus])
  } else if (profile === 'linear') {
    pts.push([ramp, vus], [total, vus])
  } else if (profile === 'spike') {
    const base = Math.max(1, Math.floor(vus * 0.2))
    const tSpike = ramp * 0.5
    pts.push([0, base], [tSpike, base], [tSpike, vus], [total, vus])
  } else {
    const steps = Math.min(5, Math.max(2, vus))
    for (let k = 0; k < steps; k++) {
      const tStart = (k / steps) * ramp
      const tEnd = ((k + 1) / steps) * ramp
      const uVal = Math.min(vus, Math.round(((k + 1) / steps) * vus))
      pts.push([tStart, uVal], [tEnd, uVal])
    }
    pts.push([total, vus])
  }
  pts.push([total, 0])

  const lineCoords = pts.map(([t, u]) => `${xFor(t).toFixed(1)},${yFor(u).toFixed(1)}`)
  const linePath = `M${lineCoords.join(' L')}`
  const areaPath = `${linePath} L${x0.toFixed(1)},${yBot.toFixed(1)} Z`

  return {
    linePath,
    areaPath,
    rampEndX: xFor(profile === 'constant' ? 0 : ramp).toFixed(1),
    rampMidX: xFor((profile === 'constant' ? 0 : ramp) / 2).toFixed(1),
    holdMidX: xFor((profile === 'constant' ? 0 : ramp) + hold / 2).toFixed(1),
    ticks: [
      { x: xFor(0).toFixed(1), label: '0:00', anchor: 'start' },
      { x: xFor(total * 0.25).toFixed(1), label: formatTimeSec(total * 0.25), anchor: 'middle' },
      { x: xFor(total * 0.5).toFixed(1), label: formatTimeSec(total * 0.5), anchor: 'middle' },
      { x: xFor(total * 0.75).toFixed(1), label: formatTimeSec(total * 0.75), anchor: 'middle' },
      { x: xFor(total).toFixed(1), label: formatTimeSec(total), anchor: 'end' },
    ],
    midVUs: Math.round(vus / 2),
    peakVUs: vus,
  }
})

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
  const vus = testPlan.value.thread_group.virtual_users || 20
  const iters = Number(testPlan.value.thread_group.iterations ?? 2)
  const samplerCount = testPlan.value.samplers?.length || 1
  if (iters > 0) {
    return `${(vus * iters * samplerCount).toLocaleString()}`
  }
  const duration = testPlan.value.thread_group.duration_sec || 30
  const think = (testPlan.value.thread_group.think_time_sec || 1) + 0.3
  const reqsPerUser = Math.max(1, Math.floor(duration / think)) * samplerCount
  return `≈ ${(vus * reqsPerUser).toLocaleString()}`
})

const filteredTreeSamples = computed(() => {
  let list = telemetry.value.view_results_tree || []
  if (treeFilter.value === 'passed') {
    list = list.filter(s => s.success)
  } else if (treeFilter.value === 'failed') {
    list = list.filter(s => !s.success)
  }
  const q = treeSearch.value.trim().toLowerCase()
  if (q) {
    list = list.filter(s =>
      `${s.label || s.sampler_name || ''} ${s.url || ''} ${s.status_code || ''} ${s.error_msg || ''}`.toLowerCase().includes(q)
    )
  }
  return list
})

function formatJsonIfPossible(val) {
  if (val === null || val === undefined || val === '') return ''
  if (typeof val === 'object') return JSON.stringify(val, null, 2)
  const str = String(val).trim()
  if (str.startsWith('{') || str.startsWith('[')) {
    try {
      return JSON.stringify(JSON.parse(str), null, 2)
    } catch (_) {
      return str
    }
  }
  return str
}

function copySampleText(text, label) {
  navigator.clipboard.writeText(text || '')
  addToast('ok', `${label} copied`, 'Copied to clipboard.')
}

async function loadDiagnostics() {
  if (!activeRunId.value) return
  isLoadingDiagnostics.value = true
  try {
    diagnosticsData.value = await api.getAIDiagnostics(activeRunId.value)
  } catch (e) {
    diagnosticsData.value = null
  } finally {
    isLoadingDiagnostics.value = false
  }
}

// Execution Handlers
async function launchPlan(planPayload, targetTab = 'aggregate') {
  if (isRunning.value) return
  isRunning.value = true
  errorMessage.value = ''
  diagnosticsData.value = null
  statusMessage.value = 'Initializing JMeter test engine...'

  try {
    const res = await api.startLoadTest(planPayload)
    activeRunId.value = res.run_id
    telemetry.value.status = 'Running'
    selectedSample.value = null
    selectedResultsTab.value = targetTab
    startPolling(res.run_id)
    setStudioView('results')
    addToast('ok', 'Load test started', `Run ${res.run_id} with ${planPayload.thread_group?.virtual_users || 1} virtual user(s).`)
  } catch (e) {
    errorMessage.value = e.message || 'Error launching load test.'
    isRunning.value = false
    addToast('warn', 'Failed to start test', errorMessage.value)
  }
}

async function handleStartLoadTest() {
  await launchPlan(testPlan.value, 'aggregate')
}

async function handleDryRun() {
  const dryPlan = {
    ...JSON.parse(JSON.stringify(testPlan.value)),
    title: `${testPlan.value.title} (1-User Dry Run)`,
    thread_group: {
      ...testPlan.value.thread_group,
      virtual_users: 1,
      ramp_up_sec: 0,
      duration_sec: 30,
      iterations: 1,
      think_time_sec: 0,
      concurrency_profile: 'Constant',
    },
  }
  await launchPlan(dryPlan, 'tree')
}

async function handleStopLoadTest() {
  if (!activeRunId.value) return
  try {
    await api.stopLoadTest(activeRunId.value)
    statusMessage.value = 'Stopping load test...'
    addToast('warn', 'Stopping load test', `Signaled ${activeRunId.value} to stop.`)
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
        if (!selectedSample.value && telemetry.value.view_results_tree.length > 0) {
          selectedSample.value = telemetry.value.view_results_tree[0]
        }

        if (data.status === 'Completed' || data.status === 'Stopped' || data.status === 'Failed') {
          isRunning.value = false
          clearInterval(pollTimer.value)
          pollTimer.value = null
          statusMessage.value = `Execution ${data.status.toLowerCase()}. Generated ${telemetry.value.totals.samples} samples.`
          addToast(
            telemetry.value.totals.error_pct > 0 ? 'warn' : 'ok',
            `Test ${data.status.toLowerCase()}`,
            `${telemetry.value.totals.samples} samples · ${telemetry.value.totals.error_pct}% errors · p95 ${telemetry.value.totals.p95_ms} ms`
          )
          loadDiagnostics()
        }
      }
    } catch (e) {
      console.warn('Status poll failed', e)
    }
  }, 1200)
}

const savedPlans = ref([])
const selectedSavedPlan = ref('')

async function loadSavedPlansList() {
  try {
    const list = await api.listLoadTestPlans()
    if (Array.isArray(list)) savedPlans.value = list
  } catch (_) {}
}

async function handleSelectSavedPlan() {
  if (!selectedSavedPlan.value) return
  try {
    const plan = await api.getLoadTestPlan(selectedSavedPlan.value)
    if (plan) {
      if (plan.title) testPlan.value.title = plan.title
      if (plan.connection_name) testPlan.value.connection_name = plan.connection_name
      if (plan.thread_group) {
        Object.assign(testPlan.value.thread_group, plan.thread_group)
      }
      if (Array.isArray(plan.samplers)) {
        testPlan.value.samplers = plan.samplers.map((s, i) => normalizeSampler(s, i))
      }
      addToast('ok', 'Saved plan loaded', testPlan.value.title)
    }
  } catch (e) {
    addToast('warn', 'Failed to load plan', e.message)
  }
}

async function handleSavePlan() {
  errorMessage.value = ''
  try {
    await api.saveLoadTestPlan(testPlan.value)
    statusMessage.value = 'Test plan saved.'
    addToast('ok', 'Plan saved', testPlan.value.title)
    loadSavedPlansList()
  } catch (e) {
    errorMessage.value = 'Failed to save plan: ' + e.message
    addToast('warn', 'Save failed', e.message)
  }
}

function triggerBlobDownload(content, filename, mimeType) {
  const blob = new Blob([content], { type: mimeType })
  const url = URL.createObjectURL(blob)
  const a = document.createElement('a')
  a.href = url
  a.download = filename
  document.body.appendChild(a)
  a.click()
  document.body.removeChild(a)
  setTimeout(() => URL.revokeObjectURL(url), 1000)
}

async function handleDownloadCSV() {
  if (!activeRunId.value) return
  try {
    const csv = await api.exportRunCSV(activeRunId.value)
    triggerBlobDownload(csv || '', `${activeRunId.value}_aggregate.csv`, 'text/csv;charset=utf-8')
    addToast('ok', 'CSV downloaded', `${activeRunId.value}_aggregate.csv`)
  } catch (e) {
    addToast('warn', 'CSV export failed', e.message)
  }
}

async function handleDownloadJTL() {
  if (!activeRunId.value) return
  try {
    const jtl = await api.exportRunJTL(activeRunId.value)
    triggerBlobDownload(jtl || '', `${activeRunId.value}.jtl`, 'text/csv;charset=utf-8')
    addToast('ok', 'JTL downloaded', `${activeRunId.value}.jtl`)
  } catch (e) {
    addToast('warn', 'JTL export failed', e.message)
  }
}

async function handleExportHTML() {
  if (!activeRunId.value) return
  try {
    const html = await api.exportRunHTML(activeRunId.value)
    const blob = new Blob([html || ''], { type: 'text/html;charset=utf-8' })
    const url = URL.createObjectURL(blob)
    window.open(url, '_blank', 'noopener')
    setTimeout(() => URL.revokeObjectURL(url), 5000)
  } catch (e) {
    addToast('warn', 'HTML export failed', e.message)
  }
}

// Request Editing
function openEditRequest(req) {
  editingRequest.value = normalizeSampler(JSON.parse(JSON.stringify(req)))
  showEditRequestModal.value = true
}

function saveEditRequest() {
  if (!editingRequest.value) return
  const synced = normalizeSampler(editingRequest.value)
  const idx = testPlan.value.samplers.findIndex(s => s.id === synced.id)
  if (idx !== -1) {
    testPlan.value.samplers[idx] = synced
  }
  showEditRequestModal.value = false
}

function addRequest() {
  const newId = testPlan.value.samplers.length + 1
  testPlan.value.samplers.push(normalizeSampler({
    id: newId,
    name: `Request #${newId}`,
    method: 'GET',
    endpoint: '/api/resource/Sales Order?limit=10',
    payload: '{}',
    headers: '{"Content-Type": "application/json"}',
    expected_status: 200,
    max_latency_ms: 5000,
  }, newId - 1))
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
        testPlan.value.samplers = plan.samplers.map((s, i) => normalizeSampler(s, i))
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
    statusMessage.value = `Synthesized plan: ${testPlan.value.title}`
  } catch (e) {
    errorMessage.value = 'Plan generation failed: ' + e.message
  } finally {
    isGeneratingAI.value = false
  }
}

// Module Loaders
async function loadDiscovery() {
  isLoadingDiscovery.value = true
  try {
    discoveryData.value = await api.getAPICatalogue(testPlan.value.connection_name)
  } catch (e) {
    console.warn('Discovery error', e)
  } finally {
    isLoadingDiscovery.value = false
  }
}

async function runVABT() {
  isRunningVABT.value = true
  errorMessage.value = ''
  try {
    vabtResults.value = await api.runVABTSuite(testPlan.value.connection_name)
    addToast(
      vabtResults.value?.failed === 0 ? 'ok' : 'warn',
      'VABT suite finished',
      `${vabtResults.value?.passed || 0}/${vabtResults.value?.total_tests || 0} passed`
    )
  } catch (e) {
    errorMessage.value = 'VABT Suite execution error: ' + e.message
    addToast('warn', 'VABT failed', e.message)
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
      await api.pingWorkerNode(w.id || w.node_id)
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

function syncConnectionFromStore() {
  const list = store.connectionsList || []
  if (!list.length) return
  const active =
    list.find(c => c.name === store.activeConnectionName) ||
    list.find(c => c.connection_status === 'Connected') ||
    list[0]
  if (active) {
    if (active.name) testPlan.value.connection_name = active.name
    if (active.site_url) siteDomain.value = active.site_url.replace(/^https?:\/\//, '')
  }
}

watch(
  () => store.activeConnectionName,
  () => {
    syncConnectionFromStore()
  }
)

watch(
  () => route.query,
  (q) => {
    if (q && q.module && ['discovery', 'vabt', 'fleet', 'slow_query'].includes(String(q.module))) {
      activeModule.value = String(q.module)
      if (activeModule.value === 'discovery') loadDiscovery()
      else if (activeModule.value === 'fleet') loadFleet()
      else if (activeModule.value === 'slow_query') loadSlowQueries()
      return
    }
    activeModule.value = 'load_test'
    if (q && q.view === 'results') {
      activeStudioView.value = 'results'
    } else if (q && q.tab === 'plans') {
      activeStudioView.value = 'studio'
      loadSavedPlansList()
    } else if (!q || (!q.view && !q.module)) {
      activeStudioView.value = 'studio'
    }
  },
  { immediate: true }
)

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
        samplers: (t.samplers || []).map((s, i) => normalizeSampler(s, i))
      }))
      selectScenario(templates.value[0])
    }
  } catch (_) {}

  // Check active connection
  try {
    const conns = await api.listConnections()
    if (conns && conns.length) {
      store.connectionsList = conns
      syncConnectionFromStore()
    }
  } catch (_) {}

  loadSavedPlansList()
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
            <span>{{ activeRunId || '—' }}</span>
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
              <div style="display: flex; align-items: center; gap: 12px;">
                <div v-if="savedPlans.length" class="input select" style="height: 30px; min-width: 170px;">
                  <select v-model="selectedSavedPlan" @change="handleSelectSavedPlan">
                    <option value="">Load saved plan...</option>
                    <option v-for="sp in savedPlans" :key="sp.name" :value="sp.name">{{ sp.title }}</option>
                  </select>
                  <svg class="ic muted" width="12" height="12" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
                    <path d="m6 9 6 6 6-6"/>
                  </svg>
                </div>
                <a class="link" @click="showAIPromptModal = true">Build from description</a>
              </div>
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
                      <option :value="0">Loop for duration</option>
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

              <!-- Dynamic Active Users Ramp Visualizer -->
              <div class="chart-wrap">
                <svg width="100%" viewBox="0 0 640 150" class="chart">
                  <line x1="36" x2="632" y1="128.0" y2="128.0" class="g"/>
                  <text x="28" y="132.0" class="ax" text-anchor="end">0</text>
                  <line x1="36" x2="632" y1="69.0" y2="69.0" class="g"/>
                  <text x="28" y="73.0" class="ax" text-anchor="end">{{ rampChart.midVUs }}</text>
                  <line x1="36" x2="632" y1="10.0" y2="10.0" class="g"/>
                  <text x="28" y="14.0" class="ax" text-anchor="end">{{ rampChart.peakVUs }}</text>

                  <text
                    v-for="(tick, tidx) in rampChart.ticks"
                    :key="tidx"
                    :x="tick.x"
                    y="146"
                    class="ax"
                    :text-anchor="tick.anchor"
                  >{{ tick.label }}</text>

                  <path :d="rampChart.areaPath" class="area"/>
                  <path :d="rampChart.linePath" class="line"/>

                  <line :x1="rampChart.rampEndX" :x2="rampChart.rampEndX" y1="10" y2="128.0" class="g dash"/>

                  <text v-if="testPlan.thread_group.ramp_up_sec > 0 && testPlan.thread_group.concurrency_profile !== 'Constant'" :x="rampChart.rampMidX" y="26.0" class="ann" text-anchor="middle">Ramp ({{ testPlan.thread_group.ramp_up_sec }}s)</text>
                  <text :x="rampChart.holdMidX" y="26.0" class="ann" text-anchor="middle">Hold {{ rampChart.peakVUs }} users ({{ testPlan.thread_group.duration_sec }}s)</text>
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
              <button type="button" class="btn btn-secondary btn-sm" @click="handleDownloadJTL">
                <Download :size="12" />
                <span>JTL</span>
              </button>
              <button type="button" class="btn btn-secondary btn-sm" @click="handleExportHTML">
                <ExternalLink :size="12" />
                <span>HTML</span>
              </button>
            </div>
          </div>

          <!-- Live Duration Progress Bar -->
          <div class="card-body" style="padding-top: 14px; padding-bottom: 14px;">
            <div style="display: flex; justify-content: space-between; align-items: baseline; margin-bottom: 6px; gap: 12px; flex-wrap: wrap;">
              <span style="font-size: 13px; font-weight: 500; color: var(--text); display: inline-flex; align-items: center; gap: 8px;">
                <span v-if="isRunning" class="proc-spinner"></span>
                <span>
                  {{
                    !isRunning
                      ? `Run ${telemetry.status.toLowerCase()} (${telemetry.totals.samples} requests completed)`
                      : (telemetry.elapsed_sec < (testPlan.thread_group.ramp_up_sec || 0)
                        ? `Ramping up virtual users (${telemetry.active_vus}/${testPlan.thread_group.virtual_users} active)...`
                        : `Sustaining concurrency at ${telemetry.active_vus} active user(s)...`)
                  }}
                </span>
              </span>
              <span class="num" style="font-size: 13px; color: var(--text-2);">
                <b>{{ telemetry.elapsed_sec }}s</b> elapsed / {{ (Number(testPlan.thread_group.ramp_up_sec || 0) + Number(testPlan.thread_group.duration_sec || 30)) }}s total window
              </span>
            </div>
            <div class="progress-track">
              <div
                class="progress-fill"
                :style="{ width: (!isRunning ? 100 : Math.min(100, Math.round((telemetry.elapsed_sec / Math.max(1, Number(testPlan.thread_group.ramp_up_sec || 0) + Number(testPlan.thread_group.duration_sec || 30))) * 100))) + '%' }"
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
              <button
                type="button"
                class="seg-item"
                :class="{ on: selectedResultsTab === 'diagnostics' }"
                @click="selectedResultsTab = 'diagnostics'; loadDiagnostics()"
              >
                Diagnostics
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
          <div v-else-if="selectedResultsTab === 'tree'">
            <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; padding: 12px 16px; border-bottom: 1px solid var(--divider); flex-wrap: wrap;">
              <div class="seg seg-sm">
                <button type="button" class="seg-item" :class="{ on: treeFilter === 'all' }" @click="treeFilter = 'all'">All</button>
                <button type="button" class="seg-item" :class="{ on: treeFilter === 'passed' }" @click="treeFilter = 'passed'">Passed</button>
                <button type="button" class="seg-item" :class="{ on: treeFilter === 'failed' }" @click="treeFilter = 'failed'">Failed</button>
              </div>
              <div class="input" style="max-width: 280px; height: 32px;">
                <Search :size="13" class="muted" />
                <input v-model="treeSearch" placeholder="Filter by label, URL or status..." />
              </div>
            </div>
            <div style="display: grid; grid-template-columns: 360px minmax(0, 1fr); min-height: 400px;">
              <!-- Samples List Column -->
              <div style="border-right: 1px solid var(--divider); overflow-y: auto; max-height: 480px;">
                <div
                  v-for="(s, idx) in filteredTreeSamples"
                  :key="idx"
                  style="padding: 10px 14px; border-bottom: 1px solid var(--divider); cursor: pointer;"
                  :style="{ background: selectedSample === s ? 'var(--subtle)' : 'transparent' }"
                  @click="selectSampleDetail(s)"
                >
                  <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 2px;">
                    <span class="method" :class="s.method === 'POST' ? 'm-post' : (s.method === 'PUT' ? 'm-put' : (s.method === 'DELETE' ? 'm-delete' : 'm-get'))">{{ s.method }}</span>
                    <span class="num small muted">{{ s.latency_ms }} ms</span>
                  </div>
                  <div class="small" style="font-weight: 500; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                    {{ s.label || s.sampler_name }}
                  </div>
                  <div style="display: flex; justify-content: space-between; align-items: center; margin-top: 4px;">
                    <span class="mono small muted">{{ s.time_str || s.timestamp }}</span>
                    <span class="badge" :class="s.success ? 'badge-green' : 'badge-red'">
                      {{ s.status_code }}
                    </span>
                  </div>
                  <div v-if="s.error_msg" class="small" style="color: var(--red); margin-top: 2px; white-space: nowrap; overflow: hidden; text-overflow: ellipsis;">
                    {{ s.error_msg }}
                  </div>
                </div>
                <div v-if="!filteredTreeSamples.length" style="padding: 32px 16px; text-align: center;" class="muted small">
                  {{ telemetry.view_results_tree.length ? 'No matching samples.' : 'Waiting for request samples...' }}
                </div>
              </div>

              <!-- Sample Detail Column -->
              <div style="padding: 16px 20px; overflow-y: auto; max-height: 480px; min-width: 0;">
                <div v-if="selectedSample">
                  <div style="display: flex; align-items: center; justify-content: space-between; gap: 8px; margin-bottom: 12px; flex-wrap: wrap;">
                    <div style="display: flex; gap: 8px;">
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
                        Request Payload &amp; Headers
                      </button>
                    </div>
                    <button
                      type="button"
                      class="btn btn-secondary btn-sm"
                      @click="copySampleText(sampleViewMode === 'response' ? formatJsonIfPossible(selectedSample.response_body || selectedSample.response_preview) : formatJsonIfPossible(selectedSample.request_payload || selectedSample.payload), sampleViewMode === 'response' ? 'Response' : 'Payload')"
                    >
                      <Copy :size="12" />
                      <span>Copy</span>
                    </button>
                  </div>

                  <div v-if="sampleViewMode === 'response'">
                    <div class="small muted" style="margin-bottom: 6px;">
                      HTTP Status: {{ selectedSample.status_code }} · Latency: {{ selectedSample.latency_ms }} ms · Bytes: {{ selectedSample.bytes_received || 0 }}
                    </div>
                    <div v-if="selectedSample.error_msg" class="small" style="color: var(--red); margin-bottom: 8px;">
                      Assertion/Error: {{ selectedSample.error_msg }}
                    </div>
                    <div class="code" style="margin: 0; max-height: 340px; overflow-y: auto; align-items: flex-start;">
                      <pre style="white-space: pre-wrap; word-break: break-word; width: 100%;">{{ formatJsonIfPossible(selectedSample.response_body || selectedSample.response_preview) || 'Empty response body' }}</pre>
                    </div>
                  </div>

                  <div v-else>
                    <div class="small muted" style="margin-bottom: 6px; word-break: break-all;">{{ selectedSample.method }} {{ selectedSample.url || selectedSample.endpoint }}</div>
                    <div class="small muted" style="margin-bottom: 4px; font-weight: 600;">Request Headers</div>
                    <div class="code" style="margin: 0 0 10px 0; max-height: 140px; overflow-y: auto; align-items: flex-start;">
                      <pre style="white-space: pre-wrap; word-break: break-word; width: 100%;">{{ selectedSample.request_headers ? JSON.stringify(selectedSample.request_headers, null, 2) : 'No request headers recorded' }}</pre>
                    </div>
                    <div class="small muted" style="margin-bottom: 4px; font-weight: 600;">Request Payload</div>
                    <div class="code" style="margin: 0; max-height: 180px; overflow-y: auto; align-items: flex-start;">
                      <pre style="white-space: pre-wrap; word-break: break-word; width: 100%;">{{ formatJsonIfPossible(selectedSample.request_payload || selectedSample.payload) || '(No request body)' }}</pre>
                    </div>
                  </div>
                </div>
                <div v-else style="padding: 64px 20px; text-align: center;" class="muted">
                  Select an HTTP request sample on the left to inspect its payload, headers, and response.
                </div>
              </div>
            </div>
          </div>

          <!-- 3. Diagnostics Tab -->
          <div v-else-if="selectedResultsTab === 'diagnostics'" class="card-body">
            <div v-if="isLoadingDiagnostics" class="muted small" style="padding: 24px; text-align: center;">
              Analyzing run telemetry...
            </div>
            <div v-else-if="diagnosticsData" class="stack" style="gap: 14px;">
              <div style="display: flex; align-items: center; justify-content: space-between; gap: 12px; flex-wrap: wrap;">
                <span class="badge" :class="diagnosticsData.verdict === 'HEALTHY' ? 'badge-green' : (diagnosticsData.verdict === 'DEGRADED' ? 'badge-amber' : 'badge-red')">
                  <span class="bdot"></span>{{ diagnosticsData.verdict }}
                </span>
                <span class="small muted">{{ diagnosticsData.summary }}</span>
              </div>

              <div v-for="(f, idx) in (diagnosticsData.findings || [])" :key="idx" class="finding" style="padding: 12px 14px; border: 1px solid var(--divider); border-radius: 8px;">
                <div style="display: flex; align-items: center; justify-content: space-between; margin-bottom: 4px;">
                  <strong class="small">{{ f.type }}</strong>
                  <span class="badge" :class="f.severity === 'CRITICAL' ? 'badge-red' : (f.severity === 'WARNING' ? 'badge-amber' : 'badge-gray')">{{ f.severity }}</span>
                </div>
                <p class="small muted">{{ f.message }}</p>
              </div>

              <div v-if="diagnosticsData.recommendations && diagnosticsData.recommendations.length" class="note">
                <div>
                  <strong class="small">Recommendations:</strong>
                  <ul style="margin: 6px 0 0 18px;">
                    <li v-for="(rec, ridx) in diagnosticsData.recommendations" :key="ridx" class="small">{{ rec }}</li>
                  </ul>
                </div>
              </div>
            </div>
            <div v-else class="muted small" style="padding: 24px; text-align: center;">
              Complete a test run to view automated diagnostics.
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
              <RefreshCw :size="14" :class="{ 'pp-spin': isLoadingDiscovery }" />
              <span>{{ isLoadingDiscovery ? 'Scanning...' : 'Rescan' }}</span>
            </button>
          </div>
          <div v-if="isLoadingDiscovery" class="card-body" style="padding: 36px 20px; text-align: center;">
            <div style="display: inline-flex; align-items: center; gap: 10px;">
              <span class="proc-spinner"></span>
              <p class="muted">Introspecting DocTypes, mandatory fields, and REST API endpoints...</p>
            </div>
          </div>
          <div v-else-if="discoveryData && (discoveryData.endpoints?.length || discoveryData.doctypes?.length)" style="overflow-x: auto;">
            <table class="table">
              <thead>
                <tr>
                  <th>Method</th>
                  <th>Route / Endpoint</th>
                  <th>DocType / Category</th>
                  <th>Mandatory Fields</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(ep, idx) in (discoveryData.endpoints || [])" :key="'ep-' + idx">
                  <td><span class="method" :class="ep.method === 'POST' ? 'm-post' : 'm-get'">{{ ep.method || 'GET' }}</span></td>
                  <td class="mono ep">{{ ep.endpoint }}</td>
                  <td>{{ ep.category || 'System' }}</td>
                  <td class="small muted">{{ ep.description || '—' }}</td>
                </tr>
                <tr v-for="(dt, idx) in (discoveryData.doctypes || [])" :key="'dt-' + idx">
                  <td><span class="method m-post">{{ (dt.supported_methods || ['GET']).join(', ') }}</span></td>
                  <td class="mono ep">{{ dt.rest_endpoint }}</td>
                  <td>{{ dt.name }} ({{ dt.module }})</td>
                  <td class="mono small muted">{{ (dt.mandatory_fields || []).join(', ') || '—' }}</td>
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
          <div v-if="isRunningVABT" class="card-body" style="padding: 24px 20px;">
            <div class="proc-panel">
              <div class="proc-head">
                <div class="proc-title">
                  <span class="proc-spinner"></span>
                  <span>Executing 5 functional &amp; boundary validation tests against target site...</span>
                </div>
              </div>
              <div class="small muted">Running: Auth check → Mandatory field rejection → Note CRUD → Sales Order Draft lifecycle → Role permissions</div>
            </div>
          </div>
          <div v-else-if="vabtResults && (vabtResults.test_cases?.length || vabtResults.tests?.length)" style="overflow-x: auto;">
            <table class="table">
              <thead>
                <tr>
                  <th>Test Case</th>
                  <th>Category</th>
                  <th>Status</th>
                  <th>Details</th>
                  <th class="r">Latency</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(t, idx) in (vabtResults.test_cases || vabtResults.tests)" :key="idx">
                  <td style="font-weight: 500;">{{ t.name }}</td>
                  <td class="mono small">{{ t.category || t.doctype || 'Validation' }}</td>
                  <td>
                    <span class="badge" :class="(t.status === 'Passed' || t.status === 'PASS') ? 'badge-green' : 'badge-red'">
                      {{ t.status }}
                    </span>
                  </td>
                  <td class="small muted">{{ t.details || '—' }}</td>
                  <td class="num r">{{ t.latency_ms ?? t.duration_ms ?? 0 }} ms</td>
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
              <RefreshCw :size="14" :class="{ 'pp-spin': isPingingFleet }" />
              <span>{{ isPingingFleet ? 'Pinging...' : 'Ping nodes' }}</span>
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
                <tr v-for="node in workerFleet" :key="node.id || node.node_id">
                  <td style="font-weight: 500;">
                    {{ node.name || node.id }}
                    <span v-if="node.is_simulated" class="badge badge-gray" style="margin-left: 6px;">Simulated</span>
                  </td>
                  <td class="mono small">{{ node.ip || node.host || '127.0.0.1' }}</td>
                  <td>{{ node.region || 'Local' }}</td>
                  <td>
                    <span class="badge" :class="node.status === 'Online' ? 'badge-green' : (node.status === 'Offline' ? 'badge-red' : 'badge-gray')">
                      <span class="bdot"></span>{{ node.status || 'Unknown' }}
                    </span>
                  </td>
                  <td class="num r">{{ node.latency_ms !== null && node.latency_ms !== undefined ? `${node.latency_ms} ms` : '—' }}</td>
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
                <div v-if="customExplainResult.issues && customExplainResult.issues.length" class="note" style="margin-bottom: 12px;">
                  <span>{{ customExplainResult.issues.join(' · ') }}</span>
                </div>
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
                    <tr v-for="(row, idx) in (customExplainResult.explain_plan || customExplainResult.plan || [])" :key="idx">
                      <td class="mono">{{ row.table }}</td>
                      <td><span class="badge" :class="row.type === 'ALL' ? 'badge-amber' : 'badge-green'">{{ row.type }}</span></td>
                      <td class="mono small muted">{{ row.possible_keys || 'None' }}</td>
                      <td class="mono small">{{ row.key || 'None' }}</td>
                      <td class="num r">{{ row.rows }}</td>
                      <td class="small">{{ row.Extra }}</td>
                    </tr>
                  </tbody>
                </table>
                <div v-if="customExplainResult.recommended_index" class="code" style="margin-top: 12px;">
                  <span>{{ customExplainResult.recommended_index }}</span>
                  <button type="button" class="copy-btn" @click="copySampleText(customExplainResult.recommended_index, 'Index DDL')">Copy</button>
                </div>
              </div>
              <div v-else class="note" style="border-color: #FECACA; background: var(--red-bg);">
                <span style="color: var(--red);">{{ customExplainResult.error }}</span>
              </div>
            </div>
          </div>
        </section>

        <section v-if="slowQueries.length" class="card">
          <div class="card-head">
            <h2>Audited ERPNext queries</h2>
            <p>Live EXPLAIN analysis and recommended composite indexes.</p>
          </div>
          <div v-for="q in slowQueries" :key="q.id" class="finding">
            <div class="f-head">
              <div class="f-title">
                <h3>{{ q.title }} <span class="badge badge-gray" style="margin-left: 6px;">{{ q.source || 'Schema Audit' }}</span></h3>
                <p>{{ q.root_cause }}</p>
              </div>
              <button type="button" class="btn btn-secondary btn-sm" @click="customSql = q.sql; runExplain()">EXPLAIN</button>
            </div>
            <div v-if="q.recommended_index" class="code">
              <span>{{ q.recommended_index }}</span>
              <button type="button" class="copy-btn" @click="copySampleText(q.recommended_index, 'Index DDL')">Copy</button>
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
            class="btn btn-secondary"
            :disabled="isRunning"
            title="Send 1 request per step to verify API + payload responses before scaling up"
            @click="handleDryRun"
          >
            <Play :size="14" />
            <span>Dry run (1 user)</span>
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
            :disabled="isGeneratingAI"
            placeholder="e.g. Simulate 50 virtual users creating Sales Orders with 2s think time"
          ></textarea>
          <div v-if="isGeneratingAI" class="proc-panel" style="margin-top: 14px;">
            <div class="proc-title">
              <span class="proc-spinner"></span>
              <span>Introspecting DocType metadata, resolving sample records &amp; building samplers...</span>
            </div>
          </div>
        </div>
        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" :disabled="isGeneratingAI" @click="showAIPromptModal = false">Cancel</button>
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
      <div class="modal-card" style="max-width: 640px;">
        <div class="modal-header">
          <h3>Edit HTTP Request #{{ editingRequest.id }}</h3>
          <button type="button" class="icon-btn" @click="showEditRequestModal = false">
            <svg class="ic" width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="1.75" stroke-linecap="round" stroke-linejoin="round">
              <path d="M18 6 6 18M6 6l12 12"/>
            </svg>
          </button>
        </div>
        <div class="modal-body" style="max-height: 70vh; overflow-y: auto;">
          <div class="form-grid one" style="gap: 12px;">
            <div class="field">
              <label>Sampler Name</label>
              <div class="input">
                <input v-model="editingRequest.name" />
              </div>
            </div>
            <div class="form-grid two" style="gap: 12px;">
              <div class="field">
                <label>HTTP Method</label>
                <div class="input select">
                  <select v-model="editingRequest.method">
                    <option value="GET">GET</option>
                    <option value="POST">POST</option>
                    <option value="PUT">PUT</option>
                    <option value="PATCH">PATCH</option>
                    <option value="DELETE">DELETE</option>
                  </select>
                </div>
              </div>
              <div class="field">
                <label>Expected HTTP Status</label>
                <div class="input">
                  <input v-model.number="editingRequest.expected_status" type="number" />
                </div>
              </div>
            </div>
            <div class="field">
              <label>API Endpoint Path</label>
              <div class="input mono">
                <input v-model="editingRequest.endpoint" />
              </div>
            </div>
            <div class="field">
              <label>Request Payload (JSON)</label>
              <textarea v-model="editingRequest.payload" class="modal-textarea mono" style="min-height: 110px; font-size: 12px;"></textarea>
            </div>
            <div class="field">
              <label>Request Headers (JSON)</label>
              <textarea v-model="editingRequest.headers" class="modal-textarea mono" style="min-height: 64px; font-size: 12px;"></textarea>
            </div>
            <div class="form-grid two" style="gap: 12px;">
              <div class="field">
                <label>Extract JSON Path</label>
                <div class="input mono">
                  <input v-model="editingRequest.extract_variable" placeholder="data.name or data[0].name" />
                </div>
              </div>
              <div class="field">
                <label>Save To Variable</label>
                <div class="input mono">
                  <input v-model="editingRequest.variable_name" placeholder="sales_order_id" />
                </div>
              </div>
            </div>
            <div class="form-grid two" style="gap: 12px;">
              <div class="field">
                <label>Max Latency Assertion (ms)</label>
                <div class="input">
                  <input v-model.number="editingRequest.max_latency_ms" type="number" />
                </div>
              </div>
              <div class="field">
                <label>Response Contains Text (optional)</label>
                <div class="input mono">
                  <input v-model="editingRequest.response_contains" placeholder="Substring assertion" />
                </div>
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
