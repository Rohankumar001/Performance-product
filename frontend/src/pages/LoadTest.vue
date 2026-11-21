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
  ChevronDown,
  ChevronRight,
  Database,
  ArrowRight,
  ArrowLeft,
  Check,
  Download,
  Share2,
  Compass,
  CheckSquare,
  ShieldCheck,
  Code2,
  Sparkles,
  Bot,
  Zap,
  RefreshCw,
  Search,
  Sliders,
  Send,
  HelpCircle,
  ExternalLink,
  Copy,
  Settings,
  Globe
} from 'lucide-vue-next'

const route = useRoute()
const router = useRouter()

// Top Level Active Module: 'load_test' | 'ai_scenario' | 'vabt' | 'discovery'
const activeModule = ref('load_test')

// Sub-view for load_test module: 'studio' (Test Plan Builder) | 'results' (Live JMeter Dashboard)
const activeStudioView = ref('studio')
const scenarioMode = ref('templates') // 'templates' | 'ai_assistant'

function setStudioView(v) {
  activeStudioView.value = v
  router.push({ path: '/load-test', query: { ...route.query, view: v } })
}

function setQuickVUs(vus) {
  testPlan.value.thread_group.virtual_users = vus
}

function goToReports() {
  router.push('/reports')
}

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
const selectedTab = ref('aggregate') // 'aggregate' | 'tree' | 'ai_diagnostics'

// --- AI & LLM Scenario Generation State ---
const aiPrompt = ref('Create a Purchase Order with supplier Acme and 5 items')
const isGeneratingAI = ref(false)
const aiPlanResult = ref(null)
const aiDiagnostics = ref(null)
const isLoadingDiagnostics = ref(false)

const showAISettingsModal = ref(false)
const aiSettings = ref({
  ai_provider: 'Built-in',
  ai_model: 'claude-3-7-sonnet',
  ai_base_url: '',
  ai_api_key: '',
})
const isSavingAISettings = ref(false)
const copiedPayload = ref(false)

const quickPrompts = [
  {
    title: '20 Users Purchase Order (5 Items)',
    desc: 'Introspects Purchase Order schema, links to real Supplier & Item, populates items child table',
    prompt: 'Create a Purchase Order with supplier Acme and 5 items',
    badge: 'Buying',
  },
  {
    title: '50 Users Sales Order Concurrency',
    desc: 'O2C order generation with customer, items, and verification',
    prompt: 'Simulate 50 virtual users creating Sales Orders with 2s think time and 5s ramp-up',
    badge: 'Selling',
  },
  {
    title: '20 Users Sales Invoice with Taxes',
    desc: 'Introspects Sales Invoice mandatory accounting fields and child items',
    prompt: 'Submit Sales Invoice with customer Test Customer and 2 items',
    badge: 'Accounts',
  },
  {
    title: '40 Users Lead Generation Burst',
    desc: 'Rapid CRM Lead insertion with auto-generated contact names',
    prompt: 'Simulate 40 users creating Leads with 2s think time',
    badge: 'CRM',
  },
  {
    title: '25 Users Task Lifecycle Concurrency',
    desc: 'Project task creation with subject, priority, and company defaults',
    prompt: 'Generate 25 users creating Tasks with 1s think time',
    badge: 'Projects',
  },
  {
    title: '30 Users Item Catalog Read Benchmark',
    desc: 'High-throughput paginated REST queries on Item catalog',
    prompt: 'Query Item catalog with 30 users',
    badge: 'Read-Heavy',
  },
]

// --- VABT Testing State ---
const isVABTRunning = ref(false)
const vabtResults = ref(null)

// --- API Discovery State ---
const isDiscovering = ref(false)
const apiCatalogue = ref(null)
const discoverySearch = ref('')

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
    setTimeout(() => { statusMessage.value = '' }, 3500)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save test plan.'
  }
}

async function handleStartLoadTest() {
  if (isRunning.value) return
  errorMessage.value = ''
  statusMessage.value = ''
  isRunning.value = true
  aiDiagnostics.value = null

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
        }

        if (data.status === 'Completed' || data.status === 'Stopped' || data.status === 'Failed') {
          isRunning.value = false
          clearInterval(pollTimer.value)
          pollTimer.value = null
          if (!selectedSample.value && data.view_results_tree && data.view_results_tree.length > 0) {
            selectedSample.value = data.view_results_tree[0]
          }
          // Automatically run AI Diagnostics on test completion
          fetchAIDiagnostics(runId)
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

// --- AI Scenario Generation Actions ---
async function handleGenerateAIPlan(promptText) {
  const p = promptText || aiPrompt.value
  if (!p || !p.trim()) return

  isGeneratingAI.value = true
  errorMessage.value = ''
  try {
    const res = await api.generateAIPlan(p)
    aiPlanResult.value = res
    statusMessage.value = `AI synthesized plan: "${res.title}" with ${res.samplers.length} samplers!`
    setTimeout(() => { statusMessage.value = '' }, 4000)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to generate AI test plan.'
  } finally {
    isGeneratingAI.value = false
  }
}

function applyAIPlanToRunner(autoExecute = false) {
  if (!aiPlanResult.value) return
  testPlan.value = JSON.parse(JSON.stringify(aiPlanResult.value))
  selectedTemplateId.value = 'ai_custom'
  activeModule.value = 'load_test'
  expandedSamplers.value = { 0: true, 1: true }
  statusMessage.value = `Loaded AI Plan: "${testPlan.value.title}". Ready for execution!`

  if (autoExecute) {
    setTimeout(() => {
      handleStartLoadTest()
    }, 400)
  }
}

async function openAISettings() {
  showAISettingsModal.value = true
  try {
    const res = await api.getSettings()
    if (res && res.settings) {
      aiSettings.value = {
        ai_provider: res.settings.ai_provider || 'Built-in',
        ai_model: res.settings.ai_model || 'claude-3-7-sonnet',
        ai_base_url: res.settings.ai_base_url || '',
        ai_api_key: res.settings.ai_api_key || '',
      }
    }
  } catch (e) {
    console.warn('Failed to load settings', e)
  }
}

async function saveAISettings() {
  isSavingAISettings.value = true
  try {
    await api.saveSettings(aiSettings.value)
    statusMessage.value = 'AI Provider Settings saved successfully!'
    showAISettingsModal.value = false
    setTimeout(() => { statusMessage.value = '' }, 3500)
  } catch (e) {
    errorMessage.value = e.message || 'Failed to save AI settings.'
  } finally {
    isSavingAISettings.value = false
  }
}

function copyPayloadJson() {
  if (!aiPlanResult.value || !aiPlanResult.value.generated_payload) return
  navigator.clipboard.writeText(JSON.stringify(aiPlanResult.value.generated_payload, null, 2))
  copiedPayload.value = true
  setTimeout(() => { copiedPayload.value = false }, 2000)
}

// --- AI Diagnostics Actions ---
async function fetchAIDiagnostics(runId) {
  const id = runId || activeRunId.value
  if (!id) return
  isLoadingDiagnostics.value = true
  try {
    const res = await api.getAIDiagnostics(id)
    aiDiagnostics.value = res
  } catch (e) {
    console.warn('Diagnostics error', e)
  } finally {
    isLoadingDiagnostics.value = false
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

const filteredDocTypes = computed(() => {
  if (!apiCatalogue.value || !apiCatalogue.value.doctypes) return []
  if (!discoverySearch.value) return apiCatalogue.value.doctypes
  const q = discoverySearch.value.toLowerCase()
  return apiCatalogue.value.doctypes.filter(d =>
    d.name.toLowerCase().includes(q) || (d.module && d.module.toLowerCase().includes(q))
  )
})

function addDocTypeSampler(dt) {
  const newSampler = {
    id: `step_dt_${Date.now()}`,
    name: `Query ${dt.name} Records`,
    method: 'GET',
    endpoint: `/api/resource/${encodeURIComponent(dt.name)}?limit_page_length=20`,
    payload: '{}',
    headers: '{"Content-Type": "application/json"}',
    extract_variable: '',
    expected_status: 200,
    max_latency_ms: 1500,
  }
  testPlan.value.samplers.push(newSampler)
  activeModule.value = 'load_test'
  statusMessage.value = `Added sampler for "${dt.name}" to test plan!`
  setTimeout(() => { statusMessage.value = '' }, 3000)
}

// Distributed Fleet & MariaDB Slow Query Explainer State
const workerNodes = ref([])
const isFleetLoading = ref(false)
const slowQueriesList = ref([])
const isSlowQueriesLoading = ref(false)
const customSqlInput = ref("SELECT name, customer, delivery_date, grand_total FROM `tabSales Order` WHERE customer = 'PerfProof Customer 01' LIMIT 20;")
const customExplainOutput = ref(null)
const isExplainingCustom = ref(false)
const copiedSqlId = ref(null)

async function loadWorkerFleet() {
  isFleetLoading.value = true
  try {
    workerNodes.value = await api.getWorkerNodes()
  } catch (e) {
    console.error('Failed to load worker fleet:', e)
  } finally {
    isFleetLoading.value = false
  }
}

async function pingNode(nodeId) {
  try {
    const res = await api.pingWorkerNode(nodeId)
    statusMessage.value = `✓ ${res.message || 'Worker node is responsive.'}`
    await loadWorkerFleet()
    setTimeout(() => { statusMessage.value = '' }, 3000)
  } catch (e) {
    statusMessage.value = `Ping error: ${e.message}`
  }
}

async function loadSlowQueries() {
  isSlowQueriesLoading.value = true
  try {
    slowQueriesList.value = await api.getSlowQueries()
  } catch (e) {
    console.error('Failed to load slow queries:', e)
  } finally {
    isSlowQueriesLoading.value = false
  }
}

async function runCustomSqlExplain() {
  if (!customSqlInput.value.trim()) return
  isExplainingCustom.value = true
  try {
    customExplainOutput.value = await api.explainQuery(customSqlInput.value)
  } catch (e) {
    customExplainOutput.value = { success: false, error: e.message }
  } finally {
    isExplainingCustom.value = false
  }
}

function copyIndexDdl(sql, id) {
  navigator.clipboard.writeText(sql)
  copiedSqlId.value = id
  statusMessage.value = '✓ Copied ALTER TABLE DDL to clipboard!'
  setTimeout(() => {
    copiedSqlId.value = null
    statusMessage.value = ''
  }, 2500)
}

onMounted(() => {
  if (route.query && route.query.view === 'results') {
    activeStudioView.value = 'results'
  }
  if (route.query && route.query.users) {
    const u = parseInt(route.query.users)
    if (u > 0) {
      testPlan.value.thread_group.virtual_users = u
    }
  }
  if (route.query && route.query.from_prereq) {
    statusMessage.value = `✓ Prerequisites verified: Target environment is configured and ready for ${testPlan.value.thread_group.virtual_users} concurrent users.`
  }
  loadTemplates()
  handleLoadDiscovery()
  loadWorkerFleet()
  loadSlowQueries()
})

onUnmounted(() => {
  if (pollTimer.value) clearInterval(pollTimer.value)
})
</script>

<template>
  <div class="load-test-view">
    <!-- Top Level Module Switcher Bar -->
    <div class="module-nav-bar">
      <div class="nav-tabs-group">
        <button
          type="button"
          class="nav-tab-btn"
          :class="{ active: activeModule === 'load_test' }"
          @click="activeModule = 'load_test'"
        >
          <Activity :size="16" />
          <span class="tab-text">JMeter Load & Concurrency</span>
        </button>

        <button
          type="button"
          class="nav-tab-btn"
          :class="{ active: activeModule === 'ai_scenario' }"
          @click="activeModule = 'ai_scenario'"
        >
          <Layers :size="16" />
          <span class="tab-text">Dynamic Plan Studio</span>
        </button>

        <button
          type="button"
          class="nav-tab-btn"
          :class="{ active: activeModule === 'vabt' }"
          @click="activeModule = 'vabt'"
        >
          <CheckSquare :size="16" />
          <span class="tab-text">VABT Functional Suite</span>
        </button>

        <button
          type="button"
          class="nav-tab-btn"
          :class="{ active: activeModule === 'discovery' }"
          @click="activeModule = 'discovery'"
        >
          <Compass :size="16" />
          <span class="tab-text">API & DocType Catalogue</span>
        </button>

        <button
          type="button"
          class="nav-tab-btn"
          :class="{ active: activeModule === 'distributed_fleet' }"
          @click="activeModule = 'distributed_fleet'"
        >
          <Globe :size="16" />
          <span class="tab-text">Distributed Worker Fleet</span>
        </button>

        <button
          type="button"
          class="nav-tab-btn"
          :class="{ active: activeModule === 'slow_queries' }"
          @click="activeModule = 'slow_queries'"
        >
          <Database :size="16" />
          <span class="tab-text">MariaDB Slow Query Explainer</span>
        </button>
      </div>

      <div class="nav-target-indicator">
        <Server :size="13" class="text-slate-500" />
        <span class="target-label">Target:</span>
        <span class="target-val">pp.localhost:8004</span>
        <span class="live-dot" title="Target Online"></span>
      </div>
    </div>

    <!-- Alert Banners -->
    <div v-if="statusMessage" class="toast-banner toast-success">
      <CheckCircle2 :size="17" />
      <span>{{ statusMessage }}</span>
    </div>
    <div v-if="errorMessage" class="toast-banner toast-danger">
      <AlertTriangle :size="17" />
      <span>{{ errorMessage }}</span>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 1: JMeter Load Testing & Concurrency Runner             -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'load_test'" class="testing-module">
      <!-- ============================================================== -->
      <!-- SUB-VIEW 1: TEST PLAN STUDIO (Spacious, Clean, Friendly)       -->
      <!-- ============================================================== -->
      <div v-if="activeStudioView === 'studio'" class="studio-container">
        <!-- Studio Action Header Card -->
        <div class="studio-header-card">
          <div class="shc-left">
            <div class="shc-badge-row">
              <span class="studio-mode-pill">Test Plan Studio</span>
              <span class="target-indicator-pill">
                <Server :size="12" class="text-emerald-500" />
                <span>pp.localhost:8004</span>
                <span class="live-dot" title="Target Online"></span>
              </span>
              <span class="profile-pill">{{ testPlan.thread_group.concurrency_profile }} Profile</span>
            </div>
            <h2 class="studio-title">{{ testPlan.title }}</h2>
            <p class="studio-desc">
              Configure virtual users, choose an ERPNext scenario or synthesize with AI, and launch concurrency bursts.
            </p>
          </div>

          <div class="shc-actions">
            <!-- View Results Button (If previous or active run exists) -->
            <button
              v-if="activeRunId || telemetry.aggregate_report.length > 0 || isRunning"
              type="button"
              class="btn btn-view-results"
              :class="{ 'btn-view-results-running': isRunning }"
              @click="setStudioView('results')"
            >
              <span v-if="isRunning" class="pulse-indicator"></span>
              <Activity :size="15" />
              <span>{{ isRunning ? 'View Live Telemetry →' : 'View Execution Results →' }}</span>
            </button>

            <button
              type="button"
              class="btn btn-secondary"
              @click="handleSavePlan"
            >
              <Save :size="15" />
              <span>Save Plan</span>
            </button>

            <button
              type="button"
              class="btn btn-primary btn-launch-primary"
              :disabled="isRunning"
              @click="handleStartLoadTest"
            >
              <Play :size="16" class="fill-current" />
              <span>Launch Load Test</span>
              <ArrowRight :size="15" />
            </button>
          </div>
        </div>

        <!-- STEP 1 CARD: Test Scenario & Objective -->
        <div class="card step-card">
          <div class="step-card-head">
            <div class="step-head-left">
              <span class="step-number-badge">1</span>
              <div>
                <h3 class="step-title">Select Test Scenario & Target DocType</h3>
                <p class="step-subtitle">Choose an ERPNext transaction workflow template, or describe your test in natural language.</p>
              </div>
            </div>

            <!-- Mode Switcher: Pre-built vs AI -->
            <div class="scenario-mode-toggle">
              <button
                type="button"
                class="mode-toggle-btn"
                :class="{ active: scenarioMode === 'templates' }"
                @click="scenarioMode = 'templates'"
              >
                <Layers :size="14" />
                <span>Pre-Built Flows ({{ templates.length }})</span>
              </button>
              <button
                type="button"
                class="mode-toggle-btn"
                :class="{ active: scenarioMode === 'ai_assistant' }"
                @click="scenarioMode = 'ai_assistant'"
              >
                <Sparkles :size="14" />
                <span>Prompt Plan Generator</span>
              </button>
            </div>
          </div>

          <div class="step-card-body">
            <!-- Mode A: Pre-built Templates Grid -->
            <div v-if="scenarioMode === 'templates'" class="templates-spacious-grid">
              <div
                v-for="tpl in templates"
                :key="tpl.id"
                class="tpl-spacious-card"
                :class="{ selected: selectedTemplateId === tpl.id }"
                @click="applyTemplate(tpl)"
              >
                <div class="tsc-top">
                  <div class="tsc-radio">
                    <Check v-if="selectedTemplateId === tpl.id" :size="13" class="text-white" />
                  </div>
                  <span class="tsc-badge">{{ tpl.samplers ? tpl.samplers.length + ' Steps' : 'Flow' }}</span>
                </div>
                <h4 class="tsc-title">{{ tpl.title }}</h4>
                <p class="tsc-desc">{{ tpl.description || 'Configured ERPNext concurrent transaction workflow.' }}</p>
                <div class="tsc-footer">
                  <span class="tsc-spec">{{ tpl.thread_group ? tpl.thread_group.virtual_users + ' VUs' : '20 VUs' }}</span>
                  <span class="tsc-dot">·</span>
                  <span class="tsc-spec">{{ tpl.thread_group ? tpl.thread_group.concurrency_profile : 'Stepped' }} Profile</span>
                </div>
              </div>
            </div>

            <!-- Mode B: AI Prompt Synthesizer -->
            <div v-else class="ai-spacious-synthesizer">
              <div class="ai-prompt-box">
                <label class="ai-prompt-label">
                  <Sparkles :size="15" class="text-purple-600" />
                  <span>Describe your load testing requirement:</span>
                </label>
                <div class="ai-input-action-row">
                  <textarea
                    v-model="aiPrompt"
                    rows="3"
                    class="ai-spacious-textarea"
                    placeholder="e.g. Create a Purchase Order with supplier Acme and 5 items..."
                  ></textarea>
                  <button
                    type="button"
                    class="btn-ai-synthesize-large"
                    :disabled="isGeneratingAI"
                    @click="handleGenerateAIPlan(aiPrompt)"
                  >
                    <Sparkles v-if="!isGeneratingAI" :size="16" />
                    <RefreshCw v-else :size="16" class="spin" />
                    <span>{{ isGeneratingAI ? 'Synthesizing...' : 'Synthesize with AI' }}</span>
                  </button>
                </div>
              </div>

              <!-- Quick Scenario Pills -->
              <div class="quick-prompts-row mt-3">
                <span class="qp-label">Quick Scenarios:</span>
                <div class="qp-tags">
                  <button
                    v-for="qp in quickPrompts.slice(0, 4)"
                    :key="qp.title"
                    type="button"
                    class="qp-pill"
                    @click="aiPrompt = qp.prompt; handleGenerateAIPlan(qp.prompt)"
                  >
                    <span>{{ qp.title }}</span>
                  </button>
                </div>
              </div>

              <!-- Live Introspected Schema & Payload Deck (if generated) -->
              <div v-if="aiPlanResult" class="ai-result-deck mt-4">
                <div class="deck-header">
                  <div class="deck-title-group">
                    <span class="deck-tag">Target DocType:</span>
                    <span class="deck-doctype-badge">{{ aiPlanResult.introspected_doctype || 'DocType' }}</span>
                    <span class="deck-endpoint-badge">{{ aiPlanResult.introspected_endpoint }}</span>
                  </div>
                  <div class="deck-actions">
                    <button type="button" class="btn btn-secondary btn-sm" @click="applyAIPlanToRunner(false)">
                      Apply to Builder
                    </button>
                    <button type="button" class="btn btn-primary btn-sm" @click="applyAIPlanToRunner(true)">
                      Run Immediately
                    </button>
                  </div>
                </div>

                <div v-if="aiPlanResult.generated_payload && Object.keys(aiPlanResult.generated_payload).length" class="deck-payload-box mt-3">
                  <div class="payload-box-head">
                    <span class="pbh-title">Synthesized Valid JSON Request Payload:</span>
                    <button type="button" class="btn-copy-payload" @click="copyPayloadJson">
                      <Check v-if="copiedPayload" :size="13" class="text-emerald-500" />
                      <Copy v-else :size="13" />
                      <span>{{ copiedPayload ? 'Copied!' : 'Copy JSON' }}</span>
                    </button>
                  </div>
                  <pre class="deck-code-block">{{ JSON.stringify(aiPlanResult.generated_payload, null, 2) }}</pre>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- STEP 2 CARD: Concurrency & Virtual Users Controller -->
        <div class="card step-card">
          <div class="step-card-head">
            <div class="step-head-left">
              <span class="step-number-badge">2</span>
              <div>
                <h3 class="step-title">Concurrency & Workload Configuration</h3>
                <p class="step-subtitle">Define virtual user load patterns, ramp-up curves, and think times simulating realistic business operations.</p>
              </div>
            </div>
            <div class="step-head-right">
              <span class="profile-pill">{{ testPlan.thread_group.concurrency_profile }} Profile</span>
            </div>
          </div>

          <div class="step-card-body">
            <!-- Interactive Slider & Presets -->
            <div class="vu-slider-control-card">
              <div class="vu-slider-header">
                <span class="vsh-title">Concurrent Virtual Users (Threads):</span>
                <span class="vsh-value">{{ testPlan.thread_group.virtual_users }} VUs</span>
              </div>
              <input
                v-model.number="testPlan.thread_group.virtual_users"
                type="range"
                min="1"
                max="200"
                step="1"
                class="vu-range-slider"
              />
              <div class="vu-presets-row">
                <span class="vp-label">Quick Presets:</span>
                <div class="vp-buttons">
                  <button
                    v-for="vu in [10, 25, 50, 100, 200]"
                    :key="vu"
                    type="button"
                    class="vp-btn"
                    :class="{ active: testPlan.thread_group.virtual_users === vu }"
                    @click="setQuickVUs(vu)"
                  >
                    {{ vu }} VUs
                  </button>
                </div>
              </div>
            </div>

            <!-- 4 Spacious Parameter Cards -->
            <div class="concurrency-params-grid mt-4">
              <!-- Param 1: Virtual Users -->
              <div class="param-tile">
                <div class="param-tile-head">
                  <span class="param-tile-label">VIRTUAL USERS</span>
                  <Layers :size="16" class="text-blue-600" />
                </div>
                <div class="param-input-wrap">
                  <input
                    v-model.number="testPlan.thread_group.virtual_users"
                    type="number"
                    min="1"
                    max="500"
                    class="param-num-input"
                  />
                  <span class="param-unit">threads</span>
                </div>
                <span class="param-hint">Number of simulated concurrent clients</span>
              </div>

              <!-- Param 2: Ramp-Up -->
              <div class="param-tile">
                <div class="param-tile-head">
                  <span class="param-tile-label">RAMP-UP PERIOD</span>
                  <Clock :size="16" class="text-indigo-600" />
                </div>
                <div class="param-input-wrap">
                  <input
                    v-model.number="testPlan.thread_group.ramp_up_sec"
                    type="number"
                    min="0"
                    max="300"
                    class="param-num-input"
                  />
                  <span class="param-unit">seconds</span>
                </div>
                <span class="param-hint">Time to spawn all thread workers</span>
              </div>

              <!-- Param 3: Test Duration -->
              <div class="param-tile">
                <div class="param-tile-head">
                  <span class="param-tile-label">TEST DURATION</span>
                  <Gauge :size="16" class="text-emerald-600" />
                </div>
                <div class="param-input-wrap">
                  <input
                    v-model.number="testPlan.thread_group.duration_sec"
                    type="number"
                    min="5"
                    max="3600"
                    class="param-num-input"
                  />
                  <span class="param-unit">seconds</span>
                </div>
                <span class="param-hint">Total sustain window for load execution</span>
              </div>

              <!-- Param 4: Think Time -->
              <div class="param-tile">
                <div class="param-tile-head">
                  <span class="param-tile-label">THINK TIME / DELAY</span>
                  <Activity :size="16" class="text-purple-600" />
                </div>
                <div class="param-input-wrap">
                  <input
                    v-model.number="testPlan.thread_group.think_time_sec"
                    type="number"
                    step="0.1"
                    min="0"
                    max="30"
                    class="param-num-input"
                  />
                  <span class="param-unit">seconds</span>
                </div>
                <span class="param-hint">Human pause between sequential requests</span>
              </div>
            </div>

            <!-- Profile & Iterations secondary row -->
            <div class="secondary-params-row mt-3">
              <div class="sec-param-field">
                <label class="sec-label">Concurrency Ramp Profile:</label>
                <select v-model="testPlan.thread_group.concurrency_profile" class="sec-select">
                  <option value="Stepped">Stepped Ramp (Gradual incremental load)</option>
                  <option value="Constant">Constant Load (Instant flat burst)</option>
                  <option value="Spike">Spike Burst (Sudden traffic jump)</option>
                </select>
              </div>

              <div class="sec-param-field">
                <label class="sec-label">Loop Iterations per Thread:</label>
                <input
                  v-model.number="testPlan.thread_group.iterations"
                  type="number"
                  min="1"
                  max="50"
                  class="sec-input"
                />
              </div>
            </div>
          </div>
        </div>

        <!-- STEP 3 CARD: Chained HTTP Requests Pipeline -->
        <div class="card step-card">
          <div class="step-card-head">
            <div class="step-head-left">
              <span class="step-number-badge">3</span>
              <div>
                <h3 class="step-title">HTTP Request Samplers Sequence ({{ testPlan.samplers.length }})</h3>
                <p class="step-subtitle">Chained REST API requests executed sequentially by each virtual user thread with dynamic response correlations.</p>
              </div>
            </div>
            <button type="button" class="btn btn-secondary btn-sm" @click="addSampler">
              <Plus :size="14" />
              <span>Add HTTP Sampler</span>
            </button>
          </div>

          <div class="step-card-body">
            <div class="spacious-samplers-list">
              <div
                v-for="(sampler, idx) in testPlan.samplers"
                :key="sampler.id || idx"
                class="spacious-sampler-card"
              >
                <!-- Sampler Header -->
                <div class="ssc-header" @click="toggleSampler(idx)">
                  <div class="ssc-left">
                    <ChevronDown v-if="expandedSamplers[idx]" :size="16" class="text-slate-400" />
                    <ChevronRight v-else :size="16" class="text-slate-400" />
                    <span class="ssc-step-num">Step {{ idx + 1 }}</span>
                    <span class="method-chip" :class="sampler.method.toLowerCase()">{{ sampler.method }}</span>
                    <span class="ssc-name">{{ sampler.name }}</span>
                    <span class="ssc-endpoint">{{ sampler.endpoint }}</span>
                  </div>

                  <div class="ssc-actions" @click.stop>
                    <button
                      type="button"
                      class="btn-trash"
                      title="Remove Sampler"
                      @click="removeSampler(idx)"
                    >
                      <Trash2 :size="14" />
                    </button>
                  </div>
                </div>

                <!-- Sampler Body (Spacious, full width) -->
                <div v-if="expandedSamplers[idx]" class="ssc-body">
                  <div class="form-grid-2">
                    <div class="field-group flex-2">
                      <label class="label">Sampler Label / Description</label>
                      <input v-model="sampler.name" type="text" class="form-input" />
                    </div>
                    <div class="field-group flex-1">
                      <label class="label">HTTP Method</label>
                      <select v-model="sampler.method" class="form-input">
                        <option value="GET">GET</option>
                        <option value="POST">POST</option>
                        <option value="PUT">PUT</option>
                        <option value="PATCH">PATCH</option>
                        <option value="DELETE">DELETE</option>
                      </select>
                    </div>
                  </div>

                  <div class="field-group mt-3">
                    <label class="label">API Endpoint Path (Supports variables like {{ '{' + '{sales_order_id}' + '}' }})</label>
                    <input v-model="sampler.endpoint" type="text" class="form-input font-mono" />
                  </div>

                  <!-- Request Payload (if non-GET) -->
                  <div v-if="sampler.method !== 'GET'" class="field-group mt-3">
                    <label class="label">JSON Request Payload</label>
                    <textarea
                      v-model="sampler.payload"
                      rows="4"
                      class="form-input font-mono text-xs"
                      placeholder="{}"
                    ></textarea>
                  </div>

                  <!-- Dynamic Extraction & Assertions (Spacious 3 columns) -->
                  <div class="correlation-spacious-box mt-3">
                    <div class="csb-header">
                      <Sparkles :size="14" class="text-purple-600" />
                      <span class="csb-title">Dynamic Response Extraction & JMeter Assertions</span>
                    </div>
                    <div class="csb-fields-grid mt-2">
                      <div class="field-group">
                        <label class="label">Extract JSON Path</label>
                        <input
                          v-model="sampler.extract_variable"
                          type="text"
                          placeholder="e.g. data.name"
                          class="form-input font-mono text-xs"
                        />
                      </div>
                      <div class="field-group">
                        <label class="label">Store into Variable</label>
                        <input
                          v-model="sampler.variable_name"
                          type="text"
                          placeholder="e.g. sales_order_id"
                          class="form-input font-mono text-xs"
                        />
                      </div>
                      <div class="field-group">
                        <label class="label">Expected HTTP Status</label>
                        <input
                          v-model.number="sampler.expected_status"
                          type="number"
                          class="form-input text-xs font-bold text-center"
                          placeholder="200"
                        />
                      </div>
                    </div>
                  </div>
                </div>
              </div>
            </div>
          </div>
        </div>

        <!-- Sticky Bottom Launch Ribbon -->
        <div class="sticky-launch-ribbon">
          <div class="slr-left">
            <span class="slr-plan-title">{{ testPlan.title }}</span>
            <span class="slr-bullet">·</span>
            <span class="slr-spec"><strong>{{ testPlan.thread_group.virtual_users }}</strong> Virtual Users</span>
            <span class="slr-bullet">·</span>
            <span class="slr-spec"><strong>{{ testPlan.thread_group.duration_sec }}s</strong> Duration</span>
            <span class="slr-bullet">·</span>
            <span class="slr-spec"><strong>{{ testPlan.samplers.length }}</strong> Chained Endpoints</span>
          </div>

          <div class="slr-right">
            <button
              v-if="activeRunId || telemetry.aggregate_report.length > 0 || isRunning"
              type="button"
              class="btn btn-secondary"
              @click="setStudioView('results')"
            >
              <Activity :size="15" />
              <span>View Results Dashboard</span>
            </button>

            <button
              type="button"
              class="btn btn-primary btn-launch-big"
              :disabled="isRunning"
              @click="handleStartLoadTest"
            >
              <Play :size="17" class="fill-current" />
              <span>Launch Load Test & View Telemetry →</span>
            </button>
          </div>
        </div>
      </div>

      <!-- ============================================================== -->
      <!-- SUB-VIEW 2: DEDICATED FULL-WIDTH RESULTS COCKPIT               -->
      <!-- ============================================================== -->
      <div v-else-if="activeStudioView === 'results'" class="results-container">
        <!-- Results Top Action Bar -->
        <div class="results-header-card">
          <div class="rhc-left">
            <button
              type="button"
              class="btn btn-secondary btn-back-to-studio"
              @click="setStudioView('studio')"
            >
              <ArrowLeft :size="15" />
              <span>Back to Test Studio</span>
            </button>

            <div class="rhc-title-group">
              <h2 class="rhc-title">Execution Telemetry: {{ testPlan.title }}</h2>
              <div class="rhc-status-row">
                <span
                  class="run-status-badge"
                  :class="isRunning ? 'st-running' : 'st-completed'"
                >
                  <span v-if="isRunning" class="pulse-indicator"></span>
                  <CheckCircle2 v-else :size="14" />
                  <span>{{ isRunning ? 'TEST RUNNING IN BACKGROUND' : 'EXECUTION COMPLETED' }}</span>
                </span>
                <span class="rhc-run-id">Run ID: {{ activeRunId || 'simulated' }}</span>
                <span class="rhc-target">Target: pp.localhost:8004</span>
              </div>
            </div>
          </div>

          <div class="rhc-actions">
            <button
              v-if="isRunning"
              type="button"
              class="btn btn-danger"
              @click="handleStopLoadTest"
            >
              <Square :size="14" class="fill-current" />
              <span>Stop Execution</span>
            </button>

            <button
              v-else
              type="button"
              class="btn btn-primary"
              @click="handleStartLoadTest"
            >
              <RefreshCw :size="14" />
              <span>Re-Run Test</span>
            </button>

            <button
              type="button"
              class="btn btn-secondary"
              @click="handleDownloadCSV"
            >
              <Download :size="14" />
              <span>Export CSV</span>
            </button>

            <button
              type="button"
              class="btn btn-secondary"
              @click="handleExportHTML"
            >
              <ExternalLink :size="14" />
              <span>HTML Dashboard</span>
            </button>
          </div>
        </div>

        <!-- Live Progress Bar when Running -->
        <div v-if="isRunning" class="live-progress-card mt-3">
          <div class="lpc-header">
            <span class="lpc-label">Executing Concurrent Thread Cycles:</span>
            <span class="lpc-time">{{ telemetry.elapsed_sec }}s elapsed / {{ testPlan.thread_group.duration_sec }}s duration</span>
          </div>
          <div class="lpc-bar-track">
            <div
              class="lpc-bar-fill"
              :style="{ width: Math.min(100, Math.round((telemetry.elapsed_sec / (testPlan.thread_group.duration_sec || 30)) * 100)) + '%' }"
            ></div>
          </div>
        </div>

        <!-- 5 Spacious Live KPI Metric Cards -->
        <div class="results-kpi-grid mt-4">
          <!-- Card 1: Virtual Users -->
          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-title">ACTIVE VIRTUAL USERS</span>
              <div class="kpi-icon icon-blue">
                <Layers :size="16" />
              </div>
            </div>
            <div class="kpi-value-row">
              <span class="kpi-number">{{ telemetry.active_vus }}</span>
              <span class="kpi-sub">/ {{ testPlan.thread_group.virtual_users }} VUs</span>
            </div>
            <div class="kpi-footer">
              <span v-if="isRunning" class="pulse-indicator-inline"></span>
              <span>{{ isRunning ? 'Spawning concurrent threads' : 'Threads complete' }}</span>
            </div>
          </div>

          <!-- Card 2: Throughput -->
          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-title">THROUGHPUT</span>
              <div class="kpi-icon icon-emerald">
                <Activity :size="16" />
              </div>
            </div>
            <div class="kpi-value-row">
              <span class="kpi-number">{{ telemetry.throughput_rps }}</span>
              <span class="kpi-unit">req/sec</span>
            </div>
            <div class="kpi-footer">
              <span>{{ telemetry.total_samples }} total requests completed</span>
            </div>
          </div>

          <!-- Card 3: Average Latency -->
          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-title">AVG RESPONSE TIME</span>
              <div class="kpi-icon icon-indigo">
                <Clock :size="16" />
              </div>
            </div>
            <div class="kpi-value-row">
              <span class="kpi-number">{{ telemetry.totals.average_ms }}</span>
              <span class="kpi-unit">ms</span>
            </div>
            <div class="kpi-footer">
              <span>95th Percentile: <strong>{{ telemetry.totals.p95_ms }} ms</strong></span>
            </div>
          </div>

          <!-- Card 4: Error Rate -->
          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-title">ERROR RATE</span>
              <div class="kpi-icon" :class="telemetry.totals.error_pct > 0 ? 'icon-rose' : 'icon-slate'">
                <AlertTriangle :size="16" />
              </div>
            </div>
            <div class="kpi-value-row">
              <span class="kpi-number" :class="telemetry.totals.error_pct > 0 ? 'text-rose-600' : 'text-slate-800'">
                {{ telemetry.totals.error_pct }}
              </span>
              <span class="kpi-unit">%</span>
            </div>
            <div class="kpi-footer">
              <span>{{ telemetry.totals.error_pct === 0 ? 'Zero assertion failures' : 'HTTP/Assertion errors logged' }}</span>
            </div>
          </div>

          <!-- Card 5: Server Saturation -->
          <div class="kpi-card">
            <div class="kpi-header">
              <span class="kpi-title">SERVER UTILIZATION</span>
              <div class="kpi-icon icon-purple">
                <Cpu :size="16" />
              </div>
            </div>
            <div class="kpi-value-row">
              <span class="kpi-number">{{ telemetry.resources.cpu_pct }}%</span>
              <span class="kpi-unit">CPU</span>
            </div>
            <div class="kpi-footer">
              <span>RAM: {{ telemetry.resources.ram_pct }}% · DB Conns: {{ telemetry.resources.active_db_connections }}</span>
            </div>
          </div>
        </div>

        <!-- Full-Width Results Card & Tabs -->
        <div class="card full-results-card mt-4">
          <div class="frc-head">
            <div class="frc-tabs">
              <button
                type="button"
                class="frc-tab-btn"
                :class="{ active: selectedTab === 'aggregate' }"
                @click="selectedTab = 'aggregate'"
              >
                <Activity :size="15" />
                <span>JMeter Aggregate Report</span>
              </button>

              <button
                type="button"
                class="frc-tab-btn"
                :class="{ active: selectedTab === 'tree' }"
                @click="selectedTab = 'tree'"
              >
                <FileText :size="15" />
                <span>View Results Tree</span>
                <span v-if="telemetry.view_results_tree.length" class="tree-badge">
                  {{ telemetry.view_results_tree.length }}
                </span>
              </button>

              <button
                type="button"
                class="frc-tab-btn ai-tab"
                :class="{ active: selectedTab === 'ai_diagnostics' }"
                @click="selectedTab = 'ai_diagnostics'"
              >
                <Bot :size="15" />
                <span>AI Diagnostics & Bottlenecks</span>
                <span v-if="aiDiagnostics" class="diag-ready-dot"></span>
              </button>
            </div>
          </div>

          <!-- Tab 1: Full-Width JMeter Aggregate Report Table -->
          <div v-if="selectedTab === 'aggregate'" class="frc-panel">
            <div v-if="telemetry.aggregate_report && telemetry.aggregate_report.length" class="table-responsive">
              <table class="jmeter-data-table">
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
                    <td class="font-medium text-slate-900 text-left">{{ row.label }}</td>
                    <td>{{ row.samples }}</td>
                    <td>{{ row.average_ms }} ms</td>
                    <td>{{ row.median_ms }} ms</td>
                    <td>{{ row.p90_ms }} ms</td>
                    <td>
                      <span
                        class="latency-badge"
                        :class="row.p95_ms > 2000 ? 'lat-high' : row.p95_ms > 500 ? 'lat-med' : 'lat-low'"
                      >
                        {{ row.p95_ms }} ms
                      </span>
                    </td>
                    <td>{{ row.p99_ms }} ms</td>
                    <td>{{ row.min_ms }} ms</td>
                    <td>{{ row.max_ms }} ms</td>
                    <td>
                      <span :class="row.error_pct > 0 ? 'text-rose-600 font-bold' : 'text-emerald-600 font-medium'">
                        {{ row.error_pct }}%
                      </span>
                    </td>
                    <td class="font-semibold text-slate-800">{{ row.throughput_rps }}/s</td>
                    <td>{{ row.received_kb_sec }}</td>
                  </tr>

                  <!-- Total Summary Row -->
                  <tr class="table-total-row">
                    <td class="font-bold text-left">TOTAL</td>
                    <td class="font-bold">{{ telemetry.totals.samples }}</td>
                    <td class="font-bold">{{ telemetry.totals.average_ms }} ms</td>
                    <td class="font-bold">{{ telemetry.totals.median_ms }} ms</td>
                    <td class="font-bold">{{ telemetry.totals.p90_ms }} ms</td>
                    <td class="font-bold">
                      <span
                        class="latency-badge"
                        :class="telemetry.totals.p95_ms > 2000 ? 'lat-high' : telemetry.totals.p95_ms > 500 ? 'lat-med' : 'lat-low'"
                      >
                        {{ telemetry.totals.p95_ms }} ms
                      </span>
                    </td>
                    <td class="font-bold">{{ telemetry.totals.p99_ms }} ms</td>
                    <td class="font-bold">{{ telemetry.totals.min_ms }} ms</td>
                    <td class="font-bold">{{ telemetry.totals.max_ms }} ms</td>
                    <td class="font-bold" :class="telemetry.totals.error_pct > 0 ? 'text-rose-600' : 'text-emerald-600'">
                      {{ telemetry.totals.error_pct }}%
                    </td>
                    <td class="font-bold text-emerald-700">{{ telemetry.totals.throughput_rps }}/s</td>
                    <td class="font-bold">{{ telemetry.totals.received_kb_sec }}</td>
                  </tr>
                </tbody>
              </table>
            </div>

            <div v-else class="empty-state-card">
              <Activity :size="40" class="text-slate-300" />
              <h4 class="empty-title">Waiting for Load Test Execution</h4>
              <p class="empty-desc">Click "Re-Run Test" above or return to the Test Studio to launch concurrent threads.</p>
            </div>
          </div>

          <!-- Tab 2: View Results Tree -->
          <div v-if="selectedTab === 'tree'" class="frc-panel p-0">
            <div v-if="telemetry.view_results_tree && telemetry.view_results_tree.length" class="tree-container">
              <!-- Tree Left List -->
              <div class="tree-sidebar">
                <div
                  v-for="(s, sIdx) in telemetry.view_results_tree"
                  :key="sIdx"
                  class="tree-node"
                  :class="{ active: selectedSample === s }"
                  @click="selectResultSample(s)"
                >
                  <CheckCircle2 v-if="s.success" :size="14" class="text-emerald-500" />
                  <XCircle v-else :size="14" class="text-rose-500" />
                  <div class="node-meta">
                    <span class="node-name">{{ s.sampler_name }}</span>
                    <span class="node-details">VU #{{ s.vu_id }} · {{ s.latency_ms }}ms · Status {{ s.status_code }}</span>
                  </div>
                </div>
              </div>

              <!-- Tree Right Inspector -->
              <div class="tree-inspector">
                <div v-if="selectedSample" class="inspector-card">
                  <div class="inspector-top">
                    <div class="top-url">
                      <span class="method-chip" :class="selectedSample.method.toLowerCase()">{{ selectedSample.method }}</span>
                      <span class="url-text">{{ selectedSample.url }}</span>
                    </div>
                    <span class="status-badge" :class="selectedSample.status_code === 200 ? 'st-success' : 'st-error'">
                      HTTP {{ selectedSample.status_code }} · {{ selectedSample.latency_ms }} ms
                    </span>
                  </div>

                  <div class="inspector-section">
                    <div class="section-label">Request Payload Sent</div>
                    <pre class="code-block">{{ selectedSample.request_payload || '(Empty Body)' }}</pre>
                  </div>

                  <div class="inspector-section">
                    <div class="section-label">Response Body Preview</div>
                    <pre class="code-block">{{ selectedSample.response_preview || '(No content)' }}</pre>
                  </div>

                  <div v-if="selectedSample.error" class="inspector-section">
                    <div class="section-label text-rose-600">Error / Assertion Exception</div>
                    <pre class="code-block error-block">{{ selectedSample.error }}</pre>
                  </div>
                </div>
                <div v-else class="inspector-empty">
                  Select a request from the left tree to inspect HTTP details.
                </div>
              </div>
            </div>

            <div v-else class="empty-state-card">
              <FileText :size="40" class="text-slate-300" />
              <h4 class="empty-title">No Requests in Results Tree</h4>
              <p class="empty-desc">Individual requests will appear here as Virtual User threads execute HTTP samplers.</p>
            </div>
          </div>

          <!-- Tab 3: AI Diagnostics & Root Cause Analysis -->
          <div v-if="selectedTab === 'ai_diagnostics'" class="frc-panel">
            <div v-if="aiDiagnostics" class="diagnostics-view">
              <!-- Verdict Header Card -->
              <div class="verdict-banner" :class="'verdict-' + aiDiagnostics.verdict.toLowerCase()">
                <div class="verdict-left">
                  <div class="verdict-badge">{{ aiDiagnostics.verdict }}</div>
                  <div class="verdict-summary">{{ aiDiagnostics.summary }}</div>
                </div>
                <div class="verdict-capacity">
                  <span class="cap-label">Safe Concurrency Capacity</span>
                  <span class="cap-val">{{ aiDiagnostics.safe_capacity_users }} Concurrent VUs</span>
                </div>
              </div>

              <!-- Findings Cards -->
              <div class="diag-section-title">Diagnostic Findings & Bottlenecks</div>
              <div class="findings-list">
                <div
                  v-for="(f, fIdx) in aiDiagnostics.findings"
                  :key="fIdx"
                  class="finding-card"
                  :class="'sev-' + f.severity.toLowerCase()"
                >
                  <div class="finding-top">
                    <span class="finding-type">{{ f.type }}</span>
                    <span class="sev-badge">{{ f.severity }}</span>
                  </div>
                  <p class="finding-msg">{{ f.message }}</p>
                  <div class="finding-impact">
                    <strong>Impact:</strong> {{ f.impact }}
                  </div>
                </div>
              </div>

              <!-- Recommendations -->
              <div class="diag-section-title mt-4">Actionable Recommendations</div>
              <div class="recs-box">
                <ul class="recs-list">
                  <li v-for="(rec, rIdx) in aiDiagnostics.recommendations" :key="rIdx" class="rec-item">
                    <CheckCircle2 :size="15" class="text-indigo-600 mt-0.5 shrink-0" />
                    <span>{{ rec }}</span>
                  </li>
                </ul>
              </div>
            </div>

            <div v-else class="empty-state-card">
              <Bot :size="40" class="text-purple-300" />
              <h4 class="empty-title">AI Diagnostics Ready</h4>
              <p class="empty-desc">
                Run a load test, or click below to analyze current execution metrics for database locks, worker starvation, and p95 latency bottlenecks.
              </p>
              <button
                type="button"
                class="btn btn-primary mt-2"
                :disabled="isLoadingDiagnostics || !activeRunId"
                @click="fetchAIDiagnostics(activeRunId)"
              >
                <Sparkles :size="15" />
                <span>{{ isLoadingDiagnostics ? 'Analyzing Telemetry...' : 'Analyze Run Telemetry' }}</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 2: AI Scenario & Plan Generator Studio                  -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'ai_scenario'" class="testing-module">
      <div class="cockpit-header">
        <div class="header-intro">
          <div class="title-with-pill">
            <h2 class="title-text">AI & LLM Test Plan Synthesizer</h2>
            <span class="ai-studio-badge">Natural Language to JMeter Plan</span>
          </div>
          <p class="intro-desc">
            Describe your test objective in plain English. PerfProof AI automatically understands your intent, introspects the real DocType schema from your connected ERPNext instance, discovers mandatory fields and child tables, resolves real foreign keys, and synthesizes accurate REST API payloads and assertions.
          </p>
        </div>

        <div class="header-controls">
          <button
            type="button"
            class="btn btn-secondary"
            @click="openAISettings"
          >
            <Settings :size="14" />
            <span>AI Provider Config</span>
          </button>
        </div>
      </div>

      <div class="ai-studio-grid">
        <!-- Studio Left: Input & Prompt Presets -->
        <div class="studio-input-col">
          <div class="card">
            <div class="card-head">
              <div class="head-title">
                <Bot :size="16" class="text-purple-600" />
                <span>Describe Your Test Scenario</span>
              </div>
            </div>
            <div class="card-content">
              <div class="field-group">
                <label class="label">Natural Language Requirement</label>
                <textarea
                  v-model="aiPrompt"
                  rows="4"
                  class="form-input font-medium"
                  placeholder="e.g. Create a Purchase Order with supplier Acme and 5 items"
                ></textarea>
              </div>

              <!-- Quick Presets -->
              <div class="presets-section mt-3">
                <div class="label mb-2">Or Choose a Pre-Engineered Scenario Prompt:</div>
                <div class="presets-grid">
                  <div
                    v-for="qp in quickPrompts"
                    :key="qp.title"
                    class="preset-card"
                    @click="aiPrompt = qp.prompt; handleGenerateAIPlan(qp.prompt)"
                  >
                    <div class="preset-head">
                      <span class="preset-title">{{ qp.title }}</span>
                      <span class="preset-badge">{{ qp.badge }}</span>
                    </div>
                    <p class="preset-desc">{{ qp.desc }}</p>
                  </div>
                </div>
              </div>

              <button
                type="button"
                class="btn-studio-synthesize mt-4"
                :disabled="isGeneratingAI"
                @click="handleGenerateAIPlan(aiPrompt)"
              >
                <Sparkles v-if="!isGeneratingAI" :size="16" />
                <RefreshCw v-else :size="16" class="spin" />
                <span>{{ isGeneratingAI ? 'Introspecting Schema & Generating Plan...' : 'Synthesize Test Plan with AI' }}</span>
              </button>
            </div>
          </div>
        </div>

        <!-- Studio Right: Generated Plan Preview & Direct Execution -->
        <div class="studio-output-col">
          <div v-if="aiPlanResult" class="card plan-preview-card">
            <div class="card-head">
              <div class="head-title">
                <Sparkles :size="16" class="text-purple-600" />
                <span>{{ aiPlanResult.title }}</span>
              </div>
              <div class="studio-head-actions">
                <button type="button" class="btn btn-secondary btn-sm" @click="applyAIPlanToRunner(false)">
                  <Sliders :size="13" />
                  <span>Open in JMeter Cockpit</span>
                </button>
                <button type="button" class="btn btn-primary btn-sm" @click="applyAIPlanToRunner(true)">
                  <Play :size="13" class="fill-current" />
                  <span>Execute Now</span>
                </button>
              </div>
            </div>

            <div class="card-content">
              <!-- Synthesized Thread Group Metrics -->
              <div class="synth-specs-grid">
                <div class="spec-pill">
                  <span class="sp-lbl">Virtual Users</span>
                  <span class="sp-val">{{ aiPlanResult.thread_group.virtual_users }} VUs</span>
                </div>
                <div class="spec-pill">
                  <span class="sp-lbl">Ramp-Up</span>
                  <span class="sp-val">{{ aiPlanResult.thread_group.ramp_up_sec }}s</span>
                </div>
                <div class="spec-pill">
                  <span class="sp-lbl">Duration</span>
                  <span class="sp-val">{{ aiPlanResult.thread_group.duration_sec }}s</span>
                </div>
                <div class="spec-pill">
                  <span class="sp-lbl">Think Time</span>
                  <span class="sp-val">{{ aiPlanResult.thread_group.think_time_sec }}s</span>
                </div>
                <div class="spec-pill">
                  <span class="sp-lbl">Profile</span>
                  <span class="sp-val">{{ aiPlanResult.thread_group.concurrency_profile }}</span>
                </div>
              </div>

              <!-- Introspected DocType & API Metadata Deck -->
              <div class="introspection-deck mt-3">
                <div class="introspect-header">
                  <div class="introspect-title-wrap">
                    <span class="introspect-tag">Target DocType:</span>
                    <span class="introspect-doctype-pill">{{ aiPlanResult.introspected_doctype || 'DocType' }}</span>
                    <span class="introspect-endpoint-pill">{{ aiPlanResult.introspected_endpoint }}</span>
                  </div>
                  <span class="introspect-engine-pill">{{ aiPlanResult.engine_used }}</span>
                </div>

                <!-- Discovered Mandatory Fields -->
                <div v-if="aiPlanResult.introspected_mandatory_fields && aiPlanResult.introspected_mandatory_fields.length" class="mandatory-fields-row mt-2">
                  <span class="mand-lbl">Discovered Mandatory Fields:</span>
                  <div class="mand-tags-list">
                    <span v-for="mf in aiPlanResult.introspected_mandatory_fields" :key="mf" class="mand-field-tag">
                      {{ mf }}
                    </span>
                  </div>
                </div>

                <!-- Child Tables Discovered -->
                <div v-if="aiPlanResult.introspected_child_tables && aiPlanResult.introspected_child_tables.length" class="child-tables-row mt-2">
                  <span class="mand-lbl">Child Table Schemas:</span>
                  <div class="child-tables-list">
                    <span v-for="ct in aiPlanResult.introspected_child_tables" :key="ct.fieldname" class="child-table-tag">
                      <strong>{{ ct.fieldname }}</strong> &rarr; {{ ct.doctype }} ({{ ct.mandatory_fields.length }} required fields)
                    </span>
                  </div>
                </div>

                <!-- Live Synthesized Payload Box -->
                <div v-if="aiPlanResult.generated_payload && Object.keys(aiPlanResult.generated_payload).length" class="payload-preview-section mt-3">
                  <div class="payload-header">
                    <div class="payload-lbl-row">
                      <Code2 :size="13" class="text-purple-600" />
                      <span class="payload-lbl">Synthesized Valid JSON Request Payload</span>
                    </div>
                    <button type="button" class="btn-copy-payload" @click="copyPayloadJson">
                      <Check v-if="copiedPayload" :size="12" class="text-emerald-500" />
                      <Copy v-else :size="12" />
                      <span>{{ copiedPayload ? 'Copied to Clipboard!' : 'Copy Payload JSON' }}</span>
                    </button>
                  </div>
                  <pre class="payload-code-block">{{ JSON.stringify(aiPlanResult.generated_payload, null, 2) }}</pre>
                </div>
              </div>

              <!-- Generated Sampler Sequence -->
              <div class="synth-samplers-list mt-3">
                <div class="label mb-2">Synthesized HTTP Samplers Sequence ({{ aiPlanResult.samplers.length }}):</div>
                <div
                  v-for="(s, sIdx) in aiPlanResult.samplers"
                  :key="sIdx"
                  class="synth-sampler-card"
                >
                  <div class="synth-sampler-header">
                    <span class="synth-step-num">Step {{ sIdx + 1 }}</span>
                    <span class="method-chip" :class="s.method.toLowerCase()">{{ s.method }}</span>
                    <span class="synth-sampler-title">{{ s.name }}</span>
                    <span class="synth-endpoint">{{ s.endpoint }}</span>
                  </div>
                  <div v-if="s.variable_name" class="synth-correlation-pill">
                    <Sparkles :size="12" />
                    <span>Extracts <code>{{ s.extract_variable }}</code> &rarr; <code>{{ '{' + '{' + s.variable_name + '}' + '}' }}</code></span>
                  </div>
                </div>
              </div>
            </div>
          </div>

          <div v-else class="card empty-studio-card">
            <Bot :size="48" class="text-purple-300 mb-2" />
            <h4 class="empty-title">AI Synthesizer Idle</h4>
            <p class="empty-desc">
              Select an example prompt on the left or type your custom ERPNext load testing objective to generate an end-to-end JMeter plan with live schema introspection and valid payloads.
            </p>
          </div>
        </div>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 3: VABT Functional & Business Application Testing       -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'vabt'" class="testing-module">
      <div class="cockpit-header">
        <div class="header-intro">
          <div class="title-with-pill">
            <h2 class="title-text">VABT – Validation & Business Application Testing</h2>
            <span class="badge-vabt">ERPNext Functional Quality Suite</span>
          </div>
          <p class="intro-desc">
            Automated functional and business logic testing across Frappe DocType validation, mandatory fields, CRUD operations, workflow state transitions, and role-based permissions.
          </p>
        </div>

        <div class="header-controls">
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isVABTRunning"
            @click="handleRunVABT"
          >
            <CheckSquare v-if="!isVABTRunning" :size="16" />
            <RefreshCw v-else :size="16" class="spin" />
            <span>{{ isVABTRunning ? 'Executing VABT Tests...' : 'Run Complete VABT Suite' }}</span>
          </button>
        </div>
      </div>

      <!-- VABT Overview Card -->
      <div v-if="vabtResults" class="vabt-summary-grid">
        <div class="vabt-summary-card">
          <div class="vsc-title">TOTAL TEST CASES</div>
          <div class="vsc-value">{{ vabtResults.total_tests }}</div>
        </div>
        <div class="vabt-summary-card text-emerald-700">
          <div class="vsc-title">PASSED TESTS</div>
          <div class="vsc-value">{{ vabtResults.passed }}</div>
        </div>
        <div class="vabt-summary-card" :class="vabtResults.failed > 0 ? 'text-rose-600' : 'text-slate-400'">
          <div class="vsc-title">FAILED TESTS</div>
          <div class="vsc-value">{{ vabtResults.failed }}</div>
        </div>
        <div class="vabt-summary-card text-blue-700">
          <div class="vsc-title">SUCCESS RATE</div>
          <div class="vsc-value">{{ vabtResults.success_rate_pct }}%</div>
        </div>
      </div>

      <!-- Test Cases List -->
      <div v-if="vabtResults" class="vabt-cases-card card">
        <div class="card-head">
          <div class="head-title">
            <CheckSquare :size="16" class="text-blue-600" />
            <span>Functional & Business Validation Test Cases</span>
          </div>
        </div>

        <div class="card-content p-0">
          <div
            v-for="tc in vabtResults.test_cases"
            :key="tc.test_id"
            class="vabt-case-row"
          >
            <div class="vcr-left">
              <div class="vcr-status-icon">
                <CheckCircle2 v-if="tc.status === 'Passed'" :size="18" class="text-emerald-500" />
                <XCircle v-else :size="18" class="text-rose-500" />
              </div>
              <div class="vcr-info">
                <div class="vcr-title-row">
                  <span class="vcr-id">{{ tc.test_id }}</span>
                  <span class="vcr-name">{{ tc.name }}</span>
                  <span class="vcr-cat">{{ tc.category }}</span>
                </div>
                <div class="vcr-details">{{ tc.details }}</div>
              </div>
            </div>

            <div class="vcr-right">
              <span class="vcr-latency">{{ tc.latency_ms }} ms</span>
              <span class="vcr-badge" :class="tc.status === 'Passed' ? 'vcr-pass' : 'vcr-fail'">
                {{ tc.status }}
              </span>
            </div>
          </div>
        </div>
      </div>

      <div v-else class="card empty-state-card">
        <CheckSquare :size="40" class="text-slate-300" />
        <h4 class="empty-title">VABT Suite Ready to Run</h4>
        <p class="empty-desc">
          Click <strong>"Run Complete VABT Suite"</strong> to execute 5 core ERPNext validation tests against <code>pp.localhost:8004</code>.
        </p>
      </div>
    </div>

    <!-- ============================================================== -->
    <!-- MODULE 4: API Testing & Discovery Catalogue                     -->
    <!-- ============================================================== -->
    <div v-if="activeModule === 'discovery'" class="testing-module">
      <div class="cockpit-header">
        <div class="header-intro">
          <div class="title-with-pill">
            <h2 class="title-text">API & DocType Discovery Catalogue</h2>
            <span class="badge-discovery">Source & Schema Introspection</span>
          </div>
          <p class="intro-desc">
            Automatically discover installed DocTypes, standard vs custom schemas, whitelisted REST endpoints, and business transaction dependency sequences.
          </p>
        </div>

        <div class="header-controls">
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="isDiscovering"
            @click="handleLoadDiscovery"
          >
            <RefreshCw :size="14" :class="{ spin: isDiscovering }" />
            <span>Rescan Catalogue</span>
          </button>
        </div>
      </div>

      <!-- Search Bar -->
      <div class="discovery-search-bar">
        <Search :size="15" class="text-slate-400" />
        <input
          v-model="discoverySearch"
          type="text"
          placeholder="Filter discovered DocTypes (e.g. Sales Order, Item, Customer)..."
          class="discovery-search-input"
        />
      </div>

      <!-- Discovered DocTypes Grid -->
      <div v-if="filteredDocTypes.length" class="doctypes-grid">
        <div
          v-for="dt in filteredDocTypes"
          :key="dt.name"
          class="dt-card"
        >
          <div class="dt-top">
            <span class="dt-name">{{ dt.name }}</span>
            <span class="dt-type-badge" :class="dt.custom ? 'badge-custom' : 'badge-standard'">
              {{ dt.custom ? 'Custom' : 'Standard' }}
            </span>
          </div>

          <div class="dt-meta">
            <span>Module: <strong>{{ dt.module }}</strong></span>
            <span>Fields: <strong>{{ dt.fields_count }}</strong></span>
          </div>

          <div class="dt-mand-fields">
            <span class="dt-mand-label">Mandatory:</span>
            <span class="dt-mand-list">{{ (dt.mandatory_fields || []).join(', ') || 'None' }}</span>
          </div>

          <div class="dt-actions">
            <button
              type="button"
              class="btn-add-to-test"
              @click="addDocTypeSampler(dt)"
            >
              <Plus :size="13" />
              <span>Add to Load Test</span>
            </button>
          </div>
        </div>
      </div>

      <div v-else-if="isDiscovering" class="card empty-state-card">
        <RefreshCw :size="36" class="spin text-blue-600 mb-2" />
        <h4 class="empty-title">Scanning Target DocTypes & APIs...</h4>
      </div>

      <div v-else class="card empty-state-card">
        <Compass :size="40" class="text-slate-300" />
        <h4 class="empty-title">No matching DocTypes found</h4>
      </div>
    </div>

    <!-- MODULE 5: Distributed Multi-Region Worker Fleet -->
    <div v-if="activeModule === 'distributed_fleet'" class="testing-module">
      <div class="cockpit-header">
        <div class="header-intro">
          <div class="title-with-pill">
            <h2 class="title-text">Distributed Multi-Region Load Fleet</h2>
            <span class="badge-vabt">Geographic Traffic Simulation</span>
          </div>
          <p class="intro-desc">
            Orchestrate concurrent JMeter load generation across distributed worker nodes located in different cloud regions to simulate realistic global customer traffic and test multi-zone latency.
          </p>
        </div>

        <div class="header-controls">
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="isFleetLoading"
            @click="loadWorkerFleet"
          >
            <RefreshCw :size="14" :class="{ spin: isFleetLoading }" />
            <span>Refresh Fleet</span>
          </button>
        </div>
      </div>

      <div class="card p-4 mb-4">
        <div class="flex items-center justify-between mb-4">
          <div class="flex items-center gap-2">
            <Globe :size="18" class="text-blue-600" />
            <h3 class="font-bold text-slate-800 text-sm">Active Distributed Load Generator Nodes</h3>
          </div>
          <span class="text-xs text-slate-500 font-medium">Virtual Users are dynamically partitioned across active nodes according to load weights.</span>
        </div>

        <div class="grid grid-cols-1 md:grid-cols-2 gap-4">
          <div
            v-for="n in workerNodes"
            :key="n.id"
            class="border border-slate-200 rounded-lg p-4 bg-white shadow-sm hover:border-blue-300 transition-all"
          >
            <div class="flex items-center justify-between mb-2">
              <div class="flex items-center gap-2">
                <span class="px-2 py-0.5 bg-blue-600 text-white text-[10px] font-extrabold rounded">{{ n.region_code }}</span>
                <span class="font-bold text-slate-900 text-sm">{{ n.name }}</span>
              </div>
              <span class="text-xs font-bold" :class="n.status === 'Online' ? 'text-emerald-600' : 'text-slate-400'">
                ● {{ n.status }}
              </span>
            </div>

            <div class="text-xs text-slate-500 mb-3 flex items-center gap-3">
              <span>Region: <strong class="text-slate-700">{{ n.region }}</strong></span>
              <span>•</span>
              <span class="font-mono">IP: {{ n.ip }}</span>
            </div>

            <div class="bg-slate-50 border border-slate-100 rounded-md p-2 mb-3 flex items-center justify-between text-xs">
              <div>
                <span class="text-slate-500 block">Load Allocation</span>
                <span class="font-bold text-blue-700 text-sm">{{ n.weight_pct }}% Weight</span>
              </div>
              <div>
                <span class="text-slate-500 block">Round-Trip Latency</span>
                <span class="font-mono font-bold text-slate-800 text-sm">{{ n.latency_ms }} ms</span>
              </div>
              <div>
                <span class="text-slate-500 block">Concurrency Limit</span>
                <span class="font-bold text-slate-700 text-sm">{{ n.concurrency_limit }} VUs</span>
              </div>
            </div>

            <div class="flex items-center justify-between">
              <span class="text-xs text-slate-400 font-medium">{{ n.role }}</span>
              <button
                type="button"
                class="btn btn-secondary text-xs py-1 px-3"
                @click="pingNode(n.id)"
              >
                <span>Probe Node Latency</span>
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- MODULE 6: MariaDB Slow Query Explainer & Index Recommendations -->
    <div v-if="activeModule === 'slow_queries'" class="testing-module">
      <div class="cockpit-header">
        <div class="header-intro">
          <div class="title-with-pill">
            <h2 class="title-text">Automated MariaDB Slow Query Explainer</h2>
            <span class="badge-danger">&gt;500ms Queries</span>
          </div>
          <p class="intro-desc">
            Deep execution plan analysis using native MariaDB EXPLAIN for high-latency queries. Automatically identifies Full Table Scans, disk filesorts, and generates verified composite index DDL to eliminate row-lock contention.
          </p>
        </div>

        <div class="header-controls">
          <button
            type="button"
            class="btn btn-secondary"
            :disabled="isSlowQueriesLoading"
            @click="loadSlowQueries"
          >
            <RefreshCw :size="14" :class="{ spin: isSlowQueriesLoading }" />
            <span>Reload Slow Queries</span>
          </button>
        </div>
      </div>

      <div class="space-y-4 mb-6">
        <div
          v-for="q in slowQueriesList"
          :key="q.id"
          class="card p-4 border border-slate-200 rounded-xl bg-white shadow-sm"
        >
          <div class="flex items-center justify-between mb-2">
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 bg-indigo-50 border border-indigo-100 text-indigo-700 text-xs font-bold rounded">
                {{ q.doctype }}
              </span>
              <h3 class="font-bold text-slate-900 text-sm">{{ q.title }}</h3>
            </div>
            <div class="flex items-center gap-2">
              <span class="px-2 py-0.5 bg-red-50 border border-red-200 text-red-600 font-mono font-bold text-xs rounded">
                {{ q.duration_ms }} ms
              </span>
              <span class="px-2 py-0.5 bg-red-600 text-white font-bold text-[10px] rounded">
                {{ q.severity }}
              </span>
            </div>
          </div>

          <div class="bg-slate-900 rounded-lg p-3 my-2 font-mono text-xs text-sky-400 overflow-x-auto">
            <code>{{ q.sql }}</code>
          </div>

          <div class="grid grid-cols-1 md:grid-cols-2 gap-3 text-xs bg-slate-50 border border-slate-100 rounded-lg p-3 my-2">
            <div>
              <span class="text-slate-500 font-semibold block mb-1">EXPLAIN Finding:</span>
              <span class="text-slate-800">{{ q.root_cause }}</span>
            </div>
            <div>
              <span class="text-slate-500 font-semibold block mb-1">Concurrency Impact:</span>
              <span class="text-slate-800">{{ q.concurrency_impact }}</span>
            </div>
          </div>

          <!-- MariaDB EXPLAIN Plan -->
          <div v-if="q.explain_plan && q.explain_plan.length" class="overflow-x-auto my-2">
            <table class="w-full text-xs border border-slate-200 text-left">
              <thead class="bg-slate-100 text-slate-600 font-bold">
                <tr>
                  <th class="p-2 border-b">Table</th>
                  <th class="p-2 border-b">Scan Type</th>
                  <th class="p-2 border-b">Possible Keys</th>
                  <th class="p-2 border-b">Key Used</th>
                  <th class="p-2 border-b">Rows Scanned</th>
                  <th class="p-2 border-b">Extra</th>
                </tr>
              </thead>
              <tbody>
                <tr v-for="(ep, idx) in q.explain_plan" :key="idx" class="border-b">
                  <td class="p-2 font-mono font-bold">{{ ep.table }}</td>
                  <td class="p-2">
                    <span :class="ep.type === 'ALL' ? 'bg-red-100 text-red-700 font-bold px-1.5 py-0.5 rounded' : 'bg-blue-100 text-blue-700 px-1.5 py-0.5 rounded'">
                      {{ ep.type }}
                    </span>
                  </td>
                  <td class="p-2 font-mono text-slate-500">{{ ep.possible_keys || 'None' }}</td>
                  <td class="p-2 font-mono font-bold">{{ ep.key || 'None' }}</td>
                  <td class="p-2 font-mono font-bold text-red-600">{{ Number(ep.rows).toLocaleString() }}</td>
                  <td class="p-2 font-mono text-slate-500 text-[11px]">{{ ep.Extra }}</td>
                </tr>
              </tbody>
            </table>
          </div>

          <!-- Recommended Index DDL -->
          <div class="bg-emerald-50 border border-emerald-200 rounded-lg p-3 mt-3">
            <div class="flex items-center justify-between mb-1.5">
              <div class="flex items-center gap-2">
                <Sparkles :size="14" class="text-emerald-600" />
                <span class="text-xs font-bold text-emerald-800">Recommended Composite Index DDL</span>
                <span class="px-2 py-0.5 bg-emerald-100 text-emerald-800 font-bold text-[10px] rounded">
                  {{ q.estimated_speedup }}
                </span>
              </div>
              <button
                type="button"
                class="btn btn-secondary text-xs py-1 px-2.5 text-emerald-800 border-emerald-300 hover:bg-emerald-100"
                @click="copyIndexDdl(q.recommended_index, q.id)"
              >
                <Check v-if="copiedSqlId === q.id" :size="12" class="text-emerald-600" />
                <Copy v-else :size="12" />
                <span>{{ copiedSqlId === q.id ? 'Copied DDL!' : 'Copy SQL DDL' }}</span>
              </button>
            </div>
            <div class="font-mono text-xs font-bold text-emerald-900 bg-white p-2 rounded border border-emerald-100 select-all">
              <code>{{ q.recommended_index }}</code>
            </div>
          </div>
        </div>
      </div>

      <!-- Live Custom SQL Explainer Sandbox -->
      <div class="card p-4 border border-dashed border-slate-300 rounded-xl bg-slate-50">
        <div class="flex items-center gap-2 mb-3">
          <Search :size="16" class="text-blue-600" />
          <h3 class="font-bold text-slate-800 text-sm">Live MariaDB SQL EXPLAIN Sandbox</h3>
        </div>
        <p class="text-xs text-slate-500 mb-3">
          Paste any SELECT query from your ERPNext custom scripts or reports to analyze MariaDB's query optimizer plan and index coverage.
        </p>

        <div class="flex gap-2">
          <input
            v-model="customSqlInput"
            type="text"
            class="form-input flex-1 font-mono text-xs"
            placeholder="SELECT ... FROM `tab...` WHERE ..."
            @keydown.enter="runCustomSqlExplain"
          />
          <button
            type="button"
            class="btn btn-primary"
            :disabled="isExplainingCustom"
            @click="runCustomSqlExplain"
          >
            <RefreshCw v-if="isExplainingCustom" :size="14" class="spin" />
            <Search v-else :size="14" />
            <span>{{ isExplainingCustom ? 'Explaining...' : 'Run Live EXPLAIN' }}</span>
          </button>
        </div>

        <div v-if="customExplainOutput" class="mt-3 bg-white border border-slate-200 rounded-lg p-3 text-xs">
          <div v-if="!customExplainOutput.success" class="text-red-600 font-bold">
            {{ customExplainOutput.error }}
          </div>
          <div v-else>
            <div class="flex items-center justify-between font-bold mb-2">
              <span :class="customExplainOutput.verdict === 'CRITICAL BOTTLENECK' ? 'text-red-600' : 'text-emerald-600'">
                Verdict: {{ customExplainOutput.verdict }}
              </span>
              <span class="text-slate-600">Rows Examined: {{ customExplainOutput.total_rows_examined }}</span>
            </div>
            <div class="text-slate-600 mb-2">
              <span v-for="(iss, i) in customExplainOutput.issues" :key="i" class="block">• {{ iss }}</span>
            </div>
            <div v-if="customExplainOutput.recommended_index" class="bg-emerald-50 p-2 rounded border border-emerald-100 text-emerald-800 font-mono">
              <strong>Index Recommendation:</strong> {{ customExplainOutput.recommended_index }}
            </div>
          </div>
        </div>
      </div>
    </div>

    <!-- AI Provider Settings Modal -->
    <div v-if="showAISettingsModal" class="modal-backdrop" @click="showAISettingsModal = false">
      <div class="modal-card" @click.stop>
        <div class="modal-header">
          <div class="modal-title">
            <Sparkles :size="16" class="text-purple-600" />
            <span>AI & LLM Provider Configuration</span>
          </div>
          <button type="button" class="btn-close-modal" @click="showAISettingsModal = false">×</button>
        </div>

        <div class="modal-body">
          <p class="modal-desc">
            PerfProof AI works natively out-of-the-box using live Frappe Schema Introspection (0 API cost, instant latency). You can also configure external LLM providers (Anthropic Claude, OpenAI / GPT-4o, or local Ollama) for custom natural language reasoning.
          </p>

          <div class="field-group mt-3">
            <label class="label">AI Engine / Provider</label>
            <select v-model="aiSettings.ai_provider" class="form-input">
              <option value="Built-in">Built-in Schema Introspection Engine (Recommended · No Key Needed)</option>
              <option value="Anthropic">Anthropic (Claude 3.5 / 3.7)</option>
              <option value="OpenAI-compatible">OpenAI-compatible / Ollama / LocalAI</option>
            </select>
          </div>

          <div v-if="aiSettings.ai_provider !== 'Built-in'" class="field-group mt-3">
            <label class="label">Model Identifier</label>
            <input
              v-model="aiSettings.ai_model"
              type="text"
              placeholder="e.g. claude-3-5-sonnet-20241022 or gpt-4o"
              class="form-input"
            />
          </div>

          <div v-if="aiSettings.ai_provider === 'OpenAI-compatible'" class="field-group mt-3">
            <label class="label">Custom API Base URL (Optional, for Ollama/vLLM)</label>
            <input
              v-model="aiSettings.ai_base_url"
              type="text"
              placeholder="e.g. http://localhost:11434/v1"
              class="form-input"
            />
          </div>

          <div v-if="aiSettings.ai_provider !== 'Built-in'" class="field-group mt-3">
            <label class="label">API Key</label>
            <input
              v-model="aiSettings.ai_api_key"
              type="password"
              placeholder="sk-ant-... or sk-..."
              class="form-input font-mono"
            />
          </div>
        </div>

        <div class="modal-footer">
          <button type="button" class="btn btn-secondary" @click="showAISettingsModal = false">
            Cancel
          </button>
          <button type="button" class="btn btn-primary" :disabled="isSavingAISettings" @click="saveAISettings">
            <Save :size="14" />
            <span>{{ isSavingAISettings ? 'Saving...' : 'Save Configuration' }}</span>
          </button>
        </div>
      </div>
    </div>

    <!-- Sticky Bottom Navigation Bar -->
    <div class="bottom-step-bar">
      <div class="bsb-message">
        <CheckCircle2 :size="16" class="text-emerald" />
        <span>{{ telemetry.totals.samples > 0 ? 'Load test complete — proceed to executive readiness report.' : 'Configure concurrency parameters and distributed workers above, then launch load test.' }}</span>
      </div>
      <button type="button" class="btn-step-next" @click="goToReports">
        <span>Next: Go-live report</span>
        <ArrowRight :size="15" />
      </button>
    </div>
  </div>
</template>

<style scoped>
.load-test-view {
  display: flex;
  flex-direction: column;
  gap: 16px;
  color: #0f172a;
}

/* --- Module Nav Bar --- */
.module-nav-bar {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 6px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  position: sticky;
  top: 0;
  z-index: 40;
}
.nav-tabs-group {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.nav-tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 8px 14px;
  font-size: 0.8125rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.nav-tab-btn:hover {
  background: #f8fafc;
  color: #0f172a;
  border-color: #e2e8f0;
}
.nav-tab-btn.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
  box-shadow: 0 2px 4px rgba(37, 99, 235, 0.2);
}
.nav-tab-btn.ai-tab.active {
  background: linear-gradient(135deg, #7c3aed 0%, #4f46e5 100%);
  border-color: #6d28d9;
  box-shadow: 0 2px 4px rgba(109, 40, 217, 0.25);
}
.ai-spark-pill {
  font-size: 0.65rem;
  padding: 1px 6px;
  border-radius: 10px;
  background: rgba(255, 255, 255, 0.25);
  font-weight: 700;
  letter-spacing: 0.02em;
}

.nav-target-indicator {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 20px;
  font-size: 0.75rem;
}
.target-label {
  color: #64748b;
  font-weight: 500;
}
.target-val {
  font-weight: 600;
  color: #0f172a;
}
.live-dot {
  width: 7px;
  height: 7px;
  border-radius: 50%;
  background: #10b981;
  box-shadow: 0 0 0 2px rgba(16, 185, 129, 0.2);
}

/* --- Toast Banners --- */
.toast-banner {
  display: flex;
  align-items: center;
  gap: 10px;
  padding: 10px 14px;
  border-radius: 8px;
  font-size: 0.8125rem;
  font-weight: 500;
}
.toast-success {
  background: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}
.toast-danger {
  background: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}

/* --- Studio Container (Spacious, Clean, Friendly) --- */
.studio-container {
  display: flex;
  flex-direction: column;
  gap: 20px;
  max-width: 1280px;
  margin: 0 auto;
  width: 100%;
  padding-bottom: 90px;
}

/* Studio Header Card */
.studio-header-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 20px 24px;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
.shc-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.shc-badge-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.studio-mode-pill {
  font-size: 0.675rem;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.05em;
  padding: 2px 8px;
  background: #eff6ff;
  color: #1d4ed8;
  border-radius: 6px;
  border: 1px solid #bfdbfe;
}
.target-indicator-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 0.725rem;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 600;
  padding: 2px 8px;
  background: #ecfdf5;
  color: #065f46;
  border-radius: 6px;
  border: 1px solid #a7f3d0;
}
.studio-title {
  font-size: 1.25rem;
  font-weight: 800;
  color: #0f172a;
  letter-spacing: -0.01em;
  margin: 2px 0 0 0;
}
.studio-desc {
  font-size: 0.8125rem;
  color: #64748b;
  margin: 0;
  max-width: 650px;
}
.shc-actions {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-shrink: 0;
}
.btn-view-results {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 16px;
  background: #f8fafc;
  color: #2563eb;
  border: 1px solid #bfdbfe;
  font-size: 0.8125rem;
  font-weight: 700;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.btn-view-results:hover {
  background: #eff6ff;
  border-color: #93c5fd;
}
.btn-view-results-running {
  background: #ecfdf5;
  color: #047857;
  border-color: #86efac;
}
.btn-launch-primary {
  padding: 9px 18px;
  font-size: 0.85rem;
  font-weight: 700;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  border: 1px solid #1d4ed8;
  box-shadow: 0 2px 6px rgba(37, 99, 235, 0.3);
}
.btn-launch-primary:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.4);
}

/* Step Cards */
.step-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}
.step-card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 16px 20px;
  border-bottom: 1px solid #f1f5f9;
  background: #ffffff;
}
.step-head-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.step-number-badge {
  width: 28px;
  height: 28px;
  border-radius: 50%;
  background: #0f172a;
  color: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
  font-weight: 800;
  font-size: 0.8125rem;
  flex-shrink: 0;
}
.step-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.step-subtitle {
  font-size: 0.775rem;
  color: #64748b;
  margin: 2px 0 0 0;
}
.step-card-body {
  padding: 20px;
}

/* Scenario Mode Toggle */
.scenario-mode-toggle {
  display: flex;
  background: #f1f5f9;
  padding: 3px;
  border-radius: 8px;
  gap: 2px;
}
.mode-toggle-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 0.775rem;
  font-weight: 600;
  color: #64748b;
  background: transparent;
  border: none;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.mode-toggle-btn.active {
  background: #ffffff;
  color: #0f172a;
  box-shadow: 0 1px 2px rgba(0, 0, 0, 0.08);
}
.mode-toggle-btn.ai-mode-btn.active {
  color: #7c3aed;
}

/* Templates Spacious Grid */
.templates-spacious-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(260px, 1fr));
  gap: 14px;
}
.tpl-spacious-card {
  padding: 16px 18px;
  background: var(--surface, #ffffff);
  border: 1px solid var(--border, #e2e8f0);
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 145px;
  box-sizing: border-box;
}
.tpl-spacious-card:hover {
  border-color: var(--brand, #2563eb);
  box-shadow: 0 4px 12px rgba(0, 0, 0, 0.05);
}
.tpl-spacious-card.selected {
  border-color: var(--brand, #2563eb);
  background: var(--brand-light, #eff6ff);
  box-shadow: 0 0 0 1px var(--brand, #2563eb);
}
.tsc-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.tsc-radio {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  border: 1.5px solid #cbd5e1;
  background: #ffffff;
  display: flex;
  align-items: center;
  justify-content: center;
}
.tpl-spacious-card.selected .tsc-radio {
  background: #2563eb;
  border-color: #2563eb;
}
.tsc-badge {
  font-size: 0.675rem;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 4px;
  background: #f1f5f9;
  color: #475569;
}
.tsc-title {
  font-size: 0.875rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.tsc-desc {
  font-size: 0.775rem;
  color: #64748b;
  margin: 4px 0 12px 0;
  flex: 1;
  line-height: 1.4;
}
.tsc-footer {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.725rem;
  color: #64748b;
  border-top: 1px solid #f1f5f9;
  padding-top: 8px;
}
.tsc-dot { color: #cbd5e1; }

/* AI Spacious Synthesizer */
.ai-spacious-synthesizer {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.ai-prompt-box {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ai-prompt-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.8125rem;
  font-weight: 600;
  color: #334155;
}
.ai-input-action-row {
  display: flex;
  gap: 12px;
  align-items: flex-start;
}
.ai-spacious-textarea {
  flex: 1;
  padding: 10px 14px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  font-size: 0.85rem;
  outline: none;
  font-family: inherit;
  resize: vertical;
}
.ai-spacious-textarea:focus {
  border-color: #7c3aed;
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.15);
}
.btn-ai-synthesize-large {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 12px 20px;
  background: linear-gradient(135deg, #7c3aed 0%, #6d28d9 100%);
  color: #ffffff;
  border: none;
  border-radius: 8px;
  font-size: 0.85rem;
  font-weight: 700;
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
  box-shadow: 0 2px 6px rgba(124, 58, 237, 0.25);
}
.btn-ai-synthesize-large:hover:not(:disabled) {
  opacity: 0.95;
  transform: translateY(-1px);
}
.quick-prompts-row {
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}
.qp-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
}
.qp-tags {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.qp-pill {
  font-size: 0.725rem;
  padding: 4px 10px;
  background: #f8fafc;
  color: #475569;
  border: 1px solid #e2e8f0;
  border-radius: 20px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.qp-pill:hover {
  background: #f5f3ff;
  color: #6d28d9;
  border-color: #ddd6fe;
}
.ai-result-deck {
  background: #fbfbfe;
  border: 1px solid #ddd6fe;
  border-radius: 10px;
  padding: 14px;
}
.deck-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 10px;
}
.deck-title-group {
  display: flex;
  align-items: center;
  gap: 8px;
}
.deck-tag {
  font-size: 0.725rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
}
.deck-doctype-badge {
  font-size: 0.8125rem;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 6px;
  background: #7c3aed;
  color: #ffffff;
}
.deck-endpoint-badge {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.75rem;
  padding: 2px 8px;
  border-radius: 6px;
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
}
.deck-payload-box {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
}
.payload-box-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
}
.pbh-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: #334155;
}
.deck-code-block {
  margin: 0;
  padding: 12px 14px;
  background: #0f172a;
  color: #38bdf8;
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.75rem;
  max-height: 200px;
  overflow-y: auto;
  line-height: 1.45;
}

/* Concurrency Slider & Params */
.vu-slider-control-card {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 16px 20px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.vu-slider-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.vsh-title {
  font-size: 0.85rem;
  font-weight: 700;
  color: #0f172a;
}
.vsh-value {
  font-size: 1.25rem;
  font-weight: 800;
  color: #2563eb;
}
.vu-range-slider {
  width: 100%;
  height: 6px;
  accent-color: #2563eb;
  cursor: pointer;
}
.vu-presets-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.vp-label {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
}
.vp-buttons {
  display: flex;
  gap: 6px;
}
.vp-btn {
  padding: 4px 10px;
  font-size: 0.725rem;
  font-weight: 600;
  background: #ffffff;
  color: #334155;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.vp-btn:hover {
  background: #f1f5f9;
  border-color: #94a3b8;
}
.vp-btn.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
}
.concurrency-params-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 14px;
}
.param-tile {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px;
  display: flex;
  flex-direction: column;
}
.param-tile-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.param-tile-label {
  font-size: 0.675rem;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.03em;
}
.param-input-wrap {
  display: flex;
  align-items: baseline;
  gap: 6px;
  margin-bottom: 6px;
}
.param-num-input {
  width: 90px;
  padding: 6px 10px;
  font-size: 1.15rem;
  font-weight: 800;
  color: #0f172a;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  outline: none;
}
.param-num-input:focus {
  border-color: #2563eb;
}
.param-unit {
  font-size: 0.775rem;
  color: #64748b;
  font-weight: 500;
}
.param-hint {
  font-size: 0.7rem;
  color: #94a3b8;
}
.secondary-params-row {
  display: flex;
  gap: 20px;
  padding-top: 12px;
  border-top: 1px solid #f1f5f9;
}
.sec-param-field {
  display: flex;
  align-items: center;
  gap: 10px;
}
.sec-label {
  font-size: 0.8rem;
  font-weight: 600;
  color: #334155;
}
.sec-select, .sec-input {
  padding: 6px 10px;
  font-size: 0.8rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  outline: none;
}

/* Spacious Samplers */
.spacious-samplers-list {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.spacious-sampler-card {
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  overflow: hidden;
  background: #ffffff;
}
.ssc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  background: #f8fafc;
  cursor: pointer;
  user-select: none;
  border-bottom: 1px solid #f1f5f9;
}
.ssc-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.ssc-step-num {
  font-size: 0.775rem;
  font-weight: 700;
  color: #64748b;
}
.ssc-name {
  font-size: 0.875rem;
  font-weight: 700;
  color: #0f172a;
}
.ssc-endpoint {
  font-family: 'JetBrains Mono', monospace;
  font-size: 0.75rem;
  color: #64748b;
  margin-left: 8px;
}
.ssc-body {
  padding: 16px 20px;
}
.correlation-spacious-box {
  background: #fbfbfe;
  border: 1px solid #ddd6fe;
  border-radius: 8px;
  padding: 14px;
}
.csb-header {
  display: flex;
  align-items: center;
  gap: 6px;
}
.csb-title {
  font-size: 0.775rem;
  font-weight: 700;
  color: #6d28d9;
}
.csb-fields-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 140px;
  gap: 12px;
}

/* Sticky Bottom Launch Ribbon */
.sticky-launch-ribbon {
  position: fixed;
  bottom: 0;
  left: 250px;
  right: 0;
  background: rgba(255, 255, 255, 0.95);
  backdrop-filter: blur(8px);
  border-top: 1px solid #e2e8f0;
  padding: 14px 32px;
  display: flex;
  justify-content: space-between;
  align-items: center;
  z-index: 45;
  box-shadow: 0 -4px 12px rgba(0, 0, 0, 0.04);
}
.slr-left {
  display: flex;
  align-items: center;
  gap: 8px;
}
.slr-plan-title {
  font-size: 0.875rem;
  font-weight: 800;
  color: #0f172a;
}
.slr-bullet { color: #94a3b8; }
.slr-spec {
  font-size: 0.8125rem;
  color: #475569;
}
.slr-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.btn-launch-big {
  display: inline-flex;
  align-items: center;
  gap: 8px;
  padding: 10px 22px;
  font-size: 0.9rem;
  font-weight: 800;
  background: linear-gradient(135deg, #2563eb 0%, #1d4ed8 100%);
  color: #ffffff;
  border: 1px solid #1d4ed8;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
  box-shadow: 0 4px 12px rgba(37, 99, 235, 0.35);
}
.btn-launch-big:hover:not(:disabled) {
  transform: translateY(-1px);
  box-shadow: 0 6px 16px rgba(37, 99, 235, 0.45);
}

/* --- Results Container (Spacious Full-Width Cockpit) --- */
.results-container {
  display: flex;
  flex-direction: column;
  gap: 16px;
  max-width: 1400px;
  margin: 0 auto;
  width: 100%;
}
.results-header-card {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #ffffff;
  padding: 16px 22px;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
}
.rhc-left {
  display: flex;
  align-items: center;
  gap: 14px;
}
.btn-back-to-studio {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  font-size: 0.8rem;
  font-weight: 700;
  border-radius: 8px;
}
.rhc-title-group {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.rhc-title {
  font-size: 1.15rem;
  font-weight: 800;
  color: #0f172a;
  margin: 0;
}
.rhc-status-row {
  display: flex;
  align-items: center;
  gap: 10px;
}
.run-status-badge {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 0.675rem;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 6px;
  letter-spacing: 0.04em;
}
.run-status-badge.st-running {
  background: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}
.run-status-badge.st-completed {
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
}
.rhc-run-id, .rhc-target {
  font-size: 0.725rem;
  color: #64748b;
  font-family: 'JetBrains Mono', monospace;
}
.rhc-actions {
  display: flex;
  align-items: center;
  gap: 8px;
}

/* Live Progress Card */
.live-progress-card {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  padding: 12px 16px;
  display: flex;
  flex-direction: column;
  gap: 6px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
}
.lpc-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  font-size: 0.75rem;
  font-weight: 600;
}
.lpc-label { color: #334155; }
.lpc-time {
  color: #2563eb;
  font-family: 'JetBrains Mono', monospace;
  font-weight: 700;
}
.lpc-bar-track {
  width: 100%;
  height: 8px;
  background: #f1f5f9;
  border-radius: 9999px;
  overflow: hidden;
}
.lpc-bar-fill {
  height: 100%;
  background: linear-gradient(90deg, #2563eb 0%, #10b981 100%);
  border-radius: 9999px;
  transition: width 0.8s ease;
}

/* Results KPI Grid (Full Width) */
.results-kpi-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 14px;
}
.kpi-card {
  background: var(--surface, #ffffff);
  border: 1px solid var(--border, #e2e8f0);
  border-radius: 8px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  justify-content: space-between;
  min-height: 116px;
  box-sizing: border-box;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
  transition: all 0.2s ease;
}
.kpi-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06);
  border-color: #cbd5e1;
}
.kpi-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.kpi-title {
  font-size: 0.675rem;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.03em;
}
.kpi-icon {
  width: 30px;
  height: 30px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.kpi-value-row {
  display: flex;
  align-items: baseline;
  gap: 4px;
}
.kpi-number {
  font-family: 'JetBrains Mono', monospace;
  font-variant-numeric: tabular-nums;
  font-size: 1.5rem;
  font-weight: 800;
  color: var(--ink, #0f172a);
  letter-spacing: -0.02em;
}
.kpi-sub, .kpi-unit {
  font-size: 0.8125rem;
  color: #64748b;
  font-weight: 600;
}
.kpi-footer {
  font-size: 0.725rem;
  color: #64748b;
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 5px;
}
.pulse-indicator {
  width: 8px;
  height: 8px;
  border-radius: 50%;
  background: #10b981;
  animation: pulse 1.2s infinite;
}
.pulse-indicator-inline {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #2563eb;
  animation: pulse 1.2s infinite;
}

/* Full Results Card & Tabs */
.full-results-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  overflow: hidden;
  min-height: 520px;
}
.frc-head {
  padding: 10px 18px;
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
}
.frc-tabs {
  display: flex;
  gap: 6px;
}
.frc-tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 7px;
  padding: 8px 14px;
  font-size: 0.8125rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 8px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.frc-tab-btn:hover {
  background: #f1f5f9;
  color: #0f172a;
}
.frc-tab-btn.active {
  background: #0f172a;
  color: #ffffff;
}
.frc-tab-btn.ai-tab.active {
  background: #7c3aed;
  color: #ffffff;
}
.tree-badge {
  font-size: 0.65rem;
  padding: 1px 6px;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 10px;
}
.frc-panel {
  padding: 0;
}

/* --- Buttons --- */
.btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 8px 14px;
  font-size: 0.8125rem;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
  border: 1px solid transparent;
}
.btn-sm {
  padding: 5px 10px;
  font-size: 0.75rem;
}
.btn-primary {
  background: #2563eb;
  color: #ffffff;
}
.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}
.btn-secondary {
  background: #ffffff;
  color: #334155;
  border-color: #cbd5e1;
}
.btn-secondary:hover:not(:disabled) {
  background: #f8fafc;
  color: #0f172a;
}
.btn-danger {
  background: #dc2626;
  color: #ffffff;
}
.btn-danger:hover {
  background: #b91c1c;
}
.btn:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}

/* --- AI Quick Bar --- */
.ai-quick-bar {
  display: flex;
  align-items: center;
  gap: 12px;
  background: linear-gradient(135deg, #fbfbfe 0%, #f5f3ff 100%);
  padding: 10px 16px;
  border: 1px solid #ddd6fe;
  border-radius: 10px;
}
.ai-bar-label {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 0.8125rem;
  white-space: nowrap;
}
.ai-prompt-input-wrap {
  display: flex;
  flex: 1;
  gap: 8px;
}
.ai-input {
  flex: 1;
  padding: 7px 12px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-size: 0.8125rem;
  outline: none;
  background: #ffffff;
}
.ai-input:focus {
  border-color: #7c3aed;
  box-shadow: 0 0 0 2px rgba(124, 58, 237, 0.15);
}
.btn-ai-generate {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 7px 14px;
  background: #7c3aed;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-size: 0.8125rem;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
  white-space: nowrap;
}
.btn-ai-generate:hover:not(:disabled) {
  background: #6d28d9;
}

/* AI Generated Banner */
.ai-generated-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  background: #f5f3ff;
  border: 1px solid #c4b5fd;
  border-radius: 8px;
  padding: 10px 14px;
}
.ai-gen-left {
  display: flex;
  align-items: center;
  gap: 10px;
}
.ai-gen-title {
  font-size: 0.875rem;
  font-weight: 700;
  color: #4c1d95;
}
.ai-gen-sub {
  font-size: 0.75rem;
  color: #6d28d9;
}
.ai-gen-actions {
  display: flex;
  gap: 8px;
}
.btn-ai-load {
  background: #ffffff;
  color: #6d28d9;
  border: 1px solid #c4b5fd;
  padding: 5px 10px;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
}
.btn-ai-exec {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: #7c3aed;
  color: #ffffff;
  border: none;
  padding: 5px 12px;
  font-size: 0.75rem;
  font-weight: 600;
  border-radius: 6px;
  cursor: pointer;
}

/* --- Template Strip --- */
.template-selector-strip {
  display: flex;
  align-items: center;
  gap: 10px;
  background: #ffffff;
  padding: 8px 14px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
}
.strip-label {
  font-size: 0.775rem;
  font-weight: 600;
  color: #64748b;
  white-space: nowrap;
}
.strip-pills {
  display: flex;
  gap: 6px;
  flex-wrap: wrap;
}
.strip-pill {
  padding: 5px 12px;
  font-size: 0.775rem;
  font-weight: 500;
  background: #f8fafc;
  color: #334155;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.strip-pill:hover {
  background: #f1f5f9;
  color: #0f172a;
}
.strip-pill.active {
  background: #2563eb;
  color: #ffffff;
  border-color: #2563eb;
  font-weight: 600;
}

/* --- Live KPI Metrics Grid --- */
.metrics-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 12px;
}
.metric-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 12px;
  padding: 16px;
  display: flex;
  flex-direction: column;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.03);
  transition: all 0.2s ease;
}
.metric-card:hover {
  transform: translateY(-2px);
  box-shadow: 0 6px 16px rgba(0, 0, 0, 0.06);
  border-color: #cbd5e1;
}
.metric-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 8px;
}
.metric-title {
  font-size: 0.675rem;
  font-weight: 700;
  color: #64748b;
  letter-spacing: 0.03em;
}
.metric-icon-wrap {
  width: 28px;
  height: 28px;
  border-radius: 8px;
  display: flex;
  align-items: center;
  justify-content: center;
}
.icon-blue { background: #eff6ff; color: #2563eb; }
.icon-emerald { background: #ecfdf5; color: #059669; }
.icon-indigo { background: #e0e7ff; color: #4338ca; }
.icon-rose { background: #fee2e2; color: #dc2626; }
.icon-purple { background: #f5f3ff; color: #7c3aed; }
.icon-slate { background: #f1f5f9; color: #64748b; }

.metric-value-row {
  display: flex;
  align-items: baseline;
  gap: 4px;
}
.val-number {
  font-size: 1.45rem;
  font-weight: 700;
  color: #0f172a;
  letter-spacing: -0.02em;
}
.val-divider {
  color: #94a3b8;
  font-size: 1.1rem;
}
.val-target, .val-unit {
  font-size: 0.8125rem;
  color: #64748b;
  font-weight: 500;
}
.metric-footer-note {
  font-size: 0.725rem;
  color: #64748b;
  margin-top: 6px;
  display: flex;
  align-items: center;
  gap: 5px;
}
.status-running-pulse {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #2563eb;
  animation: pulse 1.2s infinite;
}
@keyframes pulse {
  0% { transform: scale(0.9); opacity: 0.6; }
  50% { transform: scale(1.3); opacity: 1; }
  100% { transform: scale(0.9); opacity: 0.6; }
}

/* --- Workspace Layout --- */
.workspace-layout {
  display: grid;
  grid-template-columns: minmax(0, 1.05fr) minmax(0, 1.15fr);
  gap: 18px;
  align-items: start;
}
.builder-column, .results-column {
  display: flex;
  flex-direction: column;
  gap: 16px;
}

/* --- Cards Common --- */
.card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  box-shadow: 0 1px 3px rgba(0, 0, 0, 0.04);
  overflow: hidden;
}
.card-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 12px 16px;
  border-bottom: 1px solid #f1f5f9;
  background: #ffffff;
}
.head-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.875rem;
  font-weight: 700;
  color: #0f172a;
}
.head-badge {
  font-size: 0.7rem;
  font-weight: 600;
  color: #2563eb;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  padding: 2px 7px;
  border-radius: 10px;
}
.card-content {
  padding: 16px;
}

/* --- Form Inputs --- */
.grid-3 {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
}
.form-row-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
}
.field-group {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.label {
  font-size: 0.725rem;
  font-weight: 600;
  color: #475569;
}
.form-input {
  padding: 6px 10px;
  font-size: 0.8125rem;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  outline: none;
  background: #ffffff;
  color: #0f172a;
}
.form-input:focus {
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
}

/* --- Samplers List --- */
.samplers-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
  padding: 14px;
}
.btn-add-sampler {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 0.75rem;
  font-weight: 600;
  background: #eff6ff;
  color: #2563eb;
  border: 1px solid #bfdbfe;
  border-radius: 6px;
  padding: 4px 10px;
  cursor: pointer;
}
.btn-add-sampler:hover {
  background: #dbeafe;
}
.sampler-item {
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  overflow: hidden;
  background: #ffffff;
}
.sampler-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 12px;
  background: #f8fafc;
  cursor: pointer;
  user-select: none;
}
.sampler-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
  overflow: hidden;
}
.step-num {
  font-size: 0.775rem;
  font-weight: 700;
  color: #64748b;
}
.method-chip {
  font-size: 0.675rem;
  font-weight: 700;
  padding: 2px 6px;
  border-radius: 4px;
  text-transform: uppercase;
}
.method-chip.get { background: #dbeafe; color: #1e40af; }
.method-chip.post { background: #dcfce7; color: #166534; }
.method-chip.put { background: #fef3c7; color: #92400e; }
.method-chip.patch { background: #ffedd5; color: #9a3412; }
.method-chip.delete { background: #fee2e2; color: #991b1b; }

.sampler-name {
  font-size: 0.8125rem;
  font-weight: 600;
  color: #0f172a;
}
.sampler-endpoint-preview {
  font-size: 0.725rem;
  color: #94a3b8;
  font-family: monospace;
  max-width: 140px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.btn-trash {
  background: transparent;
  border: none;
  color: #94a3b8;
  cursor: pointer;
  padding: 4px;
  border-radius: 4px;
}
.btn-trash:hover {
  color: #dc2626;
  background: #fee2e2;
}
.sampler-body {
  padding: 12px;
  border-top: 1px solid #f1f5f9;
  background: #ffffff;
}

.correlation-box {
  background: #fbfbfe;
  border: 1px solid #ddd6fe;
  border-radius: 6px;
  padding: 10px;
}
.correlation-header {
  display: flex;
  align-items: center;
  gap: 6px;
}
.correlation-grid {
  display: grid;
  grid-template-columns: 1fr 1fr 110px;
  gap: 10px;
}

/* --- Results Card & Header Tabs --- */
.results-card {
  min-height: 520px;
}
.results-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 10px 14px;
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
}
.results-tabs {
  display: flex;
  gap: 4px;
}
.res-tab-btn {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 12px;
  font-size: 0.775rem;
  font-weight: 600;
  color: #475569;
  background: transparent;
  border: 1px solid transparent;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.res-tab-btn:hover {
  background: #f1f5f9;
  color: #0f172a;
}
.res-tab-btn.active {
  background: #0f172a;
  color: #ffffff;
}
.res-tab-btn.ai-diag-tab.active {
  background: #7c3aed;
  color: #ffffff;
}
.tree-count-badge {
  font-size: 0.65rem;
  padding: 1px 6px;
  background: rgba(255, 255, 255, 0.25);
  border-radius: 10px;
}
.diag-ready-dot {
  width: 6px;
  height: 6px;
  border-radius: 50%;
  background: #10b981;
}

.export-actions {
  display: flex;
  gap: 6px;
}
.btn-export {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  font-size: 0.725rem;
  font-weight: 600;
  padding: 4px 10px;
  background: #f8fafc;
  color: #334155;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  cursor: pointer;
}
.btn-export:hover {
  background: #f1f5f9;
  color: #0f172a;
}

/* --- JMeter Aggregate Report Table --- */
.tab-panel {
  padding: 0;
}
.table-responsive {
  overflow-x: auto;
}
.jmeter-data-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 0.775rem;
}
.jmeter-data-table th {
  background: #0f172a;
  color: #f8fafc;
  font-weight: 600;
  padding: 9px 12px;
  text-align: right;
  white-space: nowrap;
}
.jmeter-data-table th.text-left {
  text-align: left;
}
.jmeter-data-table td {
  padding: 9px 12px;
  text-align: right;
  border-bottom: 1px solid #f1f5f9;
  white-space: nowrap;
}
.jmeter-data-table td.text-left {
  text-align: left;
}
.jmeter-data-table tr:hover td {
  background: #f8fafc;
}
.table-total-row td {
  background: #eff6ff !important;
  border-top: 2px solid #93c5fd;
  border-bottom: none;
}

.latency-badge {
  display: inline-block;
  padding: 2px 6px;
  border-radius: 4px;
  font-weight: 600;
  font-size: 0.725rem;
}
.lat-low { background: #dcfce7; color: #166534; }
.lat-med { background: #fef3c7; color: #92400e; }
.lat-high { background: #fee2e2; color: #991b1b; }

/* Empty state */
.empty-state-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 60px 20px;
  text-align: center;
}
.empty-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  margin: 10px 0 4px 0;
}
.empty-desc {
  font-size: 0.8125rem;
  color: #64748b;
  max-width: 440px;
  margin: 0;
  line-height: 1.45;
}

/* --- Pre-Flight Execution Preview Card --- */
.preflight-card {
  padding: 24px 20px;
  display: flex;
  flex-direction: column;
  gap: 16px;
  background: linear-gradient(135deg, #ffffff 0%, #f8fafc 100%);
}
.preflight-top {
  display: flex;
  align-items: center;
  gap: 14px;
}
.preflight-icon-box {
  width: 44px;
  height: 44px;
  border-radius: 10px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  display: flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.preflight-title {
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
  margin: 0;
}
.preflight-desc {
  font-size: 0.775rem;
  color: #64748b;
  margin: 2px 0 0 0;
}
.preflight-specs-row {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 10px;
  background: #f1f5f9;
  padding: 12px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}
.preflight-spec-pill {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.psp-lbl {
  font-size: 0.65rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
}
.psp-val {
  font-size: 0.825rem;
  font-weight: 700;
  color: #0f172a;
}
.preflight-steps-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.preflight-steps-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: #475569;
}
.preflight-steps-scroll {
  display: flex;
  flex-direction: column;
  gap: 6px;
  max-height: 220px;
  overflow-y: auto;
}
.preflight-step-item {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 8px 12px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
}
.psi-idx {
  font-size: 0.7rem;
  font-weight: 700;
  color: #64748b;
  width: 16px;
}
.method-chip-mini {
  font-size: 0.65rem;
  font-weight: 800;
  padding: 1px 5px;
  border-radius: 3px;
  text-transform: uppercase;
}
.method-chip-mini.get { background: #eff6ff; color: #1d4ed8; }
.method-chip-mini.post { background: #ecfdf5; color: #047857; }
.method-chip-mini.put { background: #fef3c7; color: #b45309; }
.method-chip-mini.delete { background: #fee2e2; color: #b91c1c; }
.psi-name {
  font-size: 0.775rem;
  font-weight: 600;
  color: #0f172a;
}
.preflight-cta-box {
  display: flex;
  justify-content: flex-end;
}
.btn-launch-preflight {
  width: 100%;
  height: 42px;
  justify-content: center;
  font-size: 0.875rem;
}

/* --- Results Tree Split Pane --- */
.tree-container {
  display: grid;
  grid-template-columns: 280px 1fr;
  min-height: 480px;
  border-top: 1px solid #f1f5f9;
}
.tree-sidebar {
  border-right: 1px solid #e2e8f0;
  max-height: 520px;
  overflow-y: auto;
  background: #f8fafc;
}
.tree-node {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  padding: 10px 12px;
  border-bottom: 1px solid #f1f5f9;
  cursor: pointer;
  transition: all 0.1s ease;
}
.tree-node:hover {
  background: #f1f5f9;
}
.tree-node.active {
  background: #eff6ff;
  border-left: 3px solid #2563eb;
}
.node-meta {
  display: flex;
  flex-direction: column;
}
.node-name {
  font-size: 0.775rem;
  font-weight: 600;
  color: #0f172a;
}
.node-details {
  font-size: 0.7rem;
  color: #64748b;
  margin-top: 2px;
}

.tree-inspector {
  padding: 16px;
  max-height: 520px;
  overflow-y: auto;
  background: #ffffff;
}
.inspector-card {
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.inspector-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding-bottom: 10px;
  border-bottom: 1px solid #f1f5f9;
}
.top-url {
  display: flex;
  align-items: center;
  gap: 8px;
}
.url-text {
  font-size: 0.8125rem;
  font-weight: 600;
  font-family: monospace;
}
.status-badge {
  font-size: 0.725rem;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 6px;
}
.st-success { background: #dcfce7; color: #166534; }
.st-error { background: #fee2e2; color: #991b1b; }

.inspector-section {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.section-label {
  font-size: 0.7rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
}
.code-block {
  margin: 0;
  padding: 10px;
  background: #0f172a;
  color: #f8fafc;
  border-radius: 6px;
  font-size: 0.75rem;
  font-family: monospace;
  overflow-x: auto;
  white-space: pre-wrap;
}
.error-block {
  background: #fef2f2;
  color: #991b1b;
  border: 1px solid #fecaca;
}
.inspector-empty {
  color: #94a3b8;
  font-size: 0.8125rem;
  text-align: center;
  padding: 80px 0;
}

/* --- AI Diagnostics Tab View --- */
.diagnostics-view {
  padding: 16px;
  display: flex;
  flex-direction: column;
  gap: 14px;
}
.verdict-banner {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  border-radius: 10px;
  border: 1px solid transparent;
}
.verdict-healthy {
  background: #ecfdf5;
  border-color: #a7f3d0;
  color: #065f46;
}
.verdict-degraded {
  background: #fffbeb;
  border-color: #fde68a;
  color: #92400e;
}
.verdict-breaking_point_reached {
  background: #fef2f2;
  border-color: #fecaca;
  color: #991b1b;
}

.verdict-left {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.verdict-badge {
  display: inline-block;
  font-size: 0.75rem;
  font-weight: 800;
  letter-spacing: 0.05em;
  text-transform: uppercase;
}
.verdict-summary {
  font-size: 0.8125rem;
  font-weight: 500;
}
.verdict-capacity {
  display: flex;
  flex-direction: column;
  align-items: flex-end;
}
.cap-label {
  font-size: 0.675rem;
  font-weight: 600;
  text-transform: uppercase;
  opacity: 0.8;
}
.cap-val {
  font-size: 1.1rem;
  font-weight: 700;
}

.diag-section-title {
  font-size: 0.8125rem;
  font-weight: 700;
  color: #0f172a;
}
.findings-list {
  display: flex;
  flex-direction: column;
  gap: 10px;
}
.finding-card {
  padding: 12px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
}
.finding-top {
  display: flex;
  justify-content: space-between;
  margin-bottom: 4px;
}
.finding-type {
  font-size: 0.8125rem;
  font-weight: 700;
  color: #0f172a;
}
.sev-badge {
  font-size: 0.65rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 4px;
}
.sev-critical .sev-badge { background: #fee2e2; color: #991b1b; }
.sev-warning .sev-badge { background: #fef3c7; color: #92400e; }
.sev-info .sev-badge { background: #eff6ff; color: #1e40af; }
.finding-msg {
  font-size: 0.775rem;
  color: #334155;
  margin: 0;
}
.finding-impact {
  font-size: 0.725rem;
  color: #64748b;
  margin-top: 4px;
}

.recs-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 12px;
}
.recs-list {
  list-style: none;
  padding: 0;
  margin: 0;
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.rec-item {
  display: flex;
  align-items: flex-start;
  gap: 8px;
  font-size: 0.775rem;
  color: #1e293b;
}

/* --- AI Studio Module (Module 2) --- */
.ai-studio-grid {
  display: grid;
  grid-template-columns: 480px 1fr;
  gap: 16px;
  margin-top: 14px;
}
.presets-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.preset-card {
  padding: 10px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #f8fafc;
  cursor: pointer;
  transition: all 0.15s ease;
}
.preset-card:hover {
  background: #f5f3ff;
  border-color: #c4b5fd;
}
.preset-head {
  display: flex;
  justify-content: space-between;
  align-items: center;
  margin-bottom: 4px;
}
.preset-title {
  font-size: 0.75rem;
  font-weight: 700;
  color: #0f172a;
}
.preset-badge {
  font-size: 0.65rem;
  font-weight: 700;
  padding: 1px 5px;
  border-radius: 4px;
  background: #e2e8f0;
  color: #475569;
}
.preset-desc {
  font-size: 0.7rem;
  color: #64748b;
  margin: 0;
  line-height: 1.35;
}
.btn-studio-synthesize {
  width: 100%;
  display: flex;
  align-items: center;
  justify-content: center;
  gap: 8px;
  padding: 11px;
  background: linear-gradient(135deg, #7c3aed 0%, #2563eb 100%);
  color: #ffffff;
  font-size: 0.875rem;
  font-weight: 700;
  border: none;
  border-radius: 8px;
  cursor: pointer;
  box-shadow: 0 2px 6px rgba(124, 58, 237, 0.3);
  transition: all 0.15s ease;
}
.btn-studio-synthesize:hover:not(:disabled) {
  opacity: 0.95;
  transform: translateY(-1px);
}

.synth-specs-grid {
  display: grid;
  grid-template-columns: repeat(5, 1fr);
  gap: 8px;
  background: #f8fafc;
  padding: 10px;
  border-radius: 8px;
  border: 1px solid #e2e8f0;
}
.spec-pill {
  display: flex;
  flex-direction: column;
}
.sp-lbl {
  font-size: 0.65rem;
  font-weight: 600;
  color: #64748b;
  text-transform: uppercase;
}
.sp-val {
  font-size: 0.875rem;
  font-weight: 700;
  color: #0f172a;
}
.synth-samplers-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.synth-sampler-card {
  padding: 10px 12px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  background: #ffffff;
}
.synth-sampler-header {
  display: flex;
  align-items: center;
  gap: 8px;
}
.synth-step-num {
  font-size: 0.725rem;
  font-weight: 700;
  color: #64748b;
}
.synth-sampler-title {
  font-size: 0.8125rem;
  font-weight: 600;
  color: #0f172a;
}
.synth-endpoint {
  font-size: 0.725rem;
  font-family: monospace;
  color: #64748b;
  margin-left: auto;
}
.synth-correlation-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  margin-top: 6px;
  padding: 3px 8px;
  background: #f5f3ff;
  border: 1px solid #ddd6fe;
  border-radius: 4px;
  font-size: 0.7rem;
  color: #6d28d9;
}
.empty-studio-card {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 80px 20px;
  text-align: center;
}

/* --- VABT Module (Module 3) --- */
.vabt-summary-grid {
  display: grid;
  grid-template-columns: repeat(4, 1fr);
  gap: 12px;
  margin-top: 14px;
}
.vabt-summary-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 16px;
  text-align: center;
}
.vsc-title {
  font-size: 0.675rem;
  font-weight: 700;
  letter-spacing: 0.04em;
  color: #64748b;
}
.vsc-value {
  font-size: 1.8rem;
  font-weight: 800;
  margin-top: 4px;
}
.vabt-cases-card {
  margin-top: 14px;
}
.vabt-case-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 16px;
  border-bottom: 1px solid #f1f5f9;
}
.vcr-left {
  display: flex;
  align-items: center;
  gap: 12px;
}
.vcr-info {
  display: flex;
  flex-direction: column;
  gap: 2px;
}
.vcr-title-row {
  display: flex;
  align-items: center;
  gap: 8px;
}
.vcr-id {
  font-size: 0.725rem;
  font-weight: 800;
  color: #2563eb;
  background: #eff6ff;
  padding: 2px 6px;
  border-radius: 4px;
}
.vcr-name {
  font-size: 0.85rem;
  font-weight: 700;
  color: #0f172a;
}
.vcr-cat {
  font-size: 0.675rem;
  color: #64748b;
  background: #f1f5f9;
  padding: 2px 6px;
  border-radius: 4px;
}
.vcr-details {
  font-size: 0.75rem;
  color: #475569;
}
.vcr-right {
  display: flex;
  align-items: center;
  gap: 12px;
}
.vcr-latency {
  font-size: 0.75rem;
  font-weight: 600;
  color: #64748b;
}
.vcr-badge {
  font-size: 0.725rem;
  font-weight: 700;
  padding: 3px 8px;
  border-radius: 6px;
}
.vcr-pass { background: #dcfce7; color: #166534; }
.vcr-fail { background: #fee2e2; color: #991b1b; }

/* --- API Discovery Module (Module 4) --- */
.discovery-search-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  background: #ffffff;
  padding: 10px 14px;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  margin-top: 14px;
}
.discovery-search-input {
  flex: 1;
  border: none;
  outline: none;
  font-size: 0.8125rem;
  color: #0f172a;
}
.doctypes-grid {
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 12px;
  margin-top: 14px;
}
.dt-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px;
  display: flex;
  flex-direction: column;
  gap: 8px;
  transition: all 0.15s ease;
}
.dt-card:hover {
  border-color: #cbd5e1;
  box-shadow: 0 2px 5px rgba(0, 0, 0, 0.04);
}
.dt-top {
  display: flex;
  justify-content: space-between;
  align-items: center;
}
.dt-name {
  font-size: 0.875rem;
  font-weight: 700;
  color: #0f172a;
}
.dt-type-badge {
  font-size: 0.65rem;
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 4px;
}
.badge-standard { background: #f1f5f9; color: #475569; }
.badge-custom { background: #fef3c7; color: #92400e; }

.dt-meta {
  display: flex;
  gap: 12px;
  font-size: 0.725rem;
  color: #64748b;
}
.dt-mand-fields {
  font-size: 0.7rem;
  color: #64748b;
  line-height: 1.35;
}
.dt-mand-label {
  font-weight: 600;
  color: #475569;
}
.dt-mand-list {
  font-family: monospace;
}
.btn-add-to-test {
  margin-top: 4px;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 6px;
  width: 100%;
  padding: 6px;
  font-size: 0.75rem;
  font-weight: 600;
  background: #eff6ff;
  color: #2563eb;
  border: 1px solid #bfdbfe;
  border-radius: 6px;
  cursor: pointer;
  transition: all 0.15s ease;
}
.btn-add-to-test:hover {
  background: #2563eb;
  color: #ffffff;
}

/* Animations */
.spin {
  animation: spin 1s linear infinite;
}
@keyframes spin {
  from { transform: rotate(0deg); }
  to { transform: rotate(360deg); }
}

/* --- Introspection & Synthesized Payload Preview --- */
.introspection-deck {
  background: #fbfbfe;
  border: 1px solid #ddd6fe;
  border-radius: 8px;
  padding: 12px;
}
.introspect-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  flex-wrap: wrap;
  gap: 8px;
}
.introspect-title-wrap {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.introspect-tag {
  font-size: 0.725rem;
  font-weight: 700;
  color: #64748b;
  text-transform: uppercase;
}
.introspect-doctype-pill {
  font-size: 0.8125rem;
  font-weight: 800;
  padding: 2px 8px;
  border-radius: 6px;
  background: #7c3aed;
  color: #ffffff;
}
.introspect-endpoint-pill {
  font-size: 0.75rem;
  font-weight: 600;
  font-family: monospace;
  padding: 2px 8px;
  border-radius: 6px;
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
}
.introspect-engine-pill {
  font-size: 0.675rem;
  font-weight: 700;
  padding: 2px 8px;
  border-radius: 12px;
  background: #ecfdf5;
  color: #065f46;
  border: 1px solid #a7f3d0;
}

.mandatory-fields-row, .child-tables-row {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.mand-lbl {
  font-size: 0.7rem;
  font-weight: 700;
  color: #475569;
}
.mand-tags-list, .child-tables-list {
  display: flex;
  gap: 5px;
  flex-wrap: wrap;
}
.mand-field-tag {
  font-size: 0.675rem;
  font-family: monospace;
  font-weight: 600;
  background: #f1f5f9;
  color: #334155;
  border: 1px solid #cbd5e1;
  padding: 1px 6px;
  border-radius: 4px;
}
.child-table-tag {
  font-size: 0.675rem;
  background: #f5f3ff;
  color: #6d28d9;
  border: 1px solid #ddd6fe;
  padding: 2px 6px;
  border-radius: 4px;
}

.payload-preview-section {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  overflow: hidden;
}
.payload-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 8px 12px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
}
.payload-lbl-row {
  display: flex;
  align-items: center;
  gap: 6px;
}
.payload-lbl {
  font-size: 0.725rem;
  font-weight: 700;
  color: #0f172a;
}
.btn-copy-payload {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 0.7rem;
  font-weight: 600;
  padding: 3px 8px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  color: #475569;
  cursor: pointer;
  transition: all 0.15s ease;
}
.btn-copy-payload:hover {
  background: #f1f5f9;
  color: #0f172a;
}
.payload-code-block {
  margin: 0;
  padding: 14px 16px;
  background: #0f172a;
  color: #38bdf8;
  font-size: 0.775rem;
  font-family: 'JetBrains Mono', monospace;
  max-height: 280px;
  overflow-y: auto;
  line-height: 1.5;
  border-top: 1px solid #1e293b;
}

/* --- Modal Styles --- */
.modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.6);
  backdrop-filter: blur(3px);
  display: flex;
  align-items: center;
  justify-content: center;
  z-index: 1000;
  padding: 20px;
}
.modal-card {
  background: #ffffff;
  border-radius: 12px;
  box-shadow: 0 20px 25px -5px rgba(0, 0, 0, 0.15);
  width: 100%;
  max-width: 520px;
  overflow: hidden;
  display: flex;
  flex-direction: column;
}
.modal-header {
  display: flex;
  justify-content: space-between;
  align-items: center;
  padding: 14px 18px;
  border-bottom: 1px solid #f1f5f9;
}
.modal-title {
  display: flex;
  align-items: center;
  gap: 8px;
  font-size: 0.95rem;
  font-weight: 700;
  color: #0f172a;
}
.btn-close-modal {
  background: transparent;
  border: none;
  font-size: 1.25rem;
  color: #94a3b8;
  cursor: pointer;
  line-height: 1;
}
.btn-close-modal:hover {
  color: #0f172a;
}
.modal-body {
  padding: 18px;
}
.modal-desc {
  font-size: 0.775rem;
  color: #64748b;
  margin: 0;
  line-height: 1.45;
}
.modal-footer {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  padding: 12px 18px;
  background: #f8fafc;
  border-top: 1px solid #f1f5f9;
}

/* Responsiveness */
@media (max-width: 1200px) {
  .workspace-layout {
    grid-template-columns: 1fr;
  }
  .ai-studio-grid {
    grid-template-columns: 1fr;
  }
  .metrics-grid {
    grid-template-columns: repeat(3, 1fr);
  }
  .doctypes-grid {
    grid-template-columns: 1fr 1fr;
  }
}
</style>
